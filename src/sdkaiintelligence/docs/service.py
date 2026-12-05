"""Bounded official-source ingestion, versioned snapshots, change detection, and search."""

import difflib
import hashlib
import html
import ipaddress
import re
import unicodedata
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import UTC, datetime
from html.parser import HTMLParser
from urllib.parse import urlsplit

from sdkaiintelligence.docs.models import DocChange, DocSearchResult, DocSnapshot, DocSource
from sdkaiintelligence.learning.store import AcademyStore

MAX_DOCUMENT_BYTES = 2 * 1024 * 1024
MAX_DOCUMENT_CHARS = 1_000_000
CHUNK_CHARS = 1_200
CHUNK_OVERLAP = 160
MAX_SOURCES_PER_REFRESH = 3
FETCH_TIMEOUT_SECONDS = 15
ALLOWED_SOURCE_KINDS = {
    "documentation",
    "release_notes",
    "changelog",
    "api_reference",
    "migration_guide",
    "repository",
}

GROUP_KEYWORDS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("04", ("auth", "credential", "configuration")),
    ("03", ("api", "endpoint", "method")),
    ("05", ("model", "inference", "response api")),
    ("06", ("prompt", "instruction")),
    ("07", ("stream", "async", "asynchronous")),
    ("08", ("tool call", "function call", "tool-use")),
    ("09", ("agent", "handoff", "subagent")),
    ("10", ("session", "context window", "checkpoint")),
    ("11", ("memory", "retrieval", "embedding")),
    ("12", ("mcp", "model context protocol")),
    ("14", ("trace", "evaluation", "token usage", "observability")),
    ("15", ("retry", "rate limit", "exception", "timeout")),
    ("16", ("security", "deployment", "permission")),
    ("19", ("embedding", "semantic search")),
    ("20", ("vector database", "vector index")),
    ("21", ("rag", "retrieval augmented")),
    ("22", ("reranking", "hybrid search", "graph rag")),
    ("23", ("framework", "orchestration")),
    ("24", ("multi-agent", "multi agent")),
    ("25", ("model routing", "provider routing")),
    ("26", ("package", "python api", "module")),
    ("27", ("evaluation", "telemetry", "tracing")),
    ("28", ("production", "reliability", "scaling")),
    ("29", ("multimodal", "image input", "audio input")),
    ("30", ("integration example", "capstone", "sample project")),
)


class SourceTrustError(ValueError):
    """Raised when a source is outside the SDK's registered official domains."""


class _TextExtractor(HTMLParser):
    _SKIPPED_TAGS = {"script", "style", "svg", "noscript"}
    _BLOCK_TAGS = {
        "article",
        "br",
        "dd",
        "div",
        "dt",
        "h1",
        "h2",
        "h3",
        "h4",
        "li",
        "p",
        "pre",
        "section",
        "td",
        "th",
        "tr",
    }

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._skipped_depth = 0
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        del attrs
        if tag in self._SKIPPED_TAGS:
            self._skipped_depth += 1
        elif self._skipped_depth == 0 and tag in self._BLOCK_TAGS:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in self._SKIPPED_TAGS and self._skipped_depth:
            self._skipped_depth -= 1
        elif self._skipped_depth == 0 and tag in self._BLOCK_TAGS:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self._skipped_depth == 0:
            self.parts.append(data)


@dataclass(frozen=True)
class RefreshOutcome:
    source_id: str
    snapshot: DocSnapshot | None
    changed: bool
    not_modified: bool
    change: DocChange | None


@dataclass(frozen=True)
class RefreshBatch:
    outcomes: tuple[RefreshOutcome, ...]
    remaining_source_ids: tuple[str, ...]


