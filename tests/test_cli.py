import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from sdkaiintelligence.cli import main
from sdkaiintelligence.learning import AcademyStore, LearningService


class CliTests(unittest.TestCase):
    def test_tracks_command_seeds_and_lists_catalog(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = StringIO()
            with redirect_stdout(output):
                result = main(["--db", str(Path(temporary) / "academy.sqlite3"), "tracks"])

        self.assertEqual(result, 0)
        self.assertIn("openai-python\tOpenAI\tprovider-client\tPython", output.getvalue())

    def test_inspect_package_can_render_json_without_database_access(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            package = Path(temporary) / "sample_pkg"
            package.mkdir()
            (package / "__init__.py").write_text("def answer() -> int:\n    return 42\n")
            output = StringIO()
            with redirect_stdout(output):
                result = main(["inspect-package", str(package), "--format", "json"])

        report = json.loads(output.getvalue())
        self.assertEqual(result, 0)
        self.assertEqual(report["name"], "sample_pkg")
        self.assertEqual(report["modules"][0]["symbols"][0]["name"], "answer")

    def test_interactive_lesson_resumes_across_invocations(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            database = Path(temporary) / "academy.sqlite3"
            first = StringIO()
            with patch("builtins.input", side_effect=["learn openai-python", "exit"]):
                with redirect_stdout(first):
                    self.assertEqual(main(["--db", str(database), "interactive"]), 0)
            with AcademyStore(database) as store:
                progress = LearningService(store).dashboard("openai-python")
                self.assertEqual(progress.current_lesson_id, "verify-official-basics")
                self.assertEqual(progress.completed_lessons, 0)
            second = StringIO()
            with patch("builtins.input", side_effect=["resume openai-python", "exit"]):
                with redirect_stdout(second):
                    self.assertEqual(main(["--db", str(database), "interactive"]), 0)

        self.assertIn("verify-official-basics", first.getvalue())
        self.assertIn("verify-official-basics", second.getvalue())

    def test_interactive_reports_unknown_track_and_unavailable_lesson(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = StringIO()
            with patch(
                "builtins.input",
                side_effect=["learn openai", "learn haystack-python", "invalid", "exit"],
            ):
                with redirect_stdout(output):
                    main(["--db", str(Path(temporary) / "academy.sqlite3"), "interactive"])

        self.assertIn("Unknown SDK track: openai", output.getvalue())
        self.assertIn("No available verified lesson for haystack-python", output.getvalue())
        self.assertIn("Unknown command", output.getvalue())

    def test_interactive_help_explains_how_to_start(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = StringIO()
            with patch("builtins.input", side_effect=["help", "exit"]):
                with redirect_stdout(output):
                    main(["--db", str(Path(temporary) / "academy.sqlite3"), "interactive"])

        self.assertIn("Start with: tracks", output.getvalue())
        self.assertIn("learn openai-python", output.getvalue())
        self.assertIn("Replace openai-python", output.getvalue())


if __name__ == "__main__":
    unittest.main()
