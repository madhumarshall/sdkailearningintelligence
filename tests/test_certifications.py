import unittest

from sdkaiintelligence.certifications import CLAUDE, COPILOT, OPENAI_LEARNING


class CertificationTests(unittest.TestCase):
    def test_outline_objectives_have_original_concepts_usage_and_examples(self) -> None:
        self.assertEqual(len(CLAUDE.domains), 5)
        self.assertEqual([len(domain.topics) for domain in CLAUDE.domains], [7, 5, 6, 6, 6])
        self.assertEqual(len(COPILOT.domains), 6)
        for track in (COPILOT, CLAUDE):
            self.assertTrue(track.source.startswith("https://"))
            for domain in track.domains:
                for topic in domain.topics:
                    with self.subTest(track=track.title, topic=topic.title):
                        self.assertTrue(topic.concept)
                        self.assertTrue(topic.usage)
                        self.assertTrue(topic.example)

    def test_openai_learning_is_not_presented_as_a_certification(self) -> None:
        self.assertFalse(OPENAI_LEARNING.is_certification)
        self.assertIn("not a verified certification", OPENAI_LEARNING.title)
        self.assertTrue(all(topic.concept and topic.usage and topic.example
                            for domain in OPENAI_LEARNING.domains for topic in domain.topics))


if __name__ == "__main__":
    unittest.main()