class DocumentationService:
    """Ingest only explicit HTTPS sources on domains registered for an SDK."""

    def __init__(self, store: AcademyStore) -> None:
        self.store = store

    def register_source(self, source: DocSource) -> None:
        if source.source_kind not in ALLOWED_SOURCE_KINDS:
            raise ValueError(f"Unsupported documentation source kind: {source.source_kind}")
        if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,79}", source.source_id):
            raise ValueError("Source identifier must be a short lowercase slug")
        track = self.store.get_track(source.sdk_id)
        if track is None:
            raise LookupError(f"Unknown SDK track: {source.sdk_id}")
        allowed_hosts = _official_hosts(track.official_sources)
        _validate_source_url(source.url, allowed_hosts)
        self.store.register_doc_source(source)

    def register_verified_track_sources(self, sdk_id: str) -> tuple[DocSource, ...]:
        track = self.store.get_track(sdk_id)
        if track is None:
            raise LookupError(f"Unknown SDK track: {sdk_id}")
        if not track.sources_checked_at:
            raise ValueError(f"Official sources have not been verified for '{sdk_id}'")
        sources: list[DocSource] = []
        for index, url in enumerate(track.official_sources, start=1):
            host = (urlsplit(url).hostname or "").lower()
            source_kind = "repository" if host == "github.com" else "documentation"
            source = DocSource(
                source_id=f"{sdk_id}-official-{index}",
                sdk_id=sdk_id,
                url=url,
                source_kind=source_kind,
            )
            self.register_source(source)
            sources.append(source)
        return tuple(sources)

    def ingest_text(
        self,
        source_id: str,
        content: str,
        *,
        version: str | None = None,
        etag: str | None = None,
        last_modified: str | None = None,
    ) -> RefreshOutcome:
        source = self.store.get_doc_source(source_id)
        if source is None or not source.active:
            raise LookupError(f"Unknown or inactive documentation source: {source_id}")
        normalized = normalize_document_text(content)
        content_hash = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
        retrieved_at = _now()
        snapshot, previous, changed = self.store.add_doc_snapshot(
            source_id=source_id,
            content_hash=content_hash,
            version=version,
            retrieved_at=retrieved_at,
            content=normalized,
            chunks=chunk_document(normalized),
            etag=etag,
            last_modified=last_modified,
        )
        if not changed or previous is None:
            return RefreshOutcome(source_id, snapshot, changed, False, None)

        classification = classify_change(previous.content, normalized)
        summary = summarize_change(previous.content, normalized)
        change = self.store.record_doc_change(
            source_id=source_id,
            previous_snapshot_id=previous.snapshot_id,
            snapshot_id=snapshot.snapshot_id,
            classification=classification,
            detected_at=retrieved_at,
            summary=summary,
        )
        suggestions = suggest_learning_groups(previous.content, normalized)
        if suggestions:
            self.store.add_change_group_suggestions(change.change_id, suggestions)
        return RefreshOutcome(source_id, snapshot, True, False, change)

    def refresh_source(self, source_id: str) -> RefreshOutcome:
        source = self.store.get_doc_source(source_id)
        if source is None or not source.active:
            raise LookupError(f"Unknown or inactive documentation source: {source_id}")
        track = self.store.get_track(source.sdk_id)
        if track is None:
            raise LookupError(f"Unknown SDK track: {source.sdk_id}")
        allowed_hosts = _official_hosts(track.official_sources)
        _validate_source_url(source.url, allowed_hosts)

        headers = {
            "Accept": "text/html,text/plain,text/markdown,application/json,application/xml",
            "User-Agent": "AI-SDK-Academy/0.1 (official documentation indexer)",
        }
        if source.etag:
            headers["If-None-Match"] = source.etag
        if source.last_modified:
            headers["If-Modified-Since"] = source.last_modified
        request = urllib.request.Request(source.url, headers=headers, method="GET")
        opener = urllib.request.build_opener(_OfficialRedirectHandler(allowed_hosts))

        try:
            with opener.open(request, timeout=FETCH_TIMEOUT_SECONDS) as response:
                _validate_source_url(response.geturl(), allowed_hosts)
                content_type = response.headers.get_content_type()
                if content_type not in {
                    "text/html",
                    "text/plain",
                    "text/markdown",
                    "application/json",
                    "application/xml",
                }:
                    raise ValueError(f"Unsupported documentation content type: {content_type}")
                content_length = response.headers.get("Content-Length")
                if content_length and int(content_length) > MAX_DOCUMENT_BYTES:
                    raise ValueError("Documentation response exceeds the configured size limit")
                body = response.read(MAX_DOCUMENT_BYTES + 1)
                if len(body) > MAX_DOCUMENT_BYTES:
                    raise ValueError("Documentation response exceeds the configured size limit")
                charset = response.headers.get_content_charset() or "utf-8"
                raw_content = body.decode(charset)
                if content_type == "text/html":
                    raw_content = extract_html_text(raw_content)
                return self.ingest_text(
                    source_id,
                    raw_content,
                    version=None,
                    etag=response.headers.get("ETag"),
                    last_modified=response.headers.get("Last-Modified"),
                )
        except urllib.error.HTTPError as error:
            if error.code != 304:
                raise
            checked_at = _now()
            self.store.mark_doc_source_checked(
                source_id,
                checked_at=checked_at,
                etag=error.headers.get("ETag"),
                last_modified=error.headers.get("Last-Modified"),
            )
            return RefreshOutcome(
                source_id,
                self.store.latest_doc_snapshot(source_id),
                False,
                True,
                None,
            )

    def refresh_sdk(
        self,
        sdk_id: str,
        *,
        limit: int = MAX_SOURCES_PER_REFRESH,
        source_ids: tuple[str, ...] | None = None,
    ) -> RefreshBatch:
        if not 1 <= limit <= MAX_SOURCES_PER_REFRESH:
            raise ValueError(f"Refresh limit must be between 1 and {MAX_SOURCES_PER_REFRESH}")
        sources = (
            self.store.list_doc_sources(sdk_id)
            if source_ids is None
            else tuple(self.store.get_doc_source(source_id) for source_id in source_ids)
        )
        if any(source is None or source.sdk_id != sdk_id for source in sources):
            raise ValueError("Every source must exist and belong to the requested SDK")
        selected = sources[:limit]
        outcomes = tuple(self.refresh_source(source.source_id) for source in selected)
        remaining = tuple(source.source_id for source in sources[limit:])
        return RefreshBatch(outcomes, remaining)

    def search(self, sdk_id: str, query: str, *, limit: int = 5) -> tuple[DocSearchResult, ...]:
        terms = re.findall(r"[\w]+", query, flags=re.UNICODE)
        if not terms:
            raise ValueError("Search query must contain at least one word")
        fts_query = " AND ".join(f'"{term}"' for term in terms)
        return self.store.search_docs(sdk_id, fts_query, limit=limit)


