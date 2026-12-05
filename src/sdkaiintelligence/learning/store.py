"""SQLite persistence shared by the SDK registry and learning progress."""

import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from sdkaiintelligence.docs.models import DocChange, DocSearchResult, DocSnapshot, DocSource
from sdkaiintelligence.learning.models import LearningGroup, Lesson, SdkTrack, TrackProgress

SCHEMA_VERSION = 2
PASSING_SCORE = 70

SCHEMA = """
CREATE TABLE IF NOT EXISTS sdk_registry (
    sdk_id TEXT PRIMARY KEY,
    display_name TEXT NOT NULL,
    provider TEXT NOT NULL,
    kind TEXT NOT NULL,
    package_names_json TEXT NOT NULL,
    languages_json TEXT NOT NULL,
    official_sources_json TEXT NOT NULL,
    sources_checked_at TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS learning_groups (
    sdk_id TEXT NOT NULL,
    group_id TEXT NOT NULL,
    ordinal INTEGER NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    review_sources_json TEXT NOT NULL,
    reviewed_at TEXT,
    applicability TEXT NOT NULL CHECK (
        applicability IN ('unreviewed', 'supported', 'not_applicable')
    ),
    PRIMARY KEY (sdk_id, group_id),
    UNIQUE (sdk_id, ordinal),
    FOREIGN KEY (sdk_id) REFERENCES sdk_registry(sdk_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS lessons (
    sdk_id TEXT NOT NULL,
    lesson_id TEXT NOT NULL,
    group_id TEXT NOT NULL,
    ordinal INTEGER NOT NULL,
    title TEXT NOT NULL,
    concept TEXT NOT NULL,
    architecture TEXT NOT NULL,
    execution_flow TEXT NOT NULL,
    practical TEXT NOT NULL,
    expected_output TEXT NOT NULL,
    common_errors_json TEXT NOT NULL,
    assessment_questions_json TEXT NOT NULL,
    source_urls_json TEXT NOT NULL,
    source_checked_at TEXT,
    estimated_minutes INTEGER NOT NULL CHECK (estimated_minutes > 0),
    status TEXT NOT NULL CHECK (status IN ('draft', 'ready', 'retired')),
    PRIMARY KEY (sdk_id, lesson_id),
    UNIQUE (sdk_id, group_id, ordinal),
    FOREIGN KEY (sdk_id, group_id)
        REFERENCES learning_groups(sdk_id, group_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS lesson_prerequisites (
    sdk_id TEXT NOT NULL,
    lesson_id TEXT NOT NULL,
    prerequisite_lesson_id TEXT NOT NULL,
    PRIMARY KEY (sdk_id, lesson_id, prerequisite_lesson_id),
    CHECK (lesson_id <> prerequisite_lesson_id),
    FOREIGN KEY (sdk_id, lesson_id)
        REFERENCES lessons(sdk_id, lesson_id) ON DELETE CASCADE,
    FOREIGN KEY (sdk_id, prerequisite_lesson_id)
        REFERENCES lessons(sdk_id, lesson_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS learner_progress (
    sdk_id TEXT NOT NULL,
    lesson_id TEXT NOT NULL,
    status TEXT NOT NULL CHECK (
        status IN ('pending', 'in_progress', 'completed', 'skipped')
    ),
    practical_passed INTEGER NOT NULL DEFAULT 0 CHECK (practical_passed IN (0, 1)),
    assessment_score REAL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (sdk_id, lesson_id),
    FOREIGN KEY (sdk_id, lesson_id)
        REFERENCES lessons(sdk_id, lesson_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS practical_runs (
    run_id INTEGER PRIMARY KEY,
    sdk_id TEXT NOT NULL,
    lesson_id TEXT NOT NULL,
    passed INTEGER NOT NULL CHECK (passed IN (0, 1)),
    recorded_at TEXT NOT NULL,
    FOREIGN KEY (sdk_id, lesson_id)
        REFERENCES lessons(sdk_id, lesson_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS assessment_attempts (
    attempt_id INTEGER PRIMARY KEY,
    sdk_id TEXT NOT NULL,
    lesson_id TEXT NOT NULL,
    score REAL NOT NULL CHECK (score >= 0 AND score <= 100),
    recorded_at TEXT NOT NULL,
    FOREIGN KEY (sdk_id, lesson_id)
        REFERENCES lessons(sdk_id, lesson_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_lessons_track_status
    ON lessons(sdk_id, status, group_id, ordinal);
CREATE INDEX IF NOT EXISTS idx_progress_track_status
    ON learner_progress(sdk_id, status, lesson_id);
"""

