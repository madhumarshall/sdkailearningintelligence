import unittest
from contextlib import redirect_stdout
from io import StringIO
from types import ModuleType, SimpleNamespace
from unittest.mock import patch

from sdkaiintelligence.sdk_guides import GUIDES, groups_for, topics_for


class SdkGuideTests(unittest.TestCase):
    def test_examples_are_syntactically_valid_python(self) -> None:
        for sdk_id, topics in GUIDES.items():
            for topic in topics:
                with self.subTest(sdk_id=sdk_id, topic=topic.title):
                    if topic.example_language == "python":
                        compile(topic.example, topic.title, "exec")

    def test_nvidia_guides_cover_retrieval_and_integrations_without_provider_leakage(self) -> None:
        topics = topics_for("nvidia-nemo-agent-toolkit")
        groups = dict(groups_for("nvidia-nemo-agent-toolkit"))
        self.assertIn("RAG and vector search", groups)
        self.assertIn("Tools and integrations", groups)
        self.assertEqual(len(topics), 6)
        for topic in topics:
            self.assertTrue(topic.integration)
            self.assertTrue(topic.architecture)
            self.assertTrue(topic.example)
            self.assertTrue(topic.source.startswith("https://github.com/NVIDIA/"))
        self.assertNotIn("MCP tools", {topic.title for topic in topics_for("openai-python")})

    def test_guides_are_isolated_by_exact_sdk(self) -> None:
        agent_topics = topics_for("openai-agents-python")
        client_topics = topics_for("openai-python")

        self.assertIn("Multi-agent handoffs", {topic.title for topic in agent_topics})
        self.assertNotIn("Multi-agent handoffs", {topic.title for topic in client_topics})
        self.assertEqual(topics_for("unknown-sdk"), ())

    def test_copilot_groups_cover_feature_index_without_duplicate_topics(self) -> None:
        groups = groups_for("copilot-sdk")
        grouped_topics = [topic for _, topics in groups for topic in topics]
        titles = [topic.title for topic in grouped_topics]

        self.assertEqual(len(titles), len(set(titles)))
        self.assertEqual(set(grouped_topics), set(topics_for("copilot-sdk")))
        self.assertIn("Streaming events", titles)
        self.assertIn("MCP servers", titles)
        self.assertIn("Shell password prompts", titles)
        for topic in grouped_topics:
            self.assertTrue(topic.source.startswith("https://github.com/microsoft/copilot-sdk/"))
            if not topic.example:
                self.assertTrue(topic.usage)
                self.assertTrue(topic.scenario)

    def test_integration_guides_have_complete_content(self) -> None:
        details = [topic for topic in topics_for("copilot-sdk") if topic.integration]
        self.assertEqual(len(details), 16)
        for topic in details:
            with self.subTest(topic=topic.title):
                self.assertTrue(topic.architecture)
                self.assertTrue(topic.api)
                self.assertTrue(topic.example)
                self.assertTrue(topic.expected)
                self.assertTrue(topic.cautions)
                self.assertNotIn("approve_all", topic.example)

    def test_anthropic_guides_are_grouped_and_have_integration_details(self) -> None:
        groups = dict(groups_for("anthropic-python"))
        self.assertEqual(len(groups["Fundamentals"]), 6)
        self.assertIn("Tools and MCP", groups)
        self.assertIn("Production and reliability", groups)
        topics = topics_for("anthropic-python")
        self.assertEqual(len(topics), 22)
        self.assertIn("RAG and vector search", groups)
        self.assertIn("Autonomous agents", groups)
        self.assertEqual(len({topic.title for topic in topics}), len(topics))
        for topic in topics:
            with self.subTest(topic=topic.title):
                self.assertTrue(topic.integration)
                self.assertTrue(topic.architecture)
                self.assertTrue(topic.example)
                self.assertTrue(topic.expected)
                self.assertTrue(topic.cautions)
                self.assertTrue(topic.source.startswith("https://github.com/anthropics/"))

    def test_manual_tool_example_returns_matching_tool_results(self) -> None:
        class FakeMessages:
            def __init__(self):
                self.calls = []

            def create(self, **kwargs):
                self.calls.append(kwargs.copy())
                if len(self.calls) == 1:
                    return SimpleNamespace(
                        stop_reason="tool_use",
                        content=[SimpleNamespace(type="tool_use", id="tool-1",
                                                 name="lookup_term", input={"term": "SDK"})],
                    )
                return SimpleNamespace(
                    stop_reason="end_turn",
                    content=[SimpleNamespace(type="text", text="Software development kit")],
                )

        messages = FakeMessages()
        anthropic = ModuleType("anthropic")
        anthropic.Anthropic = lambda: SimpleNamespace(messages=messages)
        example = next(t.example for t in topics_for("anthropic-python")
                       if t.title == "Custom tools: manual integration")
        with patch.dict("sys.modules", {"anthropic": anthropic}):
            exec(compile(example, "tool example", "exec"), {})
        self.assertEqual(len(messages.calls), 2)
        results = messages.calls[1]["messages"][-1]["content"]
        self.assertEqual(results[0]["tool_use_id"], "tool-1")
        self.assertEqual(results[0]["content"], "Software development kit")

    def test_vector_example_ranks_and_rejects_invalid_vectors(self) -> None:
        example = next(t.example for t in topics_for("anthropic-python")
                       if t.title == "Vector similarity and indexing")
        namespace = {}
        output = StringIO()
        with redirect_stdout(output):
            exec(compile(example, "vector example", "exec"), namespace)
        self.assertTrue(output.getvalue().splitlines()[0].startswith("doc-a"))
        with self.assertRaises(ValueError):
            namespace["cosine"]([0.0], [1.0])
        with self.assertRaises(ValueError):
            namespace["cosine"]([1.0, 0.0], [1.0])

    def test_rag_example_passes_only_matching_documents_to_model(self) -> None:
        messages = SimpleNamespace()
        calls = []

        def create(**kwargs):
            calls.append(kwargs)
            return SimpleNamespace(content=[SimpleNamespace(type="text", text="An SDK has tools.")])

        messages.create = create
        anthropic = ModuleType("anthropic")
        anthropic.Anthropic = lambda: SimpleNamespace(messages=messages)
        example = next(t.example for t in topics_for("anthropic-python")
                       if t.title == "RAG: retrieval augmented generation")
        with patch.dict("sys.modules", {"anthropic": anthropic}), redirect_stdout(StringIO()):
            exec(compile(example, "rag example", "exec"), {})
        prompt = calls[0]["messages"][0]["content"]
        self.assertIn("[guide-1]", prompt)
        self.assertNotIn("[guide-2]", prompt)


class AgentLoopExampleTests(unittest.IsolatedAsyncioTestCase):
    async def test_agent_loop_example_returns_text_and_unsubscribes(self) -> None:
        class AssistantMessageData:
            content = "A useful answer"

        class Session:
            unsubscribed = False

            def on(self, handler):
                handler(SimpleNamespace(type="session.idle"))
                return self.unsubscribe

            def unsubscribe(self):
                self.unsubscribed = True

            async def send_and_wait(self, question):
                self.question = question
                return SimpleNamespace(data=AssistantMessageData())

        copilot = ModuleType("copilot")
        events = ModuleType("copilot.session_events")
        events.AssistantMessageData = AssistantMessageData
        topic = next(t for t in topics_for("copilot-sdk") if t.title == "The agent loop")
        namespace = {}
        with patch.dict("sys.modules", {"copilot": copilot, "copilot.session_events": events}):
            exec(compile(topic.example, topic.title, "exec"), namespace)
            session = Session()
            answer = await namespace["answer"](session, "What is an SDK?")

        self.assertEqual(answer, "A useful answer")
        self.assertEqual(session.question, "What is an SDK?")
        self.assertTrue(session.unsubscribed)


if __name__ == "__main__":
    unittest.main()
