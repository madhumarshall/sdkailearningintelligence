import ast
import unittest

from sdkaiintelligence.module_catalog import modules_for


class ModuleCatalogTests(unittest.TestCase):
    def test_examples_are_syntactically_valid_and_have_sources(self) -> None:
        for sdk_id in ("mcp-python", "openai-python", "anthropic-python", "openai-agents-python"):
            for entry in modules_for(sdk_id):
                with self.subTest(sdk_id=sdk_id, entry=entry.name):
                    self.assertTrue(entry.purpose and entry.usage and entry.requirements)
                    self.assertTrue(entry.source.startswith("https://"))
                    ast.parse(entry.example)

    def test_components_are_provider_specific_and_missing_is_explicit(self) -> None:
        self.assertIn("client.messages", {entry.name for entry in modules_for("anthropic-python")})
        self.assertNotIn("client.messages", {entry.name for entry in modules_for("openai-python")})
        self.assertTrue(modules_for("openai-agents-python"))
        self.assertEqual(modules_for("unknown-sdk"), ())


if __name__ == "__main__":
    unittest.main()
