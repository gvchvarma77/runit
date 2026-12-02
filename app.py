import json
import logging
import os
import signal
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

PORT = int(os.environ.get("PORT", "8080"))
log = logging.getLogger("runit")


class Handler(BaseHTTPRequestHandler):
    def _send(self, status, body):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/healthz":
            self._send(200, {"status": "ok"})
        elif url.path == "/greet":
            name = parse_qs(url.query).get("name", ["world"])[0][:50]
            self._send(200, {"message": f"hello, {name}"})
        elif url.path == "/crash" and os.environ.get("ENABLE_CRASH") == "1":
            self._send(200, {"status": "crashing"})
            os._exit(1)  # demo only: proves auto-restart works
        else:
            self._send(404, {"error": "not found"})

    def log_message(self, fmt, *args):
        log.info("%s %s", self.address_string(), fmt % args)


def make_server(port=PORT):
    return ThreadingHTTPServer(("0.0.0.0", port), Handler)


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    server = make_server()
    server.daemon_threads = False  # wait for in-flight requests on shutdown

    def stop(signum, _frame):
        log.info("signal %s received, draining", signum)
        threading.Thread(target=server.shutdown).start()

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    log.info("listening on :%s", PORT)
    server.serve_forever()
    server.server_close()
    log.info("bye")


if __name__ == "__main__":
    main()
