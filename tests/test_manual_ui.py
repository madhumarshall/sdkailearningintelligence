import json
import threading
import unittest
from dataclasses import asdict
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from sdkaiintelligence.manual_catalog import manual_families
from runManuallyUi import BROWSER_CANDIDATES, browser_controller, build_catalog, create_server


class ManualUiTests(unittest.TestCase):
    def test_catalog_payload_covers_every_family_topic_and_field(self) -> None:
        expected_families = manual_families()
        payload = build_catalog()["families"]
        self.assertEqual(
            [family.family_id for family in expected_families],
            [family["family_id"] for family in payload],
        )
        for source, rendered in zip(expected_families, payload, strict=True):
            self.assertEqual(source.title, rendered["title"])
            self.assertEqual(source.summary, rendered["summary"])
            self.assertEqual(list(source.source_tracks), rendered["source_tracks"])
            self.assertEqual(
                [{"key": key, **asdict(topic)} for key, topic in source.topics],
                rendered["topics"],
            )

    def test_local_http_endpoints_and_quit(self) -> None:
        server = create_server(port=0)
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        base = f"http://127.0.0.1:{server.server_port}"
        try:
            with urlopen(base + "/") as response:
                body = response.read().decode("utf-8")
                self.assertEqual(200, response.status)
                self.assertIn("Display only", body)
                self.assertIn("Copy snippet", body)
            with urlopen(base + "/api/catalog") as response:
                payload = json.load(response)
                self.assertEqual(
                    sum(len(family.topics) for family in manual_families()),
                    sum(len(family["topics"]) for family in payload["families"]),
                )
            with self.assertRaises(HTTPError) as missing:
                urlopen(base + "/missing")
            self.assertEqual(404, missing.exception.code)
            missing.exception.close()
            with urlopen(Request(base + "/quit", method="POST")) as response:
                self.assertEqual({"status": "stopping"}, json.load(response))
        finally:
            thread.join(timeout=5)
            if thread.is_alive():
                server.shutdown()
                thread.join(timeout=5)
            server.server_close()
        self.assertFalse(thread.is_alive())

    def test_browser_selection_supports_ubuntu_and_windows_defaults(self) -> None:
        self.assertIn("firefox", BROWSER_CANDIDATES)
        self.assertIn("msedge", BROWSER_CANDIDATES["edge"])
        controller = object()
        with patch("runManuallyUi.webbrowser.get", return_value=controller) as get_browser:
            self.assertIs(controller, browser_controller("firefox"))
            self.assertEqual("firefox", get_browser.call_args.args[0])
        with patch("runManuallyUi.webbrowser.get", return_value=controller) as get_browser:
            self.assertIs(controller, browser_controller("default"))
            get_browser.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
