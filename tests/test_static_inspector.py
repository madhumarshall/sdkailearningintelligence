import tempfile
import unittest
from pathlib import Path

from sdkaiintelligence import (
    PackageInspectionError,
    compare_package_versions,
    inspect_package,
    read_symbol_source,
    render_package_report,
)


class StaticInspectorTests(unittest.TestCase):
    def test_inspects_symbols_and_imports_without_importing_source(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory) / "sample_sdk"
            root.mkdir()
            marker = root / "executed.txt"
            (root / "__init__.py").write_text(
                '"""Sample package."""\n'
                "from pathlib import Path\n"
                f"Path({str(marker)!r}).write_text('executed')\n"
                "import vendor_sdk.client\n"
                "from typing import Optional\n"
                "\n"
                "class Client(BaseClient):\n"
                '    """API client."""\n'
                "    @property\n"
                "    def ready(self) -> bool:\n"
                "        return True\n"
                "    def _send(self) -> str:\n"
                "        return helper()\n"
                "    def send(self, value: str = 'hello') -> Optional[str]:\n"
                '        """Send a request."""\n'
                "        return self._send() + value\n"
                "\n"
                "def helper() -> str:\n"
                "    return 'sent'\n"
                "\n"
                "def connect(endpoint: str, timeout: int = 5) -> Client:\n"
                "    return Client()\n",
                encoding="utf-8",
            )
            (root / "stream.py").write_text(
                "async def events(limit: int = 10):\n"
                "    yield limit\n",
                encoding="utf-8",
            )

            inspection = inspect_package(root, distribution_name="missing-sample-sdk")

            self.assertEqual(inspection.name, "sample_sdk")
            self.assertIsNone(inspection.installed_version)
            self.assertEqual(
                [module.name for module in inspection.modules],
                ["sample_sdk", "sample_sdk.stream"],
            )
            self.assertIn("vendor_sdk", inspection.external_imports)
            self.assertFalse(marker.exists())

            symbols = {
                symbol.qualified_name: symbol
                for module in inspection.modules
                for symbol in module.symbols
            }
            self.assertEqual(symbols["sample_sdk.Client"].base_classes, ("BaseClient",))
            self.assertEqual(
                symbols["sample_sdk.Client.send"].signature,
                "(self, value: str = 'hello') -> Optional[str]",
            )
            self.assertEqual(symbols["sample_sdk.Client.ready"].decorators, ("property",))
            self.assertEqual(
                symbols["sample_sdk.connect"].signature,
                "(endpoint: str, timeout: int = 5) -> Client",
            )
            self.assertEqual(
                symbols["sample_sdk.Client.send"].docstring,
                "Send a request.",
            )
            module = inspection.modules[0]
            local_calls = {
                (call.caller, call.expression): call.target for call in module.calls
            }
            self.assertEqual(
                local_calls[("sample_sdk.Client.send", "self._send")],
                "sample_sdk.Client._send",
            )
            self.assertEqual(
                local_calls[("sample_sdk.Client._send", "helper")],
                "sample_sdk.helper",
            )
            source = read_symbol_source(inspection, symbols["sample_sdk.Client.send"])
            self.assertIn("return self._send() + value", source)
            report = render_package_report(inspection)
            self.assertIn("not runtime-observed", report)
            self.assertIn("sample_sdk.Client.send", report)

    def test_single_file_path_has_no_duplicate_module_name(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            source = Path(temporary_directory) / "client.py"
            source.write_text("def send():\n    pass\n", encoding="utf-8")

            inspection = inspect_package(source)

            self.assertEqual(inspection.modules[0].name, "client")
            self.assertFalse(inspection.modules[0].is_package)

    def test_invalid_source_reports_parse_location(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            source = Path(temporary_directory) / "broken.py"
            source.write_text("def incomplete(:\n    pass\n", encoding="utf-8")

            with self.assertRaisesRegex(PackageInspectionError, r"broken\.py:1"):
                inspect_package(source)

    def test_missing_path_is_reported(self) -> None:
        with self.assertRaisesRegex(PackageInspectionError, "does not exist"):
            inspect_package(Path(tempfile.gettempdir()) / "missing-sdk-package")

    def test_version_comparison_reports_api_and_dependency_changes(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            previous_root = root / "previous" / "sample_sdk"
            current_root = root / "current" / "sample_sdk"
            previous_root.mkdir(parents=True)
            current_root.mkdir(parents=True)
            (previous_root / "__init__.py").write_text(
                "def stable(value: int) -> int:\n"
                "    return value\n"
                "\n"
                "def removed() -> None:\n"
                "    pass\n",
                encoding="utf-8",
            )
            (current_root / "__init__.py").write_text(
                "def stable(value: str) -> str:\n"
                "    return value\n"
                "\n"
                "def added() -> None:\n"
                "    pass\n",
                encoding="utf-8",
            )

            previous = inspect_package(previous_root, distribution_name="missing-sdk")
            current = inspect_package(current_root, distribution_name="missing-sdk")
            difference = compare_package_versions(previous, current)

            self.assertEqual(difference.added_symbols, ("sample_sdk.added",))
            self.assertEqual(difference.removed_symbols, ("sample_sdk.removed",))
            self.assertEqual(
                difference.changed_symbols[0].qualified_name,
                "sample_sdk.stable",
            )
            self.assertIn("signature", difference.changed_symbols[0].changed_fields)


if __name__ == "__main__":
    unittest.main()
