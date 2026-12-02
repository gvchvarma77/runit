import json, os, sys, threading, unittest
import urllib.error, urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import app


class ServiceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = app.make_server(0)  # port 0 = any free port
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def get(self, path):
        try:
            with urllib.request.urlopen(self.base + path, timeout=3) as r:
                return r.status, json.load(r)
        except urllib.error.HTTPError as e:
            return e.code, json.load(e)

    def test_health(self):
        self.assertEqual(self.get("/healthz"), (200, {"status": "ok"}))

    def test_greet_default(self):
        self.assertEqual(self.get("/greet"), (200, {"message": "hello, world"}))

    def test_greet_name(self):
        self.assertEqual(self.get("/greet?name=Veda"), (200, {"message": "hello, Veda"}))

    def test_unknown_is_404(self):
        self.assertEqual(self.get("/nope")[0], 404)

    def test_crash_disabled_by_default(self):
        self.assertEqual(self.get("/crash")[0], 404)


if __name__ == "__main__":
    unittest.main()
