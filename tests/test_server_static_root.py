"""The feed HTTP server serves the feed directory and nothing else of the application."""

import http.client
import os
import sys
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import server  # noqa: E402  pylint: disable=wrong-import-position


class FeedServerRootTest(unittest.TestCase):
    def setUp(self):
        self._old_cwd = os.getcwd()
        self._tmp = tempfile.TemporaryDirectory()  # pylint: disable=consider-using-with
        app = Path(self._tmp.name)
        (app / "config.yaml").write_text("openai_api_key: sk-CANARY-CONFIG\n", encoding="utf-8")
        (app / ".env").write_text("TOKEN=CANARY-DOTENV\n", encoding="utf-8")
        static = app / server.STATIC_DIR
        static.mkdir(parents=True)
        (static / server.UGLYFEED_FILE).write_text("<rss>CANARY-FEED</rss>", encoding="utf-8")
        os.chdir(app)

        # Take the handler exactly as start_http_server builds it, then run it on loopback.
        with mock.patch.object(server, "HTTPServer", side_effect=RuntimeError("stop")) as cls:
            with self.assertRaises(RuntimeError):
                server.start_http_server(0)
        handler = cls.call_args.args[1]
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def tearDown(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        os.chdir(self._old_cwd)
        self._tmp.cleanup()

    def _request(self, method, path):
        conn = http.client.HTTPConnection("127.0.0.1", self.httpd.server_address[1], timeout=5)
        try:
            conn.request(method, path)
            response = conn.getresponse()
            return response.status, response.read().decode("utf-8", "replace")
        finally:
            conn.close()

    def test_config_file_is_not_served(self):
        status, body = self._request("GET", "/config.yaml")
        self.assertEqual(status, 404)
        self.assertNotIn("CANARY", body)

    def test_dotenv_is_not_served(self):
        status, body = self._request("GET", "/.env")
        self.assertEqual(status, 404)
        self.assertNotIn("CANARY", body)

    def test_head_does_not_confirm_config_file(self):
        status, _ = self._request("HEAD", "/config.yaml")
        self.assertEqual(status, 404)

    def test_root_listing_does_not_show_application_files(self):
        _, body = self._request("GET", "/")
        self.assertNotIn("config.yaml", body)
        self.assertNotIn(".env", body)

    def test_feed_is_still_served(self):
        status, body = self._request("GET", "/" + server.UGLYFEED_FILE)
        self.assertEqual(status, 200)
        self.assertIn("CANARY-FEED", body)


if __name__ == "__main__":
    unittest.main()
