import json
import unittest
from unittest.mock import MagicMock, patch

from sdkaiintelligence.latest import _NoRedirect, check_latest_release


class LatestReleaseTests(unittest.TestCase):
    def test_reads_bounded_metadata_from_explicit_repository(self) -> None:
        response = MagicMock()
        response.read.return_value = json.dumps(
            {"tag_name": "v1.2.3", "published_at": "2026-01-02T00:00:00Z"}
        ).encode()
        opener = MagicMock()
        opener.open.return_value.__enter__.return_value = response
        with patch("sdkaiintelligence.latest.urllib.request.build_opener", return_value=opener):
            result = check_latest_release("nvidia-nemo-agent-toolkit")
        self.assertEqual(result.tag, "v1.2.3")
        self.assertEqual(result.published_at, "2026-01-02T00:00:00Z")
        self.assertIn("NVIDIA/NeMo-Agent-Toolkit/releases/latest", result.source)
        self.assertIn("api.github.com/repos/NVIDIA/NeMo-Agent-Toolkit/releases/latest",
                      opener.open.call_args.args[0].full_url)
        response.read.assert_called_once_with(262145)

    def test_rejects_unknown_sources_invalid_data_and_redirects(self) -> None:
        with self.assertRaises(ValueError):
            check_latest_release("unverified")
        response = MagicMock()
        response.read.return_value = b'{"tag_name": "v1"}'
        opener = MagicMock()
        opener.open.return_value.__enter__.return_value = response
        with patch("sdkaiintelligence.latest.urllib.request.build_opener", return_value=opener):
            with self.assertRaises(ValueError):
                check_latest_release("openai-python")
        with self.assertRaises(ValueError):
            _NoRedirect().redirect_request(None, None, 302, "", None, "https://example.com")


if __name__ == "__main__":
    unittest.main()
