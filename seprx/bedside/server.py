"""The screen at the bed: one page in a browser, served by the standard library, no internet needed.

A button on this page can close a cuff on somebody's arm. Therefore the server listens on this computer only, and it
accepts a button press only from its own page: the request needs a header that a foreign web site cannot set.
"""
from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import resources

from ..io.device import SimDevice

FAULTS = {"light sensor unplugged": {"light_sensor_dead": 1}, "cuff leaks": {"leak": 20}, "arm moves": {"moving": 1},
          "STOP pressed": {"stop": 1}}
REPAIRED = {"light_sensor_dead": 0, "leak": 0.3, "moving": 0, "stop": 0}


class Screen:
    def __init__(self, runner, port: int = 8765):
        self.runner = runner
        self.fault = ""
        page = resources.files("seprx.bedside").joinpath("page.html").read_bytes()
        screen = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path == "/":
                    self._answer(200, page, "text/html; charset=utf-8")
                elif self.path == "/state":
                    self._answer(200, json.dumps(screen.state()).encode("utf-8"), "application/json")
                else:
                    self._answer(404, b"not found", "text/plain")

            def do_POST(self):
                host = self.headers.get("Host", "").rsplit(":", 1)[0]
                if self.headers.get("X-SepRx") != "screen" or host not in ("127.0.0.1", "localhost"):
                    return self._answer(403, b"only the page of this server may press buttons", "text/plain")
                try:
                    body = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 1000)))
                    screen.press(str(body["press"]), body.get("value"))
                except (ValueError, KeyError, TypeError) as exc:
                    return self._answer(400, str(exc).encode("utf-8"), "text/plain")
                self._answer(200, b"{}", "application/json")

            def _answer(self, code: int, body: bytes, kind: str):
                self.send_response(code)
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Frame-Options", "DENY")
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        self._server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
        self._server.daemon_threads = True
        self.url = f"http://127.0.0.1:{self._server.server_address[1]}/"

    def start(self) -> "Screen":
        threading.Thread(target=self._server.serve_forever, daemon=True).start()
        return self

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()

    def state(self) -> dict:
        out = self.runner.session.snapshot()
        if isinstance(self.runner.device, SimDevice):
            out["simulation"] = {"speed": self.runner.speed, "faults": list(FAULTS), "fault": self.fault}
        elif self.runner.simulated:
            out["simulation"] = {"speed": self.runner.speed, "faults": [], "fault": ""}
        return out

    def press(self, button: str, value=None) -> None:
        if button == "speed" and self.runner.simulated:
            self.runner.speed = min(max(float(value), 1.0), 200.0)
        elif button == "fault" and isinstance(self.runner.device, SimDevice):
            self.fault = value if value in FAULTS else ""
            self.runner.device.set(**{**REPAIRED, **FAULTS.get(self.fault, {})})
        else:
            # straight to the cable, not through the loop of the runner, which may be busy with a calculation
            self.runner.send(self.runner.session.request(button))
