import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch

from sdkaiintelligence.cli import main
from sdkaiintelligence.manual_catalog import manual_families, manual_family_map
from sdkaiintelligence.manual_runner import copy_code, run_manual
from sdkaiintelligence.sdk_guides import groups_for, topics_for


class ManualRunnerTests(unittest.TestCase):
    def test_families_cover_requested_products(self) -> None:
        families = manual_family_map()
        self.assertTrue({
            "copilot",
            "openai-codex-chatgpt",
            "anthropic-claude",
            "nvidia-robotics",
            "shared-agent-engineering",
            "rag-vector-databases",
            "agentic-ai-autonomous-agents",
            "production-ai-engineering",
        }.issubset(families))
        self.assertTrue(families["copilot"].topics)
        self.assertTrue(families["openai-codex-chatgpt"].topics)
        self.assertTrue(families["anthropic-claude"].topics)
        self.assertTrue(families["nvidia-robotics"].topics)
        self.assertTrue(families["rag-vector-databases"].topics)
        self.assertTrue(families["production-ai-engineering"].topics)

    def test_cli_topics_are_present(self) -> None:
        families = manual_family_map()
        openai_keys = {key for key, _ in families["openai-codex-chatgpt"].topics}
        copilot_keys = {key for key, _ in families["copilot"].topics}
        claude_keys = {key for key, _ in families["anthropic-claude"].topics}
        self.assertIn("codex-cli", openai_keys)
        self.assertIn("chatgpt-product-vs-api", openai_keys)
        self.assertIn("copilot-cli", copilot_keys)
        self.assertIn("claude-code", claude_keys)

    def test_nvidia_robotics_has_sim_ros_lab_and_jetson_topics(self) -> None:
        topics = topics_for("nvidia-robotics")
        titles = {topic.title for topic in topics}
        self.assertIn("Isaac Sim application lifecycle", titles)
        self.assertIn("Isaac ROS 2 bridge launch", titles)
        self.assertIn("Isaac Lab reinforcement learning", titles)
        self.assertIn("Jetson deployment gate", titles)
        self.assertTrue(groups_for("nvidia-robotics"))
        self.assertEqual(len(manual_family_map()["nvidia-robotics"].topics), 8)

    def test_rag_family_groups_provider_and_vector_database_topics(self) -> None:
        family = manual_family_map()["rag-vector-databases"]
        keys = {key for key, _ in family.topics}
        self.assertTrue(any(key.startswith("openai-python:") for key in keys))
        self.assertTrue(any(key.startswith("anthropic-python:") for key in keys))
        for sdk_id in ("chroma", "faiss", "qdrant", "pgvector"):
            self.assertTrue(any(key.startswith(f"{sdk_id}:") for key in keys))

    def test_agentic_family_defines_industry_terms_and_provider_coverage(self) -> None:
        family = manual_family_map()["agentic-ai-autonomous-agents"]
        titles = {topic.title for _, topic in family.topics}
        for title in (
            "Agent, agentic AI, and autonomous agent",
            "Autonomy levels and human approval",
            "Agent loop and termination",
            "Memory, state, and context",
            "Planning and replanning",
            "Tool calling, schemas, and permissions",
            "Multi-agent roles and handoffs",
            "Agent evaluation and observability",
        ):
            self.assertIn(title, titles)
        self.assertTrue(any(key.startswith("openai-agents-python:") for key, _ in family.topics))
        self.assertTrue(any(key.startswith("claude-agent-sdk-python:") for key, _ in family.topics))

    def test_production_ai_engineering_covers_industry_gaps(self) -> None:
        family = manual_family_map()["production-ai-engineering"]
        titles = {topic.title for _, topic in family.topics}
        for title in (
            "AI engineer role map",
            "Evaluation datasets and release gates",
            "Prompt injection and tool trust boundaries",
            "Observability for LLM applications",
            "Fine-tuning, LoRA, and distillation decisions",
            "Local inference, quantization, and batching",
            "LLMOps release lifecycle",
            "Containers, Kubernetes, and AI scaling",
            "AI engineer portfolio sequence",
        ):
            self.assertIn(title, titles)
        self.assertGreaterEqual(len(family.topics), 18)

    def test_manual_list_is_non_interactive(self) -> None:
        output = StringIO()
        with redirect_stdout(output):
            self.assertEqual(run_manual(list_only=True), 0)
        text = output.getvalue()
        self.assertIn("[copilot]", text)
        self.assertIn("[nvidia-robotics]", text)
        self.assertIn("codex-cli", text)
        self.assertIn("Isaac Sim application lifecycle", text)
        self.assertIn("[rag-vector-databases]", text)
        self.assertIn("[agentic-ai-autonomous-agents]", text)
        self.assertIn("[production-ai-engineering]", text)

    def test_cli_manual_subcommand_lists_families(self) -> None:
        output = StringIO()
        with redirect_stdout(output):
            self.assertEqual(main(["manual", "--list"]), 0)
        self.assertIn("NVIDIA Robotics and Simulation", output.getvalue())

    def test_clipboard_copy_reports_failure_without_raising(self) -> None:
        with patch("subprocess.run") as run:
            run.return_value.returncode = 1
            with patch("shutil.which", return_value=None):
                copied, message = copy_code("print('x')")
        self.assertFalse(copied)
        self.assertTrue(message)


if __name__ == "__main__":
    unittest.main()
