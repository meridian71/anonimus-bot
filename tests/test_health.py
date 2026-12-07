from __future__ import annotations

import unittest
import urllib.error
import urllib.request

from anonimus_bot.health import start_health_server, stop_health_server


class HealthServerTests(unittest.TestCase):
    def test_health_returns_200_and_unknown_paths_return_404(self) -> None:
        server = start_health_server(port=0)
        try:
            port = server.server_address[1]

            with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=2) as response:
                self.assertEqual(response.status, 200)
                self.assertEqual(response.read(), b"ok\n")

            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/other", timeout=2)
            self.assertEqual(ctx.exception.code, 404)
            ctx.exception.close()
        finally:
            stop_health_server(server)


if __name__ == "__main__":
    unittest.main()