MIGRATION_2 = """
CREATE TABLE doc_sources (
    source_id TEXT PRIMARY KEY,
    sdk_id TEXT NOT NULL,
    url TEXT NOT NULL,
    source_kind TEXT NOT NULL,
    active INTEGER NOT NULL CHECK (active IN (0, 1)),
    etag TEXT,
    last_modified TEXT,
    last_checked_at TEXT,
    UNIQUE (sdk_id, url),
    FOREIGN KEY (sdk_id) REFERENCES sdk_registry(sdk_id) ON DELETE CASCADE
);

CREATE TABLE doc_snapshots (
    snapshot_id INTEGER PRIMARY KEY,
    source_id TEXT NOT NULL,
    content_hash TEXT NOT NULL,
    version TEXT,
    retrieved_at TEXT NOT NULL,
    content TEXT NOT NULL,
    FOREIGN KEY (source_id) REFERENCES doc_sources(source_id) ON DELETE CASCADE
);

CREATE TABLE doc_changes (
    change_id INTEGER PRIMARY KEY,
    sdk_id TEXT NOT NULL,
    source_id TEXT NOT NULL,
    previous_snapshot_id INTEGER NOT NULL,
    snapshot_id INTEGER NOT NULL,
    classification TEXT NOT NULL CHECK (
        classification IN (
            'new', 'modified', 'deprecated', 'removed', 'breaking', 'fixed',
            'security_update'
        )
    ),
    detected_at TEXT NOT NULL,
    summary TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'pending' CHECK (
        review_status IN ('pending', 'reviewed', 'ignored')
    ),
    UNIQUE (source_id, previous_snapshot_id, snapshot_id),
    FOREIGN KEY (sdk_id) REFERENCES sdk_registry(sdk_id) ON DELETE CASCADE,
    FOREIGN KEY (source_id) REFERENCES doc_sources(source_id) ON DELETE CASCADE,
    FOREIGN KEY (previous_snapshot_id) REFERENCES doc_snapshots(snapshot_id),
    FOREIGN KEY (snapshot_id) REFERENCES doc_snapshots(snapshot_id)
);

CREATE TABLE change_group_suggestions (
    change_id INTEGER NOT NULL,
    sdk_id TEXT NOT NULL,
    group_id TEXT NOT NULL,
    reason TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'pending' CHECK (
        review_status IN ('pending', 'accepted', 'ignored')
    ),
    PRIMARY KEY (change_id, sdk_id, group_id),
    FOREIGN KEY (change_id) REFERENCES doc_changes(change_id) ON DELETE CASCADE,
    FOREIGN KEY (sdk_id, group_id)
        REFERENCES learning_groups(sdk_id, group_id) ON DELETE CASCADE
);

CREATE TABLE change_lesson_links (
    change_id INTEGER NOT NULL,
    sdk_id TEXT NOT NULL,
    lesson_id TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'review_pending' CHECK (
        review_status IN ('review_pending', 'reviewed', 'not_affected')
    ),
    PRIMARY KEY (change_id, sdk_id, lesson_id),
    FOREIGN KEY (change_id) REFERENCES doc_changes(change_id) ON DELETE CASCADE,
    FOREIGN KEY (sdk_id, lesson_id)
        REFERENCES lessons(sdk_id, lesson_id) ON DELETE CASCADE
);

CREATE VIRTUAL TABLE doc_search USING fts5(
    sdk_id UNINDEXED,
    source_id UNINDEXED,
    snapshot_id UNINDEXED,
    content
);

CREATE INDEX idx_doc_sources_sdk ON doc_sources(sdk_id, active, source_id);
CREATE INDEX idx_doc_snapshots_source ON doc_snapshots(source_id, snapshot_id);
CREATE INDEX idx_doc_changes_sdk ON doc_changes(sdk_id, detected_at DESC);
"""


