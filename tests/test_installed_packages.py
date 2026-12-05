import tempfile
import unittest
from importlib import metadata
from pathlib import Path
from unittest.mock import Mock, patch

from sdkaiintelligence.packages.installed import discover_installed_packages


class InstalledPackageTests(unittest.TestCase):
    def test_discovers_modules_from_metadata_without_importing(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            package = root / "example"
            package.mkdir()
            (package / "__init__.py").write_text("raise RuntimeError('must not import')")
            (package / "client.py").write_text("class Client:\n    pass\n")
            dist = Mock()
            dist.version = "1.2.3"
            dist.files = [
                metadata.PackagePath("example/__init__.py"),
                metadata.PackagePath("example/client.py"),
                metadata.PackagePath("../outside.py"),
            ]
            dist.locate_file.side_effect = lambda entry: root / str(entry)

            with patch("sdkaiintelligence.packages.installed.metadata.distribution", return_value=dist):
                result = discover_installed_packages(("example-dist",))

        self.assertEqual(result[0].version, "1.2.3")
        self.assertEqual([module.name for module in result[0].modules], ["example", "example.client"])

    def test_missing_package_and_unavailable_file_metadata_are_explicit(self) -> None:
        dist = Mock()
        dist.version = "2.0"
        dist.files = None
        dist.locate_file.return_value = "."
        with patch(
            "sdkaiintelligence.packages.installed.metadata.distribution",
            side_effect=[metadata.PackageNotFoundError, dist],
        ):
            missing, unknown = discover_installed_packages(("missing", "unknown", "@js/sdk"))

        self.assertIsNone(missing.version)
        self.assertEqual(unknown.version, "2.0")
        self.assertFalse(unknown.metadata_available)


if __name__ == "__main__":
    unittest.main()