class _OfficialRedirectHandler(urllib.request.HTTPRedirectHandler):
    def __init__(self, allowed_hosts: frozenset[str]) -> None:
        super().__init__()
        self.allowed_hosts = allowed_hosts

    def redirect_request(
        self,
        request: urllib.request.Request,
        response: object,
        code: int,
        message: str,
        headers: object,
        new_url: str,
    ) -> urllib.request.Request | None:
        _validate_source_url(new_url, self.allowed_hosts)
        return super().redirect_request(request, response, code, message, headers, new_url)


def extract_html_text(content: str) -> str:
    parser = _TextExtractor()
    parser.feed(content)
    return normalize_document_text("\n".join(parser.parts))


def normalize_document_text(content: str) -> str:
    if len(content) > MAX_DOCUMENT_CHARS:
        raise ValueError("Documentation content exceeds the configured character limit")
    normalized = unicodedata.normalize("NFC", html.unescape(content))
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in normalized.splitlines()]
    result = "\n".join(line for line in lines if line)
    if not result:
        raise ValueError("Documentation content is empty after normalization")
    return result


def chunk_document(content: str) -> tuple[str, ...]:
    if not content.strip():
        raise ValueError("Cannot create chunks from empty documentation")
    chunks: list[str] = []
    start = 0
    while start < len(content):
        end = min(start + CHUNK_CHARS, len(content))
        if end < len(content):
            boundary = content.rfind("\n", start + CHUNK_CHARS // 2, end)
            if boundary > start:
                end = boundary
        chunk = content[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(content):
            break
        start = max(start + 1, end - CHUNK_OVERLAP)
    return tuple(chunks)


def classify_change(previous: str, current: str) -> str:
    added_lines = [
        item[2:].lower()
        for item in difflib.ndiff(previous.splitlines(), current.splitlines())
        if item.startswith("+ ")
    ]
    additions = "\n".join(added_lines)
    if not additions:
        return "modified"
    if re.search(r"\bsecurity (update|advisory|fix)\b|\bcve-\d{4}-\d+", additions):
        return "security_update"
    if re.search(r"\bbreaking change\b|\bbackward incompatible\b", additions):
        return "breaking"
    if re.search(r"\bdeprecated?\b|\bdeprecation\b", additions):
        return "deprecated"
    if re.search(r"\bremoved\b|\bno longer supported\b", additions):
        return "removed"
    if re.search(r"\bfix(?:ed|es)?\b|\bbug fix\b", additions):
        return "fixed"
    if re.search(r"\bnew feature\b|\bintroduced\b|\badded support\b", additions):
        return "new"
    return "modified"


def summarize_change(previous: str, current: str, *, max_lines: int = 5) -> str:
    difference = [
        line
        for line in difflib.ndiff(previous.splitlines(), current.splitlines())
        if line.startswith(("+ ", "- "))
    ]
    if not difference:
        return "Official source content changed."
    excerpts = [line[:240] for line in difference[:max_lines]]
    return "Change requires review; text diff: " + " | ".join(excerpts)


def suggest_learning_groups(
    previous: str,
    current: str,
) -> tuple[tuple[str, str], ...]:
    diff_text = "\n".join(
        line[2:].lower()
        for line in difflib.ndiff(previous.splitlines(), current.splitlines())
        if line.startswith(("+ ", "- "))
    )
    suggestions: dict[str, str] = {}
    for group_id, keywords in GROUP_KEYWORDS:
        matched = next((keyword for keyword in keywords if keyword in diff_text), None)
        if matched:
            suggestions[group_id] = f"Change text matched topic keyword: {matched}"
    return tuple(sorted(suggestions.items()))


def _official_hosts(official_sources: tuple[str, ...]) -> frozenset[str]:
    hosts = set()
    for source in official_sources:
        parts = urlsplit(source)
        if parts.scheme == "https" and parts.hostname:
            host = parts.hostname.lower().rstrip(".")
            try:
                ipaddress.ip_address(host)
            except ValueError:
                hosts.add(host)
    return frozenset(hosts)


def _validate_source_url(url: str, allowed_hosts: frozenset[str]) -> None:
    parts = urlsplit(url)
    host = (parts.hostname or "").lower().rstrip(".")
    if (
        parts.scheme != "https"
        or not host
        or parts.username is not None
        or parts.password is not None
        or parts.port not in (None, 443)
        or parts.fragment
    ):
        raise SourceTrustError("Documentation URLs must be credential-free HTTPS URLs")
    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        raise SourceTrustError("Documentation sources must use a registered public hostname")
    if not any(host == allowed or host.endswith(f".{allowed}") for allowed in allowed_hosts):
        raise SourceTrustError(f"Documentation host is not registered as official: {host}")


def _now() -> str:
    return datetime.now(UTC).isoformat()