class AcademyStore:
    """Persist the academy registry, curricula, and validated learning progress."""

    def __init__(self, database_path: str | Path = ":memory:") -> None:
        path = str(database_path)
        if path != ":memory:":
            resolved_path = Path(path).expanduser()
            resolved_path.parent.mkdir(parents=True, exist_ok=True)
            path = str(resolved_path)
        self._connection = sqlite3.connect(path)
        self._connection.row_factory = sqlite3.Row
        self._connection.execute("PRAGMA foreign_keys = ON")
        try:
            self._migrate()
        except Exception:
            self._connection.close()
            raise

    def close(self) -> None:
        self._connection.close()

    def __enter__(self) -> "AcademyStore":
        return self

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        self.close()

    def _migrate(self) -> None:
        with self._connection:
            self._connection.execute("BEGIN IMMEDIATE")
            version = self._connection.execute("PRAGMA user_version").fetchone()[0]
            if version > SCHEMA_VERSION:
                raise RuntimeError(
                    f"Database schema {version} is newer than supported {SCHEMA_VERSION}"
                )
            for target, script in ((1, SCHEMA), (2, MIGRATION_2)):
                if version < target:
                    statement = ""
                    for line in script.splitlines(keepends=True):
                        statement += line
                        if sqlite3.complete_statement(statement):
                            self._connection.execute(statement)
                            statement = ""
                    if statement.strip():
                        raise ValueError(f"Incomplete schema migration {target}")
                    self._connection.execute(f"PRAGMA user_version = {target}")

    def register_track(self, track: SdkTrack) -> None:
        if not track.sdk_id.strip() or not track.display_name.strip():
            raise ValueError("SDK identifier and display name are required")
        if not track.official_sources:
            raise ValueError("At least one official source is required")
        if any(not url.startswith(("https://", "http://")) for url in track.official_sources):
            raise ValueError("Official source URLs must use HTTP or HTTPS")
        values = (
            track.sdk_id,
            track.display_name,
            track.provider,
            track.kind,
            json.dumps(track.package_names),
            json.dumps(track.languages),
            json.dumps(track.official_sources),
        )
        with self._connection:
            self._connection.execute(
                """
                INSERT OR IGNORE INTO sdk_registry (
                    sdk_id, display_name, provider, kind, package_names_json,
                    languages_json, official_sources_json, sources_checked_at, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (*values, track.sources_checked_at, _now()),
            )
            row = self._connection.execute(
                """
                SELECT display_name, provider, kind, package_names_json,
                       languages_json, official_sources_json, sources_checked_at
                FROM sdk_registry WHERE sdk_id = ?
                """,
                (track.sdk_id,),
            ).fetchone()
            if tuple(row) != (*values[1:], track.sources_checked_at):
                raise ValueError(f"SDK identifier already has different metadata: {track.sdk_id}")

    def add_group(self, group: LearningGroup) -> None:
        if group.applicability not in {"unreviewed", "supported", "not_applicable"}:
            raise ValueError(f"Invalid group applicability: {group.applicability}")
        if group.applicability != "unreviewed" and (
            not group.review_sources or not group.reviewed_at
        ):
            raise ValueError("A reviewed group needs source references and a review date")
        if any(not url.startswith(("https://", "http://")) for url in group.review_sources):
            raise ValueError("Group review sources must use HTTP or HTTPS")
        values = (
            group.sdk_id,
            group.group_id,
            group.ordinal,
            group.title,
            group.description,
            json.dumps(group.review_sources),
            group.reviewed_at,
            group.applicability,
        )
        with self._connection:
            self._connection.execute(
                """
                INSERT OR IGNORE INTO learning_groups (
                    sdk_id, group_id, ordinal, title, description, review_sources_json,
                    reviewed_at, applicability
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                values,
            )
            row = self._connection.execute(
                """
                SELECT sdk_id, group_id, ordinal, title, description, review_sources_json,
                       reviewed_at, applicability
                FROM learning_groups WHERE sdk_id = ? AND group_id = ?
                """,
                (group.sdk_id, group.group_id),
            ).fetchone()
            if tuple(row) != values:
                raise ValueError(f"Learning group already differs: {group.sdk_id}/{group.group_id}")

    def set_group_applicability(
        self,
        sdk_id: str,
        group_id: str,
        applicability: str,
        *,
        review_sources: tuple[str, ...],
        reviewed_at: str,
    ) -> None:
        if applicability not in {"unreviewed", "supported", "not_applicable"}:
            raise ValueError(f"Invalid group applicability: {applicability}")
        if not review_sources or not reviewed_at:
            raise ValueError("A group applicability decision requires sourced evidence and a date")
        if any(not url.startswith(("https://", "http://")) for url in review_sources):
            raise ValueError("Group review sources must use HTTP or HTTPS")
        with self._connection:
            cursor = self._connection.execute(
                """
                UPDATE learning_groups
                SET applicability = ?, review_sources_json = ?, reviewed_at = ?
                WHERE sdk_id = ? AND group_id = ?
                """,
                (applicability, json.dumps(review_sources), reviewed_at, sdk_id, group_id),
            )
            if cursor.rowcount != 1:
                raise LookupError(f"Unknown learning group: {sdk_id}/{group_id}")

    def add_lesson(self, lesson: Lesson) -> None:
        if not lesson.source_urls:
            raise ValueError("A lesson needs at least one source URL")
        if any(not url.startswith(("https://", "http://")) for url in lesson.source_urls):
            raise ValueError("Lesson source URLs must use HTTP or HTTPS")
        if not lesson.title.strip() or not lesson.concept.strip() or not lesson.practical.strip():
            raise ValueError("Lessons need a title, concept, and practical")
        status = "ready" if lesson.source_checked_at else "draft"
        with self._connection:
            inserted = self._connection.execute(
                """
                INSERT OR IGNORE INTO lessons (
                    sdk_id, lesson_id, group_id, ordinal, title, concept, architecture,
                    execution_flow, practical, expected_output, common_errors_json,
                    assessment_questions_json, source_urls_json, source_checked_at,
                    estimated_minutes, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    lesson.sdk_id,
                    lesson.lesson_id,
                    lesson.group_id,
                    lesson.ordinal,
                    lesson.title,
                    lesson.concept,
                    lesson.architecture,
                    lesson.execution_flow,
                    lesson.practical,
                    lesson.expected_output,
                    json.dumps(lesson.common_errors),
                    json.dumps(lesson.assessment_questions),
                    json.dumps(lesson.source_urls),
                    lesson.source_checked_at,
                    lesson.estimated_minutes,
                    status,
                ),
            ).rowcount == 1
            row = self._connection.execute(
                """
                SELECT group_id, ordinal, title, concept, architecture, execution_flow,
                       practical, expected_output, common_errors_json,
                       assessment_questions_json, source_urls_json, source_checked_at,
                       estimated_minutes, status
                FROM lessons WHERE sdk_id = ? AND lesson_id = ?
                """,
                (lesson.sdk_id, lesson.lesson_id),
            ).fetchone()
            expected = (
                lesson.group_id,
                lesson.ordinal,
                lesson.title,
                lesson.concept,
                lesson.architecture,
                lesson.execution_flow,
                lesson.practical,
                lesson.expected_output,
                json.dumps(lesson.common_errors),
                json.dumps(lesson.assessment_questions),
                json.dumps(lesson.source_urls),
                lesson.source_checked_at,
                lesson.estimated_minutes,
                status,
            )
            if tuple(row) != expected:
                raise ValueError(f"Lesson already differs: {lesson.sdk_id}/{lesson.lesson_id}")
            stored_prerequisites = {
                item["prerequisite_lesson_id"]
                for item in self._connection.execute(
                    """
                    SELECT prerequisite_lesson_id FROM lesson_prerequisites
                    WHERE sdk_id = ? AND lesson_id = ?
                    """,
                    (lesson.sdk_id, lesson.lesson_id),
                ).fetchall()
            }
            if not inserted and stored_prerequisites != set(lesson.prerequisites):
                raise ValueError(
                    f"Lesson prerequisites already differ: {lesson.sdk_id}/{lesson.lesson_id}"
                )
            for prerequisite in lesson.prerequisites:
                self._connection.execute(
                    """
                    INSERT OR IGNORE INTO lesson_prerequisites (
                        sdk_id, lesson_id, prerequisite_lesson_id
                    ) VALUES (?, ?, ?)
                    """,
                    (lesson.sdk_id, lesson.lesson_id, prerequisite),
                )

    def verify_lesson(
        self,
        sdk_id: str,
        lesson_id: str,
        *,
        source_urls: tuple[str, ...],
        checked_at: str,
    ) -> None:
        if not source_urls or not checked_at:
            raise ValueError("Lesson verification requires sources and a check date")
        if any(not url.startswith(("https://", "http://")) for url in source_urls):
            raise ValueError("Lesson source URLs must use HTTP or HTTPS")
        group = self._connection.execute(
            """
            SELECT g.applicability FROM lessons l
            JOIN learning_groups g
              ON g.sdk_id = l.sdk_id AND g.group_id = l.group_id
            WHERE l.sdk_id = ? AND l.lesson_id = ?
            """,
            (sdk_id, lesson_id),
        ).fetchone()
        if group is None:
            raise LookupError(f"Unknown lesson: {sdk_id}/{lesson_id}")
        if group["applicability"] != "supported":
            raise ValueError("Review and mark the lesson's learning group supported first")
        with self._connection:
            cursor = self._connection.execute(
                """
                UPDATE lessons
                SET source_urls_json = ?, source_checked_at = ?, status = 'ready'
                WHERE sdk_id = ? AND lesson_id = ?
                """,
                (json.dumps(source_urls), checked_at, sdk_id, lesson_id),
            )
            if cursor.rowcount != 1:
                raise LookupError(f"Unknown lesson: {sdk_id}/{lesson_id}")

    def get_lesson(self, sdk_id: str, lesson_id: str) -> Lesson | None:
        row = self._connection.execute(
            """
            SELECT l.*, g.applicability
            FROM lessons l JOIN learning_groups g
              ON g.sdk_id = l.sdk_id AND g.group_id = l.group_id
            WHERE l.sdk_id = ? AND l.lesson_id = ?
            """,
            (sdk_id, lesson_id),
        ).fetchone()
        if row is None:
            return None
        prerequisites = self._connection.execute(
            """
            SELECT prerequisite_lesson_id FROM lesson_prerequisites
            WHERE sdk_id = ? AND lesson_id = ? ORDER BY prerequisite_lesson_id
            """,
            (sdk_id, lesson_id),
        ).fetchall()
        return Lesson(
            sdk_id=row["sdk_id"],
            lesson_id=row["lesson_id"],
            group_id=row["group_id"],
            ordinal=row["ordinal"],
            title=row["title"],
            concept=row["concept"],
            architecture=row["architecture"],
            execution_flow=row["execution_flow"],
            practical=row["practical"],
            expected_output=row["expected_output"],
            common_errors=tuple(json.loads(row["common_errors_json"])),
            assessment_questions=tuple(json.loads(row["assessment_questions_json"])),
            source_urls=tuple(json.loads(row["source_urls_json"])),
            source_checked_at=row["source_checked_at"],
            estimated_minutes=row["estimated_minutes"],
            prerequisites=tuple(item["prerequisite_lesson_id"] for item in prerequisites),
        )

    def lesson_status(self, sdk_id: str, lesson_id: str) -> str | None:
        row = self._connection.execute(
            "SELECT status FROM learner_progress WHERE sdk_id = ? AND lesson_id = ?",
            (sdk_id, lesson_id),
        ).fetchone()
        return row["status"] if row else None

    def lesson_is_ready(self, sdk_id: str, lesson_id: str) -> bool:
        row = self._connection.execute(
            """
            SELECT l.status, g.applicability
            FROM lessons l JOIN learning_groups g
              ON g.sdk_id = l.sdk_id AND g.group_id = l.group_id
            WHERE l.sdk_id = ? AND l.lesson_id = ?
            """,
            (sdk_id, lesson_id),
        ).fetchone()
        return bool(row and row["status"] == "ready" and row["applicability"] == "supported")

    def get_track(self, sdk_id: str) -> SdkTrack | None:
        row = self._connection.execute(
            "SELECT * FROM sdk_registry WHERE sdk_id = ?", (sdk_id,)
        ).fetchone()
        if row is None:
            return None
        return SdkTrack(
            sdk_id=row["sdk_id"],
            display_name=row["display_name"],
            provider=row["provider"],
            kind=row["kind"],
            package_names=tuple(json.loads(row["package_names_json"])),
            languages=tuple(json.loads(row["languages_json"])),
            official_sources=tuple(json.loads(row["official_sources_json"])),
            sources_checked_at=row["sources_checked_at"],
        )

    def list_tracks(self) -> tuple[SdkTrack, ...]:
        rows = self._connection.execute(
            "SELECT sdk_id FROM sdk_registry ORDER BY display_name COLLATE NOCASE"
        ).fetchall()
        tracks = (self.get_track(row["sdk_id"]) for row in rows)
        return tuple(track for track in tracks if track is not None)

    def list_groups(self, sdk_id: str) -> tuple[LearningGroup, ...]:
        rows = self._connection.execute(
            """
            SELECT * FROM learning_groups WHERE sdk_id = ? ORDER BY ordinal
            """,
            (sdk_id,),
        ).fetchall()
        return tuple(
            LearningGroup(
                sdk_id=row["sdk_id"],
                group_id=row["group_id"],
                ordinal=row["ordinal"],
                title=row["title"],
                description=row["description"],
                applicability=row["applicability"],
                review_sources=tuple(json.loads(row["review_sources_json"])),
                reviewed_at=row["reviewed_at"],
            )
            for row in rows
        )

    def register_doc_source(self, source: DocSource) -> None:
        if not source.source_id.strip() or not source.source_kind.strip():
            raise ValueError("Documentation source identifier and kind are required")
        values = (
            source.source_id,
            source.sdk_id,
            source.url,
            source.source_kind,
            int(source.active),
        )
        with self._connection:
            self._connection.execute(
                """
                INSERT OR IGNORE INTO doc_sources (
                    source_id, sdk_id, url, source_kind, active, etag, last_modified,
                    last_checked_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    *values,
                    source.etag,
                    source.last_modified,
                    source.last_checked_at,
                ),
            )
            row = self._connection.execute(
                """
                SELECT source_id, sdk_id, url, source_kind, active
                FROM doc_sources WHERE source_id = ?
                """,
                (source.source_id,),
            ).fetchone()
            if tuple(row) != values:
                raise ValueError(f"Documentation source already differs: {source.source_id}")

    def get_doc_source(self, source_id: str) -> DocSource | None:
        row = self._connection.execute(
            "SELECT * FROM doc_sources WHERE source_id = ?", (source_id,)
        ).fetchone()
        return _doc_source(row) if row else None

    def list_doc_sources(self, sdk_id: str, *, active_only: bool = True) -> tuple[DocSource, ...]:
        where_active = "AND active = 1" if active_only else ""
        rows = self._connection.execute(
            f"""
            SELECT * FROM doc_sources
            WHERE sdk_id = ? {where_active}
            ORDER BY source_id
            """,
            (sdk_id,),
        ).fetchall()
        return tuple(_doc_source(row) for row in rows)

    def latest_doc_snapshot(self, source_id: str) -> DocSnapshot | None:
        row = self._connection.execute(
            """
            SELECT snap.*, source.sdk_id FROM doc_snapshots snap
            JOIN doc_sources source ON source.source_id = snap.source_id
            WHERE snap.source_id = ? ORDER BY snap.snapshot_id DESC LIMIT 1
            """,
            (source_id,),
        ).fetchone()
        return _doc_snapshot(row) if row else None

    def add_doc_snapshot(
        self,
        *,
        source_id: str,
        content_hash: str,
        version: str | None,
        retrieved_at: str,
        content: str,
        chunks: tuple[str, ...],
        etag: str | None,
        last_modified: str | None,
    ) -> tuple[DocSnapshot, DocSnapshot | None, bool]:
        if not chunks or any(not chunk.strip() for chunk in chunks):
            raise ValueError("At least one non-empty documentation chunk is required")
        source = self.get_doc_source(source_id)
        if source is None or not source.active:
            raise LookupError(f"Unknown or inactive documentation source: {source_id}")
        previous = self.latest_doc_snapshot(source_id)
        with self._connection:
            self._connection.execute(
                """
                UPDATE doc_sources
                SET last_checked_at = ?, etag = COALESCE(?, etag),
                    last_modified = COALESCE(?, last_modified)
                WHERE source_id = ?
                """,
                (retrieved_at, etag, last_modified, source_id),
            )
            if previous and previous.content_hash == content_hash:
                return previous, previous, False

            cursor = self._connection.execute(
                """
                INSERT INTO doc_snapshots (
                    source_id, content_hash, version, retrieved_at, content
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (source_id, content_hash, version, retrieved_at, content),
            )
            snapshot_id = int(cursor.lastrowid)
            for chunk in chunks:
                self._connection.execute(
                    """
                    INSERT INTO doc_search (sdk_id, source_id, snapshot_id, content)
                    VALUES (?, ?, ?, ?)
                    """,
                    (source.sdk_id, source_id, snapshot_id, chunk),
                )
            row = self._connection.execute(
                """
                SELECT snap.*, source.sdk_id FROM doc_snapshots snap
                JOIN doc_sources source ON source.source_id = snap.source_id
                WHERE snap.snapshot_id = ?
                """,
                (snapshot_id,),
            ).fetchone()
            return _doc_snapshot(row), previous, True

    def mark_doc_source_checked(
        self,
        source_id: str,
        *,
        checked_at: str,
        etag: str | None = None,
        last_modified: str | None = None,
    ) -> None:
        with self._connection:
            cursor = self._connection.execute(
                """
                UPDATE doc_sources
                SET last_checked_at = ?, etag = COALESCE(?, etag),
                    last_modified = COALESCE(?, last_modified)
                WHERE source_id = ? AND active = 1
                """,
                (checked_at, etag, last_modified, source_id),
            )
            if cursor.rowcount != 1:
                raise LookupError(f"Unknown or inactive documentation source: {source_id}")

    def record_doc_change(
        self,
        *,
        source_id: str,
        previous_snapshot_id: int,
        snapshot_id: int,
        classification: str,
        detected_at: str,
        summary: str,
    ) -> DocChange:
        if not summary.strip():
            raise ValueError("Change summary must not be empty")
        source = self.get_doc_source(source_id)
        if source is None:
            raise LookupError(f"Unknown documentation source: {source_id}")
        snapshots = self._connection.execute(
            """
            SELECT COUNT(*) AS count FROM doc_snapshots
            WHERE source_id = ? AND snapshot_id IN (?, ?)
            """,
            (source_id, previous_snapshot_id, snapshot_id),
        ).fetchone()
        if snapshots["count"] != 2:
            raise ValueError("Change snapshots must both belong to the selected source")
        with self._connection:
            self._connection.execute(
                """
                INSERT OR IGNORE INTO doc_changes (
                    sdk_id, source_id, previous_snapshot_id, snapshot_id, classification,
                    detected_at, summary
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    source.sdk_id,
                    source_id,
                    previous_snapshot_id,
                    snapshot_id,
                    classification,
                    detected_at,
                    summary,
                ),
            )
            row = self._connection.execute(
                """
                SELECT * FROM doc_changes
                WHERE source_id = ? AND previous_snapshot_id = ? AND snapshot_id = ?
                """,
                (source_id, previous_snapshot_id, snapshot_id),
            ).fetchone()
            return _doc_change(row)

    def review_doc_change(self, change_id: int, review_status: str) -> None:
        if review_status not in {"reviewed", "ignored"}:
            raise ValueError("Change review status must be 'reviewed' or 'ignored'")
        with self._connection:
            cursor = self._connection.execute(
                "UPDATE doc_changes SET review_status = ? WHERE change_id = ?",
                (review_status, change_id),
            )
            if cursor.rowcount != 1:
                raise LookupError(f"Unknown documentation change: {change_id}")

    def review_group_suggestion(self, change_id: int, group_id: str, review_status: str) -> None:
        if review_status not in {"accepted", "ignored"}:
            raise ValueError("Suggestion status must be 'accepted' or 'ignored'")
        with self._connection:
            cursor = self._connection.execute(
                """
                UPDATE change_group_suggestions SET review_status = ?
                WHERE change_id = ? AND group_id = ?
                """,
                (review_status, change_id, group_id),
            )
            if cursor.rowcount != 1:
                raise LookupError(f"Unknown change/group suggestion: {change_id}/{group_id}")

    def review_change_lesson(
        self,
        change_id: int,
        sdk_id: str,
        lesson_id: str,
        review_status: str,
    ) -> None:
        if review_status not in {"reviewed", "not_affected"}:
            raise ValueError("Lesson review status must be 'reviewed' or 'not_affected'")
        with self._connection:
            cursor = self._connection.execute(
                """
                UPDATE change_lesson_links SET review_status = ?
                WHERE change_id = ? AND sdk_id = ? AND lesson_id = ?
                """,
                (review_status, change_id, sdk_id, lesson_id),
            )
            if cursor.rowcount != 1:
                raise LookupError(
                    f"Unknown change/lesson review: {change_id}/{sdk_id}/{lesson_id}"
                )

    def list_change_lesson_links(self, sdk_id: str) -> tuple[dict[str, object], ...]:
        rows = self._connection.execute(
            """
            SELECT link.change_id, link.lesson_id, link.review_status, lesson.title,
                   change.source_id, change.classification, change.detected_at
            FROM change_lesson_links link
            JOIN doc_changes change ON change.change_id = link.change_id
            JOIN lessons lesson
              ON lesson.sdk_id = link.sdk_id AND lesson.lesson_id = link.lesson_id
            WHERE link.sdk_id = ? AND link.review_status = 'review_pending'
            ORDER BY change.detected_at DESC, link.lesson_id
            """,
            (sdk_id,),
        ).fetchall()
        return tuple(dict(row) for row in rows)

    def add_change_group_suggestions(
        self,
        change_id: int,
        suggestions: tuple[tuple[str, str], ...],
    ) -> None:
        change = self._connection.execute(
            "SELECT sdk_id FROM doc_changes WHERE change_id = ?", (change_id,)
        ).fetchone()
        if change is None:
            raise LookupError(f"Unknown documentation change: {change_id}")
        with self._connection:
            for group_id, reason in suggestions:
                if not reason.strip():
                    raise ValueError("Group suggestion reason must not be empty")
                self._connection.execute(
                    """
                    INSERT OR IGNORE INTO change_group_suggestions (
                        change_id, sdk_id, group_id, reason
                    ) VALUES (?, ?, ?, ?)
                    """,
                    (change_id, change["sdk_id"], group_id, reason),
                )
                lessons = self._connection.execute(
                    """
                    SELECT lesson_id FROM lessons
                    WHERE sdk_id = ? AND group_id = ?
                    """,
                    (change["sdk_id"], group_id),
                ).fetchall()
                for lesson in lessons:
                    self._connection.execute(
                        """
                        INSERT OR IGNORE INTO change_lesson_links (
                            change_id, sdk_id, lesson_id
                        ) VALUES (?, ?, ?)
                        """,
                        (change_id, change["sdk_id"], lesson["lesson_id"]),
                    )

    def list_doc_changes(self, sdk_id: str, *, limit: int = 20) -> tuple[DocChange, ...]:
        if not 1 <= limit <= 100:
            raise ValueError("Change history limit must be between 1 and 100")
        rows = self._connection.execute(
            """
            SELECT * FROM doc_changes WHERE sdk_id = ?
            ORDER BY detected_at DESC, change_id DESC LIMIT ?
            """,
            (sdk_id, limit),
        ).fetchall()
        return tuple(_doc_change(row) for row in rows)

    def pending_change_suggestions(self, sdk_id: str) -> tuple[dict[str, object], ...]:
        rows = self._connection.execute(
            """
            SELECT change.change_id, change.source_id, change.classification,
                   change.detected_at, suggestion.group_id, grp.title, suggestion.reason
            FROM change_group_suggestions suggestion
            JOIN doc_changes change ON change.change_id = suggestion.change_id
            JOIN learning_groups grp
              ON grp.sdk_id = suggestion.sdk_id AND grp.group_id = suggestion.group_id
            WHERE suggestion.sdk_id = ? AND suggestion.review_status = 'pending'
            ORDER BY change.detected_at DESC, change.change_id DESC, grp.ordinal
            """,
            (sdk_id,),
        ).fetchall()
        return tuple(dict(row) for row in rows)

    def search_docs(
        self,
        sdk_id: str,
        fts_query: str,
        *,
        limit: int = 5,
    ) -> tuple[DocSearchResult, ...]:
        if not 1 <= limit <= 20:
            raise ValueError("Documentation result limit must be between 1 and 20")
        rows = self._connection.execute(
            """
            SELECT source.sdk_id, source.source_id, source.url, snap.snapshot_id,
                   snap.version, snap.retrieved_at, doc_search.content
            FROM doc_search
            JOIN doc_snapshots snap
              ON snap.snapshot_id = CAST(doc_search.snapshot_id AS INTEGER)
            JOIN doc_sources source ON source.source_id = doc_search.source_id
            WHERE doc_search MATCH ? AND doc_search.sdk_id = ? AND source.active = 1
              AND snap.snapshot_id = (
                  SELECT MAX(latest.snapshot_id)
                  FROM doc_snapshots latest
                  WHERE latest.source_id = source.source_id
              )
            ORDER BY bm25(doc_search) LIMIT ?
            """,
            (fts_query, sdk_id, limit),
        ).fetchall()
        return tuple(
            DocSearchResult(
                sdk_id=row["sdk_id"],
                source_id=row["source_id"],
                source_url=row["url"],
                snapshot_id=row["snapshot_id"],
                version=row["version"],
                retrieved_at=row["retrieved_at"],
                content=row["content"],
            )
            for row in rows
        )

    def prerequisites_complete(self, sdk_id: str, lesson_id: str) -> bool:
        row = self._connection.execute(
            """
            SELECT COUNT(*) AS remaining
            FROM lesson_prerequisites p
            LEFT JOIN learner_progress r
              ON r.sdk_id = p.sdk_id
             AND r.lesson_id = p.prerequisite_lesson_id
             AND r.status = 'completed'
            WHERE p.sdk_id = ? AND p.lesson_id = ? AND r.lesson_id IS NULL
            """,
            (sdk_id, lesson_id),
        ).fetchone()
        return row["remaining"] == 0

    def start_lesson(self, sdk_id: str, lesson_id: str) -> None:
        if not self.lesson_is_ready(sdk_id, lesson_id):
            raise ValueError(f"Lesson is not source-verified and available: {sdk_id}/{lesson_id}")
        if self.lesson_status(sdk_id, lesson_id) == "completed":
            raise ValueError(f"Lesson is already completed: {sdk_id}/{lesson_id}")
        if not self.prerequisites_complete(sdk_id, lesson_id):
            raise ValueError(f"Lesson prerequisites are incomplete: {sdk_id}/{lesson_id}")
        with self._connection:
            self._connection.execute(
                """
                INSERT INTO learner_progress (
                    sdk_id, lesson_id, status, updated_at
                ) VALUES (?, ?, 'in_progress', ?)
                ON CONFLICT(sdk_id, lesson_id) DO UPDATE SET
                    status = 'in_progress', updated_at = excluded.updated_at
                WHERE learner_progress.status != 'completed'
                """,
                (sdk_id, lesson_id, _now()),
            )

    def record_practical_result(self, sdk_id: str, lesson_id: str, passed: bool) -> None:
        self._require_in_progress(sdk_id, lesson_id)
        with self._connection:
            self._connection.execute(
                """
                INSERT INTO practical_runs (sdk_id, lesson_id, passed, recorded_at)
                VALUES (?, ?, ?, ?)
                """,
                (sdk_id, lesson_id, int(passed), _now()),
            )
            self._connection.execute(
                """
                UPDATE learner_progress
                SET practical_passed = ?, updated_at = ?
                WHERE sdk_id = ? AND lesson_id = ?
                """,
                (int(passed), _now(), sdk_id, lesson_id),
            )

    def record_assessment(self, sdk_id: str, lesson_id: str, score: float) -> None:
        if not 0 <= score <= 100:
            raise ValueError("Assessment score must be between 0 and 100")
        self._require_in_progress(sdk_id, lesson_id)
        with self._connection:
            self._connection.execute(
                """
                INSERT INTO assessment_attempts (sdk_id, lesson_id, score, recorded_at)
                VALUES (?, ?, ?, ?)
                """,
                (sdk_id, lesson_id, score, _now()),
            )
            self._connection.execute(
                """
                UPDATE learner_progress SET assessment_score = ?, updated_at = ?
                WHERE sdk_id = ? AND lesson_id = ?
                """,
                (score, _now(), sdk_id, lesson_id),
            )

    def complete_lesson(self, sdk_id: str, lesson_id: str) -> None:
        self._require_in_progress(sdk_id, lesson_id)
        row = self._connection.execute(
            """
            SELECT practical_passed, assessment_score FROM learner_progress
            WHERE sdk_id = ? AND lesson_id = ?
            """,
            (sdk_id, lesson_id),
        ).fetchone()
        if not row["practical_passed"]:
            raise ValueError("A validated practical is required before lesson completion")
        if row["assessment_score"] is None or row["assessment_score"] < PASSING_SCORE:
            raise ValueError(f"Assessment score must be at least {PASSING_SCORE}")
        if not self.prerequisites_complete(sdk_id, lesson_id):
            raise ValueError(f"Lesson prerequisites are incomplete: {sdk_id}/{lesson_id}")
        with self._connection:
            self._connection.execute(
                """
                UPDATE learner_progress
                SET status = 'completed', updated_at = ?
                WHERE sdk_id = ? AND lesson_id = ?
                """,
                (_now(), sdk_id, lesson_id),
            )

    def skip_lesson(self, sdk_id: str, lesson_id: str) -> None:
        if not self.lesson_is_ready(sdk_id, lesson_id):
            raise LookupError(f"Unknown or unavailable lesson: {sdk_id}/{lesson_id}")
        if self.lesson_status(sdk_id, lesson_id) == "completed":
            raise ValueError(f"Lesson is already completed: {sdk_id}/{lesson_id}")
        with self._connection:
            self._connection.execute(
                """
                INSERT INTO learner_progress (sdk_id, lesson_id, status, updated_at)
                VALUES (?, ?, 'skipped', ?)
                ON CONFLICT(sdk_id, lesson_id) DO UPDATE SET
                    status = 'skipped', updated_at = excluded.updated_at
                WHERE learner_progress.status != 'completed'
                """,
                (sdk_id, lesson_id, _now()),
            )

    def dashboard(self, sdk_id: str) -> TrackProgress:
        track = self._connection.execute(
            "SELECT display_name FROM sdk_registry WHERE sdk_id = ?", (sdk_id,)
        ).fetchone()
        if track is None:
            raise LookupError(f"Unknown SDK track: {sdk_id}")
        counts = self._connection.execute(
            """
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN l.status = 'ready' AND g.applicability = 'supported'
                         THEN 1 ELSE 0 END) AS verified,
                SUM(CASE WHEN p.status = 'completed' THEN 1 ELSE 0 END) AS completed,
                SUM(CASE WHEN l.status = 'ready'
                              AND g.applicability = 'supported'
                              AND (p.status IS NULL OR p.status = 'pending')
                         THEN 1 ELSE 0 END) AS pending,
                SUM(CASE WHEN l.status = 'ready'
                              AND g.applicability = 'supported'
                              AND COALESCE(p.practical_passed, 0) = 0
                              AND COALESCE(p.status, 'pending') NOT IN ('completed', 'skipped')
                         THEN 1 ELSE 0 END) AS pending_practicals,
                SUM(CASE WHEN p.status = 'in_progress' THEN 1 ELSE 0 END) AS in_progress
            FROM lessons l
            JOIN learning_groups g
              ON g.sdk_id = l.sdk_id AND g.group_id = l.group_id
            LEFT JOIN learner_progress p
              ON p.sdk_id = l.sdk_id AND p.lesson_id = l.lesson_id
            WHERE l.sdk_id = ?
            """,
            (sdk_id,),
        ).fetchone()
        completed_groups = self._connection.execute(
            """
            SELECT COUNT(*) AS completed FROM (
                SELECT g.group_id
                FROM learning_groups g
                JOIN lessons l
                  ON l.sdk_id = g.sdk_id AND l.group_id = g.group_id
                LEFT JOIN learner_progress p
                  ON p.sdk_id = l.sdk_id AND p.lesson_id = l.lesson_id
                WHERE g.sdk_id = ?
                  AND g.applicability = 'supported'
                  AND l.status = 'ready'
                GROUP BY g.group_id
                HAVING COUNT(*) = SUM(CASE WHEN p.status = 'completed' THEN 1 ELSE 0 END)
            )
            """,
            (sdk_id,),
        ).fetchone()["completed"]
        current = self._connection.execute(
            """
            SELECT p.lesson_id, l.group_id FROM learner_progress p
            JOIN lessons l ON l.sdk_id = p.sdk_id AND l.lesson_id = p.lesson_id
            WHERE p.sdk_id = ? AND p.status = 'in_progress'
            ORDER BY p.updated_at DESC LIMIT 1
            """,
            (sdk_id,),
        ).fetchone()
        assessment = self._connection.execute(
            """
            SELECT score FROM assessment_attempts
            WHERE sdk_id = ? ORDER BY attempt_id DESC LIMIT 1
            """,
            (sdk_id,),
        ).fetchone()
        next_lesson = self.recommended_lesson_id(sdk_id)
        return TrackProgress(
            sdk_id=sdk_id,
            display_name=track["display_name"],
            total_lessons=counts["total"],
            verified_lessons=counts["verified"] or 0,
            completed_lessons=counts["completed"] or 0,
            completed_groups=completed_groups,
            pending_lessons=counts["pending"] or 0,
            pending_practicals=counts["pending_practicals"] or 0,
            in_progress_lessons=counts["in_progress"] or 0,
            latest_assessment_score=assessment["score"] if assessment else None,
            next_lesson_id=next_lesson,
            current_lesson_id=current["lesson_id"] if current else None,
            current_group_id=current["group_id"] if current else None,
        )

    def recommended_lesson_id(self, sdk_id: str) -> str | None:
        rows = self._connection.execute(
            """
            SELECT l.lesson_id
            FROM lessons l
            JOIN learning_groups g
              ON g.sdk_id = l.sdk_id AND g.group_id = l.group_id
            LEFT JOIN learner_progress p
              ON p.sdk_id = l.sdk_id AND p.lesson_id = l.lesson_id
            WHERE l.sdk_id = ?
              AND l.status = 'ready'
              AND g.applicability = 'supported'
              AND COALESCE(p.status, 'pending') NOT IN ('completed', 'skipped')
            ORDER BY g.ordinal, l.ordinal
            """,
            (sdk_id,),
        ).fetchall()
        for row in rows:
            if self.prerequisites_complete(sdk_id, row["lesson_id"]):
                return row["lesson_id"]
        return None

    def in_progress_lesson_id(self, sdk_id: str) -> str | None:
        row = self._connection.execute(
            """
            SELECT lesson_id FROM learner_progress
            WHERE sdk_id = ? AND status = 'in_progress'
            ORDER BY updated_at DESC LIMIT 1
            """,
            (sdk_id,),
        ).fetchone()
        return row["lesson_id"] if row else None

    def _require_in_progress(self, sdk_id: str, lesson_id: str) -> None:
        if self.lesson_status(sdk_id, lesson_id) != "in_progress":
            raise ValueError(f"Lesson must be in progress first: {sdk_id}/{lesson_id}")


def _doc_source(row: sqlite3.Row) -> DocSource:
    return DocSource(
        source_id=row["source_id"],
        sdk_id=row["sdk_id"],
        url=row["url"],
        source_kind=row["source_kind"],
        active=bool(row["active"]),
        etag=row["etag"],
        last_modified=row["last_modified"],
        last_checked_at=row["last_checked_at"],
    )


def _doc_snapshot(row: sqlite3.Row) -> DocSnapshot:
    return DocSnapshot(
        snapshot_id=row["snapshot_id"],
        source_id=row["source_id"],
        sdk_id=row["sdk_id"],
        content_hash=row["content_hash"],
        version=row["version"],
        retrieved_at=row["retrieved_at"],
        content=row["content"],
    )


def _doc_change(row: sqlite3.Row) -> DocChange:
    return DocChange(
        change_id=row["change_id"],
        sdk_id=row["sdk_id"],
        source_id=row["source_id"],
        previous_snapshot_id=row["previous_snapshot_id"],
        snapshot_id=row["snapshot_id"],
        classification=row["classification"],
        detected_at=row["detected_at"],
        summary=row["summary"],
        review_status=row["review_status"],
    )


def _now() -> str:
    return datetime.now(UTC).isoformat()
