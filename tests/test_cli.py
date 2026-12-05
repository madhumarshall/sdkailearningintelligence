import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from sdkaiintelligence.cli import main
from sdkaiintelligence.learning import AcademyStore, LearningService
from sdkaiintelligence.packages.installed import InstalledModule, InstalledPackage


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

        self.assertIn("1. Choose an SDK", output.getvalue())
        self.assertIn("select an SDK", output.getvalue())
        self.assertIn("0. Exit", output.getvalue())

    def test_guided_explorer_shows_sdk_topics_without_starting_lesson(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            database = Path(temporary) / "academy.sqlite3"
            output = StringIO()
            with patch("builtins.input", side_effect=["1", "3", "1", "1", "", "0", "2", "0", "0", "0"]):
                with redirect_stdout(output):
                    self.assertEqual(main(["--db", str(database), "interactive"]), 0)
            with AcademyStore(database) as store:
                progress = LearningService(store).dashboard("openai-agents-python")

        self.assertIsNone(progress.current_lesson_id)
        self.assertEqual(progress.completed_lessons, 0)
        self.assertIn("=== OpenAI Agents SDK ===", output.getvalue())
        self.assertIn("Agents and execution", output.getvalue())
        self.assertIn("Function tools", output.getvalue())
        self.assertIn("from agents import Agent, Runner", output.getvalue())
        self.assertIn("Official source: https://openai.github.io", output.getvalue())

    def test_topic_shows_concept_usage_and_example_without_section_selection(self) -> None:
        output = StringIO()
        with patch("builtins.input", side_effect=["1", "4", "1", "2", "c", "q"]):
            with patch("sdkaiintelligence.cli._copy_example") as copy, redirect_stdout(output):
                main(["--db", ":memory:", "interactive"])
        text = output.getvalue()
        self.assertIn("Concept:", text)
        self.assertIn("How to use:", text)
        self.assertIn("Code example (python):", text)
        self.assertIn("client.messages.create(", text)
        self.assertEqual(text.count("=== Messages API ==="), 1)
        self.assertNotIn("Choose a section", text)
        copy.assert_called_once()

    def test_invalid_sdk_choice_does_not_repeat_the_group_menu(self) -> None:
        output = StringIO()
        with patch("builtins.input", side_effect=["1", "1", "9", "9", "q"]), redirect_stdout(output):
            main(["--db", ":memory:", "interactive"])
        text = output.getvalue()
        self.assertEqual(text.count("=== GitHub Copilot SDK ==="), 1)
        self.assertEqual(text.count("Choose a number shown above."), 2)
        self.assertNotIn("SDK details and official sources", text)

    def test_openai_and_mcp_components_are_in_topic_groups(self) -> None:
        from sdkaiintelligence.sdk_guides import groups_for

        for sdk_id, group, title in (
            ("openai-python", "RAG and vector search", "Embeddings and vectors"),
            ("mcp-python", "Transports and connections", "Stdio transport"),
        ):
            with self.subTest(sdk_id=sdk_id):
                topics = dict(groups_for(sdk_id))[group]
                topic = next(item for item in topics if item.title == title)
                self.assertTrue(topic.usage and topic.example)

    def test_claude_agent_topic_is_visible_without_search(self) -> None:
        output = StringIO()
        with patch("builtins.input", side_effect=["1", "5", "2", "1", "q"]), redirect_stdout(output):
            main(["--db", ":memory:", "interactive"])
        text = output.getvalue()
        self.assertIn("=== Interactive conversations ===", text)
        self.assertIn("ClaudeSDKClient", text)
        self.assertIn("How to use:", text)
        self.assertIn("Code example (python):", text)

    def test_google_topic_is_visible_without_search(self) -> None:
        output = StringIO()
        with patch("builtins.input", side_effect=["1", "n", "12", "1", "1", "q"]), redirect_stdout(output):
            main(["--db", ":memory:", "interactive"])
        text = output.getvalue()
        self.assertIn("=== Text generation and client ===", text)
        self.assertIn("client.interactions.create", text)
        self.assertIn("How to use:", text)
        self.assertIn("Code example (python):", text)

    def test_langchain_topic_is_visible_without_search(self) -> None:
        output = StringIO()
        with patch("builtins.input", side_effect=["1", "n", "16", "2", "1", "q"]), redirect_stdout(output):
            main(["--db", ":memory:", "interactive"])
        text = output.getvalue()
        self.assertIn("=== Agent with a custom tool ===", text)
        self.assertIn("create_agent", text)
        self.assertIn("How to use:", text)

    def test_langgraph_topic_is_visible_without_search(self) -> None:
        output = StringIO()
        with patch("builtins.input", side_effect=["1", "n", "n", "17", "1", "1", "q"]), redirect_stdout(output):
            main(["--db", ":memory:", "interactive"])
        text = output.getvalue()
        self.assertIn("=== State, nodes and edges ===", text)
        self.assertIn("StateGraph", text)
        self.assertIn("How to use:", text)

    def test_bedrock_topic_is_visible_without_search(self) -> None:
        output = StringIO()
        with patch("builtins.input", side_effect=["1", "8", "1", "1", "q"]), redirect_stdout(output):
            main(["--db", ":memory:", "interactive"])
        text = output.getvalue()
        self.assertIn("=== Converse with a model ===", text)
        self.assertIn("client.converse(", text)
        self.assertIn("How to use:", text)

    def test_qdrant_topic_is_visible_without_search(self) -> None:
        output = StringIO()
        with patch("builtins.input", side_effect=["1", "n", "n", "23", "1", "2", "q"]), redirect_stdout(output):
            main(["--db", ":memory:", "interactive"])
        text = output.getvalue()
        self.assertIn("=== Filter vector search by metadata ===", text)
        self.assertIn("query_filter=team_filter", text)
        self.assertIn("How to use:", text)

    def test_chroma_topic_is_visible_without_search(self) -> None:
        output = StringIO()
        with patch("builtins.input", side_effect=["1", "n", "9", "1", "2", "q"]), redirect_stdout(output):
            main(["--db", ":memory:", "interactive"])
        text = output.getvalue()
        self.assertIn("=== Filter by metadata ===", text)
        self.assertIn('where={"team": "platform"}', text)
        self.assertIn("How to use:", text)

    def test_faiss_topic_is_visible_without_search(self) -> None:
        output = StringIO()
        with patch("builtins.input", side_effect=["1", "n", "11", "1", "1", "q"]), redirect_stdout(output):
            main(["--db", ":memory:", "interactive"])
        text = output.getvalue()
        self.assertIn("=== Exact L2 vector search ===", text)
        self.assertIn("faiss.IndexFlatL2", text)
        self.assertIn("How to use:", text)

    def test_pgvector_topic_is_visible_without_search(self) -> None:
        output = StringIO()
        with patch("builtins.input", side_effect=["1", "n", "n", "22", "1", "1", "q"]), redirect_stdout(output):
            main(["--db", ":memory:", "interactive"])
        text = output.getvalue()
        self.assertIn("=== Nearest-neighbor queries ===", text)
        self.assertIn("Code example (sql):", text)
        self.assertIn("LIMIT 5", text)

    def test_explorer_displays_installed_module_api_without_import(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "sample.py"
            source.write_text("raise RuntimeError('must not import')\nclass Client:\n    pass\n")
            package = InstalledPackage(
                "sample-sdk", "1.0", (InstalledModule("sample", source),), True
            )
            output = StringIO()
            with patch("sdkaiintelligence.cli.discover_installed_packages", return_value=(package,)):
                with patch("builtins.input", side_effect=["1", "3", "a", "2", "1", "0", "q"]):
                    with redirect_stdout(output):
                        main(["--db", str(root / "academy.sqlite3"), "interactive"])

        self.assertIn("sample-sdk 1.0", output.getvalue())
        self.assertIn("class: sample.Client", output.getvalue())

    def test_explorer_navigates_user_provided_package_source(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            package = root / "example"
            package.mkdir()
            (package / "__init__.py").write_text("raise RuntimeError('must not import')\n")
            (package / "client.py").write_text("class Client:\n    pass\n")
            output = StringIO()
            choices = ["1", "3", "a", "3", str(package), "2", "0", "q"]
            with patch("builtins.input", side_effect=choices):
                with redirect_stdout(output):
                    main(["--db", str(root / "academy.sqlite3"), "interactive"])

        self.assertIn("SDK identity and version are not verified", output.getvalue())
        self.assertIn("example.client", output.getvalue())
        self.assertIn("class: example.client.Client", output.getvalue())

    def test_explorer_labels_missing_reviewed_topics(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = StringIO()
            with patch("builtins.input", side_effect=["1", "n", "10", "0", "0"]):
                with redirect_stdout(output):
                    main(["--db", str(Path(temporary) / "academy.sqlite3"), "interactive"])

        self.assertIn("Reviewed topic guides are not available", output.getvalue())

    def test_mcp_module_guide_shows_purpose_example_and_copy(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = StringIO()
            with patch("builtins.input", side_effect=["1", "6", "a", "1", "2", "c", "0", "0", "q"]):
                with patch("sdkaiintelligence.cli._copy_example") as copy:
                    with redirect_stdout(output):
                        main(["--db", str(Path(temporary) / "academy.sqlite3"), "interactive"])
        text = output.getvalue()
        self.assertIn("mcp.server [Python package]", text)
        self.assertIn("Purpose:", text)
        self.assertIn("from mcp.server import MCPServer", text)
        self.assertIn("not a complete module inventory", text)
        self.assertIn("@mcp.tool()", copy.call_args.args[0])

    def test_missing_module_guides_are_reported(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = StringIO()
            with patch("builtins.input", side_effect=["1", "1", "a", "1", "q"]):
                with redirect_stdout(output):
                    main(["--db", str(Path(temporary) / "academy.sqlite3"), "interactive"])
        self.assertIn("Reviewed module/package guides are not available", output.getvalue())

    def test_openai_modules_and_learning_show_copyable_examples(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = StringIO()
            choices = ["1", "2", "a", "1", "2", "0", "0", "0", "0",
                       "c", "3", "1", "1", "0", "0", "0", "q"]
            with patch("builtins.input", side_effect=choices), redirect_stdout(output):
                main(["--db", str(Path(temporary) / "academy.sqlite3"), "interactive"])
        text = output.getvalue()
        self.assertIn("client.responses [Client API resource]", text)
        self.assertNotIn("mcp.server [Python package]", text)
        self.assertIn("not a verified certification", text)
        self.assertIn('from openai import OpenAI\n\nclient = OpenAI()', text)

    def test_guided_track_selection_pages_and_allows_back(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = StringIO()
            with patch("builtins.input", side_effect=["4", "99", "n", "p", "0", "0"]):
                with redirect_stdout(output):
                    main(["--db", str(Path(temporary) / "academy.sqlite3"), "interactive"])

        self.assertIn("Choose a number shown above", output.getvalue())
        self.assertIn("p. Previous", output.getvalue())
        self.assertIn("n. Next", output.getvalue())
        self.assertIn("Goodbye.", output.getvalue())

    def test_existing_browse_choice_opens_selected_sdk_topics_directly(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = StringIO()
            with patch("builtins.input", side_effect=["4", "4", "1", "2", "", "0", "0", "0"]):
                with redirect_stdout(output):
                    main(["--db", str(Path(temporary) / "academy.sqlite3"), "interactive"])

        self.assertEqual(output.getvalue().count("Choose an SDK:"), 1)
        self.assertIn("=== Anthropic Python SDK ===", output.getvalue())
        self.assertIn("=== Messages API ===", output.getvalue())
        self.assertIn("from anthropic import Anthropic", output.getvalue())

    def test_anthropic_browser_groups_and_copies_selected_code(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = StringIO()
            choices = ["1", "4", "1", "2", "c", "", "0", "0", "0"]
            with patch("builtins.input", side_effect=choices):
                with patch("sdkaiintelligence.cli.shutil.which", return_value="clipboard-tool"):
                    with patch("sdkaiintelligence.cli.subprocess.run") as copy:
                        copy.return_value.returncode = 0
                        with redirect_stdout(output):
                            main(["--db", str(Path(temporary) / "academy.sqlite3"), "interactive"])

        text = output.getvalue()
        self.assertIn("Fundamentals (6 topics)", text)
        self.assertIn("Tools and MCP", text)
        self.assertIn("=== Messages API ===", text)
        self.assertIn("How to use:", text)
        self.assertIn("Code copied to clipboard.", text)
        self.assertIn("client.messages.create(", copy.call_args.kwargs["input"])
        self.assertNotIn("Search words", text)

    def test_copy_reports_unavailable_clipboard(self) -> None:
        from sdkaiintelligence.cli import _copy_example

        output = StringIO()
        with patch("sdkaiintelligence.cli.shutil.which", return_value=None), redirect_stdout(output):
            _copy_example("example")
        self.assertIn("Clipboard tool unavailable", output.getvalue())

    def test_copilot_groups_topics_and_back_navigation_work_offline(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = StringIO()
            choices = ["1", "1", "3", "1", "", "4", "", "0", "2", "1", "q"]
            with patch("builtins.input", side_effect=choices):
                with patch("sdkaiintelligence.docs.service.DocumentationService.refresh_sdk",
                           side_effect=AssertionError("unexpected network refresh")):
                    with redirect_stdout(output):
                        main(["--db", str(Path(temporary) / "academy.sqlite3"), "interactive"])

        text = output.getvalue()
        self.assertIn("Tools and integrations", text)
        self.assertIn("=== MCP servers ===", text)
        self.assertIn("=== Citations ===", text)
        self.assertIn("Example scenario:", text)
        self.assertIn("enable_citations", text)
        self.assertIn("How to use:", text)
        self.assertIn("How it works:", text)
        self.assertIn("async def create_docs_session(client, permissions):", text)
        self.assertIn("SessionEventType.ASSISTANT_MESSAGE_DELTA", text)
        self.assertIn("docs/features/mcp.md", text)
        self.assertIn("=== Streaming events ===", text)
        self.assertNotIn("Search words", text)
        self.assertEqual(text.count("Choose an SDK:"), 1)

    def test_agent_loop_displays_integration_guide_not_placeholder(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = StringIO()
            choices = ["1", "1", "1", "2", "", "0", "0", "0"]
            with patch("builtins.input", side_effect=choices), redirect_stdout(output):
                main(["--db", str(Path(temporary) / "academy.sqlite3"), "interactive"])

        text = output.getvalue()
        self.assertIn("=== The agent loop ===", text)
        self.assertIn("Your application -> SDK session -> Copilot runtime -> model", text)
        self.assertIn("How to use:", text)
        self.assertIn("async def answer(session, question):", text)
        self.assertIn("session.idle", text)
        self.assertIn("Expected result:", text)

    def test_exit_from_nested_menus(self) -> None:
        scenarios = (
            ["q"],
            ["1", "q"],
            ["1", "4", "q"],
            ["1", "4", "1", "q"],
            ["1", "4", "1", "2", "q"],
            ["1", "4", "a", "3", "q"],
            ["3", "4", "q"],
        )
        for choices in scenarios:
            with self.subTest(choices=choices):
                output = StringIO()
                with patch("builtins.input", side_effect=choices), redirect_stdout(output):
                    self.assertEqual(main(["--db", ":memory:", "interactive"]), 0)
                self.assertIn("q. Exit", output.getvalue())
                self.assertIn("Goodbye.", output.getvalue())

    def test_exit_from_module_browsers(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / "sample.py"
            source.write_text("class Client:\n    pass\n")
            package = InstalledPackage(
                "sample-sdk", "1.0", (InstalledModule("sample", source),), True
            )
            scenarios = (
                ["1", "4", "a", "2", "q"],
                ["1", "4", "a", "3", str(source), "q"],
            )
            for choices in scenarios:
                with self.subTest(choices=choices):
                    output = StringIO()
                    with patch("builtins.input", side_effect=choices):
                        with patch("sdkaiintelligence.cli.discover_installed_packages", return_value=(package,)):
                            with redirect_stdout(output):
                                main(["--db", ":memory:", "interactive"])
                    self.assertIn("q. Exit", output.getvalue())
                    self.assertIn("Goodbye.", output.getvalue())

    def test_anthropic_rag_and_autonomy_groups_are_browsable(self) -> None:
        output = StringIO()
        choices = ["1", "4", "7", "1", "q"]
        with patch("builtins.input", side_effect=choices), redirect_stdout(output):
            main(["--db", ":memory:", "interactive"])
        text = output.getvalue()
        self.assertIn("RAG and vector search (4 topics)", text)
        self.assertIn("Autonomous agents (1 topic)", text)
        self.assertIn("=== RAG: retrieval augmented generation ===", text)
        self.assertIn("external document retrieval", text)
        self.assertIn("keyword retrieval, not vector search", text)

    def test_guided_search_reports_no_saved_results(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = StringIO()
            with patch("builtins.input", side_effect=["3", "2", "responses", "0", "0"]):
                with redirect_stdout(output):
                    main(["--db", str(Path(temporary) / "academy.sqlite3"), "interactive"])

        self.assertIn("No matching saved documentation", output.getvalue())

    def test_search_finds_and_opens_agent_rag_guide_without_saved_docs(self) -> None:
        output = StringIO()
        choices = ["3", "3", "rag", "1", "q"]
        with patch("builtins.input", side_effect=choices), redirect_stdout(output):
            main(["--db", ":memory:", "interactive"])
        text = output.getvalue()
        self.assertIn("Available topic groups:", text)
        self.assertIn("RAG and vector search", text)
        self.assertIn("No matching saved documentation", text)
        self.assertIn("=== RAG with hosted file search ===", text)
        self.assertIn('FileSearchTool(vector_store_ids=["YOUR_VECTOR_STORE_ID"]', text)

    def test_nvidia_browse_and_latest_action(self) -> None:
        from sdkaiintelligence.latest import LatestRelease

        output = StringIO()
        release = LatestRelease("v1.2.3", "2026-01-01", "2026-12-05", "https://example.test")
        with patch("sdkaiintelligence.cli.check_latest_release", return_value=release) as check:
            with patch("builtins.input", side_effect=["u", "7", "2", "1", "q"]):
                with redirect_stdout(output):
                    main(["--db", ":memory:", "interactive"])
        check.assert_called_once_with("nvidia-nemo-agent-toolkit")
        text = output.getvalue()
        self.assertIn("Latest GitHub release: v1.2.3", text)
        self.assertIn("not verified for this release", text)
        self.assertIn("=== Embeddings for RAG ===", text)
        self.assertIn("Code example (yaml):", text)

    def test_latest_failure_does_not_claim_success(self) -> None:
        output = StringIO()
        with patch("sdkaiintelligence.cli.check_latest_release", side_effect=OSError("offline")):
            with patch("builtins.input", side_effect=["u", "7", "q"]):
                with redirect_stdout(output):
                    main(["--db", ":memory:", "interactive"])
        self.assertIn("Release check failed: offline", output.getvalue())
        self.assertNotIn("Latest GitHub release:", output.getvalue())

    def test_certification_tracks_show_complete_study_topic(self) -> None:
        for choices, expected in (
            (["c", "1", "1", "1", "q"], "Responsible AI principles"),
            (["c", "2", "1", "1", "q"], "1.1 Agent loops"),
        ):
            with self.subTest(certification=expected):
                output = StringIO()
                with patch("builtins.input", side_effect=choices), redirect_stdout(output):
                    main(["--db", ":memory:", "interactive"])
                text = output.getvalue()
                self.assertIn(expected, text)
                self.assertIn("Concept:", text)
                self.assertIn("How to use:", text)
                self.assertIn("Example:", text)
                self.assertIn("Source:", text)
                self.assertIn("not official exam questions", text)
                self.assertIn("Goodbye.", text)

    def test_mcp_sdk_has_browsable_topics_without_installing_package(self) -> None:
        output = StringIO()
        with patch("builtins.input", side_effect=["1", "6", "1", "1", "q"]):
            with redirect_stdout(output):
                main(["--db", ":memory:", "interactive"])
        text = output.getvalue()
        self.assertIn("Model Context Protocol Python SDK [9 topics]", text)
        self.assertIn("=== MCP tools ===", text)
        self.assertIn("MCPServer", text)
        self.assertNotIn("not installed", text)

    def test_search_can_browse_without_guessing_search_terms(self) -> None:
        output = StringIO()
        with patch("builtins.input", side_effect=["3", "7", "b", "2", "1", "q"]) as inputs:
            with redirect_stdout(output):
                main(["--db", ":memory:", "interactive"])
        self.assertIn("=== Embeddings for RAG ===", output.getvalue())
        self.assertTrue(any("b to browse" in call.args[0] for call in inputs.call_args_list))



if __name__ == "__main__":
    unittest.main()
