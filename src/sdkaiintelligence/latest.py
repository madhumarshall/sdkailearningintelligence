"""Explicit, read-only checks of selected official GitHub release metadata."""

import json
import re
import urllib.request
from dataclasses import dataclass
from datetime import UTC, datetime


REPOSITORIES = {
    "copilot-sdk": "microsoft/copilot-sdk",
    "openai-python": "openai/openai-python",
    "openai-agents-python": "openai/openai-agents-python",
    "anthropic-python": "anthropics/anthropic-sdk-python",
    "claude-agent-sdk-python": "anthropics/claude-agent-sdk-python",
    "nvidia-nemo-agent-toolkit": "NVIDIA/NeMo-Agent-Toolkit",
    "mcp-python": "modelcontextprotocol/python-sdk",
    "langchain-python": "langchain-ai/langchain",
    "langgraph-python": "langchain-ai/langgraph",
    "llamaindex-python": "run-llama/llama_index",
    "google-genai-python": "googleapis/python-genai",
    "huggingface-hub-python": "huggingface/huggingface_hub",
    "transformers-python": "huggingface/transformers",
    "spring-ai": "spring-projects/spring-ai",
    "faiss": "facebookresearch/faiss",
    "pgvector": "pgvector/pgvector",
}


@dataclass(frozen=True)
class LatestRelease:
    tag: str
    published_at: str
    checked_at: str
    source: str


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, new_url):
        raise ValueError("Release check refused a redirect")


def check_latest_release(sdk_id: str) -> LatestRelease:
    repository = REPOSITORIES.get(sdk_id)
    if repository is None:
        raise ValueError("No verified release source is configured for this SDK")
    request = urllib.request.Request(
        f"https://api.github.com/repos/{repository}/releases/latest",
        headers={"Accept": "application/vnd.github+json", "User-Agent": "AI-SDK-Academy"},
    )
    with urllib.request.build_opener(_NoRedirect()).open(request, timeout=15) as response:
        body = response.read(262145)
    if len(body) > 262144:
        raise ValueError("Release response exceeded the size limit")
    try:
        data = json.loads(body)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError("Release response was not valid JSON") from error
    if not isinstance(data, dict):
        raise ValueError("Release response did not contain an object")
    tag, published = data.get("tag_name"), data.get("published_at")
    if not isinstance(tag, str) or not re.fullmatch(r"[A-Za-z0-9._+/\-]{1,128}", tag):
        raise ValueError("Release response did not contain a valid tag")
    if not isinstance(published, str):
        raise ValueError("Release response did not contain a tag and publication date")
    try:
        datetime.fromisoformat(published.replace("Z", "+00:00"))
    except ValueError as error:
        raise ValueError("Release response did not contain a valid publication date") from error
    return LatestRelease(
        tag=tag,
        published_at=published,
        checked_at=datetime.now(UTC).isoformat(timespec="seconds"),
        source=f"https://github.com/{repository}/releases/latest",
    )
