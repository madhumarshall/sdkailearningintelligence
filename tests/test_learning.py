import tempfile
import unittest
from pathlib import Path

from sdkaiintelligence.learning import (
    AcademyStore,
    LearningService,
    Lesson,
    SdkTrack,
    seed_builtin_catalog,
)


class LearningServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.store = AcademyStore()
        self.learning = LearningService(self.store)
        seed_builtin_catalog(self.store)

    def tearDown(self) -> None:
        self.store.close()

    def test_seeded_registry_has_independent_tracks_and_unreviewed_groups(self) -> None:
        tracks = self.store.list_tracks()
        self.assertGreaterEqual(len(tracks), 20)
        self.assertIn("openai-python", {track.sdk_id for track in tracks})
        self.assertIn("claude-agent-sdk-python", {track.sdk_id for track in tracks})

        groups = self.store.list_groups("openai-python")
        self.assertEqual(len(groups), 30)
        self.assertEqual(groups[0].applicability, "supported")
        self.assertEqual(groups[1].applicability, "unreviewed")

    def test_lesson_cannot_complete_without_practical_and_assessment(self) -> None:
        lesson = self.learning.next_lesson("openai-python")
        self.assertIsNotNone(lesson)
        self.learning.start_lesson("openai-python", lesson.lesson_id)

        with self.assertRaisesRegex(ValueError, "practical"):
            self.learning.complete_lesson("openai-python", lesson.lesson_id)

        self.learning.record_practical_result("openai-python", lesson.lesson_id, True)
        self.learning.record_assessment("openai-python", lesson.lesson_id, 69)
        with self.assertRaisesRegex(ValueError, "at least 70"):
            self.learning.complete_lesson("openai-python", lesson.lesson_id)

        self.learning.record_assessment("openai-python", lesson.lesson_id, 80)
        self.learning.complete_lesson("openai-python", lesson.lesson_id)

        progress = self.learning.dashboard("openai-python")
        self.assertEqual(progress.completed_lessons, 1)
        self.assertEqual(progress.completed_groups, 1)
        self.assertEqual(progress.pending_lessons, 0)
        self.assertEqual(progress.pending_practicals, 0)
        self.assertEqual(progress.latest_assessment_score, 80)
        self.assertIsNone(progress.current_lesson_id)

    def test_resume_returns_the_in_progress_lesson(self) -> None:
        lesson = self.learning.next_lesson("copilot-sdk")
        self.learning.start_lesson("copilot-sdk", lesson.lesson_id)

        resumed = self.learning.resume_lesson("copilot-sdk")

        self.assertEqual(resumed.lesson_id, lesson.lesson_id)

    def test_unreviewed_track_can_be_enabled_only_with_sourced_review(self) -> None:
        self.assertIsNone(self.learning.next_lesson("haystack-python"))
        with self.assertRaisesRegex(ValueError, "not source-verified"):
            self.learning.start_lesson("haystack-python", "verify-official-basics")

        source = "https://docs.haystack.deepset.ai/docs/intro"
        self.store.set_group_applicability(
            "haystack-python",
            "01",
            "supported",
            review_sources=(source,),
            reviewed_at="2026-12-05",
        )
        self.learning.verify_lesson(
            "haystack-python",
            "verify-official-basics",
            source_urls=(source,),
            checked_at="2026-12-05",
        )

        lesson = self.learning.next_lesson("haystack-python")
        self.assertEqual(lesson.lesson_id, "verify-official-basics")

    def test_prerequisites_gate_later_lessons(self) -> None:
        track = SdkTrack(
            sdk_id="sample-sdk",
            display_name="Sample SDK",
            provider="Example",
            kind="provider-client",
            package_names=("sample_sdk",),
            languages=("Python",),
            official_sources=("https://example.com/docs",),
            sources_checked_at="2026-12-05",
        )
        self.learning.register_track(track)
        followup = Lesson(
            sdk_id="sample-sdk",
            lesson_id="followup",
            group_id="01",
            ordinal=2,
            title="Follow-up",
            concept="Concept",
            architecture="Architecture",
            execution_flow="Flow",
            practical="Practical",
            expected_output="Output",
            common_errors=(),
            assessment_questions=("Question?",),
            source_urls=("https://example.com/docs",),
            source_checked_at="2026-12-05",
            prerequisites=("verify-official-basics",),
        )
        self.store.add_lesson(followup)

        with self.assertRaisesRegex(ValueError, "prerequisites"):
            self.learning.start_lesson("sample-sdk", "followup")

        first = self.learning.start_lesson("sample-sdk", "verify-official-basics")
        self.learning.record_practical_result("sample-sdk", first.lesson_id, True)
        self.learning.record_assessment("sample-sdk", first.lesson_id, 90)
        self.learning.complete_lesson("sample-sdk", first.lesson_id)
        self.assertEqual(self.learning.next_lesson("sample-sdk").lesson_id, "followup")

    def test_catalog_seeding_is_idempotent_and_conflicts_are_explicit(self) -> None:
        seed_builtin_catalog(self.store)
        self.assertEqual(len(self.store.list_tracks()), len(self.learning.all_progress()))

        with self.assertRaisesRegex(ValueError, "different metadata"):
            self.store.register_track(
                SdkTrack(
                    sdk_id="openai-python",
                    display_name="Different name",
                    provider="OpenAI",
                    kind="provider-client",
                    package_names=("openai",),
                    languages=("Python",),
                    official_sources=("https://github.com/openai/openai-python",),
                    sources_checked_at="2026-12-05",
                )
            )

    def test_assessment_score_is_bounded(self) -> None:
        lesson = self.learning.start_lesson("openai-python", "verify-official-basics")
        with self.assertRaisesRegex(ValueError, "between 0 and 100"):
            self.learning.record_assessment("openai-python", lesson.lesson_id, 101)

    def test_progress_persists_after_reopening_the_database(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            database_path = Path(temporary_directory) / "academy.sqlite3"
            store = AcademyStore(database_path)
            learning = LearningService(store)
            seed_builtin_catalog(store)
            lesson = learning.start_lesson("openai-python", "verify-official-basics")
            store.close()

            reopened = AcademyStore(database_path)
            progress = LearningService(reopened).dashboard("openai-python")

            self.assertEqual(progress.current_lesson_id, lesson.lesson_id)
            reopened.close()


if __name__ == "__main__":
    unittest.main()
