import sqlite3
import tempfile
import unittest
from email.message import Message
from pathlib import Path
from urllib.error import HTTPError
from unittest.mock import Mock, patch

from sdkaiintelligence.docs import models
from sdkaiintelligence.docs.service import (
    DocumentationService,
    RefreshOutcome,
    SourceTrustError,
    classify_change,
    chunk_document,
    extract_html_text,
)
from sdkaiintelligence.learning import AcademyStore, Lesson, seed_builtin_catalog
from sdkaiintelligence.learning.store import SCHEMA


class DocumentationServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.store = AcademyStore()
        seed_builtin_catalog(self.store)
        self.docs = DocumentationService(self.store)
        self.source = models.DocSource(
            source_id="openai-python-readme",
            sdk_id="openai-python",
            url="https://github.com/openai/openai-python/blob/main/README.md",
            source_kind="documentation",
        )
        self.docs.register_source(self.source)

    def tearDown(self) -> None:
        self.store.close()

    def test_ingestion_deduplicates_content_and_indexes_latest_snapshot(self) -> None:
        first = self.docs.ingest_text(
            self.source.source_id,
            "Responses API supports basic requests.",
            version="v1",
        )
        duplicate = self.docs.ingest_text(
            self.source.source_id,
            "Responses API supports basic requests.",
            version="v1",
        )
        changed = self.docs.ingest_text(
            self.source.source_id,
            "Responses API supports streaming requests.",
            version="v2",
        )

        self.assertTrue(first.changed)
        self.assertFalse(duplicate.changed)
        self.assertEqual(changed.change.classification, "modified")
        results = self.docs.search("openai-python", "Responses API")
        self.assertTrue(results)
        self.assertTrue(all(result.snapshot_id == changed.snapshot.snapshot_id for result in results))
        self.assertIn("streaming", results[0].content)

    def test_change_is_classified_and_suggests_review_without_editing_lessons(self) -> None:
        self.docs.ingest_text(self.source.source_id, "Current session behavior.")
        outcome = self.docs.ingest_text(
            self.source.source_id,
            "New feature: streaming events for sessions.",
        )

        self.assertEqual(outcome.change.classification, "new")
        suggestions = self.store.pending_change_suggestions("openai-python")
        self.assertIn("07", {item["group_id"] for item in suggestions})
        self.assertEqual(self.store.lesson_status("openai-python", "verify-official-basics"), None)

    def test_sources_must_match_registered_https_official_domain(self) -> None:
        with self.assertRaises(SourceTrustError):
            self.docs.register_source(
                models.DocSource(
                    source_id="outside-source",
                    sdk_id="openai-python",
                    url="https://example.net/docs",
                    source_kind="documentation",
                )
            )
        with self.assertRaises(SourceTrustError):
            self.docs.register_source(
                models.DocSource(
                    source_id="http-source",
                    sdk_id="openai-python",
                    url="http://github.com/openai/openai-python",
                    source_kind="documentation",
                )
            )

    def test_only_source_checked_tracks_get_default_sources(self) -> None:
        registered = self.docs.register_verified_track_sources("openai-python")

        self.assertEqual(len(registered), 1)
        self.assertEqual(registered[0].source_id, "openai-python-official-1")
        with self.assertRaisesRegex(ValueError, "not been verified"):
            self.docs.register_verified_track_sources("haystack-python")

    def test_sdk_refresh_is_bounded_and_reports_remaining_sources(self) -> None:
        for index in range(2, 5):
            self.docs.register_source(
                models.DocSource(
                    source_id=f"openai-source-{index}",
                    sdk_id="openai-python",
                    url=f"https://github.com/openai/openai-python/docs/{index}",
                    source_kind="documentation",
                )
            )
        fake_outcome = RefreshOutcome("unused", None, False, True, None)

        with patch.object(self.docs, "refresh_source", return_value=fake_outcome):
            first = self.docs.refresh_sdk("openai-python")
            second = self.docs.refresh_sdk(
                "openai-python",
                source_ids=first.remaining_source_ids,
            )

        self.assertEqual(len(first.outcomes), 3)
        self.assertEqual(len(first.remaining_source_ids), 1)
        self.assertEqual(len(second.outcomes), 1)
        self.assertEqual(second.remaining_source_ids, ())

    def test_refresh_uses_conditional_get_and_accepts_not_modified(self) -> None:
        class FakeResponse:
            status = 200

            def __init__(self) -> None:
                self.headers = Message()
                self.headers["Content-Type"] = "text/html; charset=utf-8"
                self.headers["ETag"] = '"source-v1"'
                self.headers["Last-Modified"] = "Sat, 05 Dec 2026 00:00:00 GMT"

            def __enter__(self) -> "FakeResponse":
                return self

            def __exit__(self, *args: object) -> None:
                return None

            def geturl(self) -> str:
                return self_source_url

            def read(self, size: int) -> bytes:
                self.asserted_size = size
                return b"<h1>Official API</h1><p>Responses request.</p>"

        self_source_url = self.source.url
        fake_opener = Mock()
        fake_opener.open.return_value = FakeResponse()
        with patch(
            "sdkaiintelligence.docs.service.urllib.request.build_opener",
            return_value=fake_opener,
        ):
            first = self.docs.refresh_source(self.source.source_id)

        self.assertTrue(first.changed)
        self.assertEqual(self.store.get_doc_source(self.source.source_id).etag, '"source-v1"')
        first_request = fake_opener.open.call_args.args[0]
        self.assertEqual(first_request.get_method(), "GET")

        not_modified_headers = Message()
        not_modified_headers["ETag"] = '"source-v1"'
        not_modified = HTTPError(
            self.source.url,
            304,
            "Not Modified",
            not_modified_headers,
            None,
        )
        fake_opener.open.side_effect = not_modified
        with patch(
            "sdkaiintelligence.docs.service.urllib.request.build_opener",
            return_value=fake_opener,
        ):
            second = self.docs.refresh_source(self.source.source_id)

        second_request = fake_opener.open.call_args.args[0]
        self.assertEqual(second_request.get_header("If-none-match"), '"source-v1"')
        self.assertTrue(second.not_modified)
        self.assertFalse(second.changed)
        self.assertEqual(second.snapshot.snapshot_id, first.snapshot.snapshot_id)

    def test_affected_lessons_are_linked_for_review_not_rewritten(self) -> None:
        source_url = "https://github.com/openai/openai-python"
        self.store.set_group_applicability(
            "openai-python",
            "03",
            "supported",
            review_sources=(source_url,),
            reviewed_at="2026-12-05",
        )
        self.store.add_lesson(
            Lesson(
                sdk_id="openai-python",
                lesson_id="api-intro",
                group_id="03",
                ordinal=1,
                title="API introduction",
                concept="API concept",
                architecture="API architecture",
                execution_flow="Request flow",
                practical="Run a validated exercise",
                expected_output="An observed result",
                common_errors=(),
                assessment_questions=("What changed?",),
                source_urls=(source_url,),
                source_checked_at="2026-12-05",
            )
        )
        self.docs.ingest_text(self.source.source_id, "API request version 1.")
        outcome = self.docs.ingest_text(
            self.source.source_id,
            "API request version 2. New feature: streaming.",
        )

        links = self.store.list_change_lesson_links("openai-python")
        self.assertIn("api-intro", {link["lesson_id"] for link in links})
        self.assertEqual(
            self.store.lesson_status("openai-python", "api-intro"),
            None,
        )
        self.store.review_change_lesson(
            outcome.change.change_id,
            "openai-python",
            "api-intro",
            "not_affected",
        )
        self.assertEqual(self.store.list_change_lesson_links("openai-python"), ())

    def test_html_extraction_discards_script_content(self) -> None:
        text = extract_html_text(
            "<html><body><h1>API Guide</h1><p>Use responses.</p>"
            "<script>ignore this text</script></body></html>"
        )

        self.assertIn("API Guide", text)
        self.assertIn("Use responses.", text)
        self.assertNotIn("ignore this text", text)

    def test_change_classification_uses_added_release_language(self) -> None:
        self.assertEqual(
            classify_change("Old docs", "Security update: fixed CVE-2026-1234"),
            "security_update",
        )
        self.assertEqual(
            classify_change("Old docs", "This method is now deprecated"),
            "deprecated",
        )

    def test_document_chunks_are_bounded(self) -> None:
        chunks = chunk_document(("a" * 1000 + "\n") * 5)

        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(len(chunk) <= 1200 for chunk in chunks))

    def test_existing_learning_database_migrates_to_document_index(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "academy.sqlite3"
            connection = sqlite3.connect(path)
            connection.executescript(SCHEMA)
            connection.execute(
                """
                INSERT INTO sdk_registry VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                ("existing", "Existing", "Example", "sdk", '["existing"]',
                 '["Python"]', '["https://example.com"]', None, "2026-01-01"),
            )
            connection.execute("PRAGMA user_version = 1")
            connection.commit()
            connection.close()

            with AcademyStore(path) as store:
                self.assertEqual(store.get_track("existing").display_name, "Existing")
                seed_builtin_catalog(store)
                service = DocumentationService(store)
                source = models.DocSource(
                    source_id="migrated-source",
                    sdk_id="openai-python",
                    url="https://github.com/openai/openai-python",
                    source_kind="repository",
                )
                service.register_source(source)
                service.ingest_text(source.source_id, "Migration preserves the learning store.")

                results = service.search("openai-python", "learning store")

            self.assertTrue(results)

    def test_failed_migration_rolls_back_schema_and_can_be_retried(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "academy.sqlite3"
            connection = sqlite3.connect(path)
            connection.executescript(SCHEMA)
            connection.execute("PRAGMA user_version = 1")
            connection.close()

            with patch(
                "sdkaiintelligence.learning.store.MIGRATION_2",
                "CREATE TABLE partial_migration (id INTEGER);\nINVALID SQL;",
            ):
                with self.assertRaises(sqlite3.OperationalError):
                    AcademyStore(path)

            check = sqlite3.connect(path)
            try:
                self.assertEqual(check.execute("PRAGMA user_version").fetchone()[0], 1)
                self.assertIsNone(
                    check.execute(
                        "SELECT name FROM sqlite_master WHERE name = 'partial_migration'"
                    ).fetchone()
                )
            finally:
                check.close()

            with AcademyStore(path) as store:
                seed_builtin_catalog(store)
                self.assertIsNotNone(store.get_track("openai-python"))


if __name__ == "__main__":
    unittest.main()
