"""Documentation sources, immutable snapshots, and detected changes."""

from dataclasses import dataclass


@dataclass(frozen=True)
class DocSource:
    source_id: str
    sdk_id: str
    url: str
    source_kind: str
    active: bool = True
    etag: str | None = None
    last_modified: str | None = None
    last_checked_at: str | None = None


@dataclass(frozen=True)
class DocSnapshot:
    snapshot_id: int
    source_id: str
    sdk_id: str
    content_hash: str
    version: str | None
    retrieved_at: str
    content: str


@dataclass(frozen=True)
class DocChange:
    change_id: int
    sdk_id: str
    source_id: str
    previous_snapshot_id: int
    snapshot_id: int
    classification: str
    detected_at: str
    summary: str
    review_status: str


@dataclass(frozen=True)
class DocSearchResult:
    sdk_id: str
    source_id: str
    source_url: str
    snapshot_id: int
    version: str | None
    retrieved_at: str
    content: str
