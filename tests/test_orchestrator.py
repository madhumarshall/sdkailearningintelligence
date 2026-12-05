import unittest

from sdkaiintelligence import (
    DuplicateSpecialistError,
    Orchestrator,
    SpecialistNotRegisteredError,
    SpecialistResponse,
)


class FakeSpecialist:
    def __init__(self, answer: str) -> None:
        self.answer_text = answer
        self.questions: list[str] = []

    def answer(self, question: str) -> SpecialistResponse:
        self.questions.append(question)
        return SpecialistResponse(self.answer_text, ("https://docs.example/",))


class OrchestratorTests(unittest.TestCase):
    def test_dispatches_only_to_the_selected_specialist(self) -> None:
        copilot = FakeSpecialist("Copilot answer")
        openai = FakeSpecialist("OpenAI answer")
        orchestrator = Orchestrator()
        orchestrator.register("Copilot", copilot)
        orchestrator.register("OpenAI", openai)

        response = orchestrator.dispatch(" COPILOT ", "How do sessions work?")

        self.assertEqual(response.answer, "Copilot answer")
        self.assertEqual(copilot.questions, ["How do sessions work?"])
        self.assertEqual(openai.questions, [])

    def test_unregistered_sdk_is_an_explicit_error(self) -> None:
        with self.assertRaises(SpecialistNotRegisteredError):
            Orchestrator().dispatch("claude", "Explain hooks")

    def test_duplicate_registration_is_rejected(self) -> None:
        orchestrator = Orchestrator()
        orchestrator.register("openai", FakeSpecialist("first"))

        with self.assertRaises(DuplicateSpecialistError):
            orchestrator.register(" OpenAI ", FakeSpecialist("second"))

    def test_empty_questions_and_identifiers_are_rejected(self) -> None:
        orchestrator = Orchestrator()
        orchestrator.register("openai", FakeSpecialist("answer"))

        with self.assertRaisesRegex(ValueError, "Question"):
            orchestrator.dispatch("openai", "  ")
        with self.assertRaisesRegex(ValueError, "SDK identifier"):
            orchestrator.dispatch(" ", "question")
        with self.assertRaisesRegex(ValueError, "SDK identifier"):
            orchestrator.register(" ", FakeSpecialist("answer"))


if __name__ == "__main__":
    unittest.main()
