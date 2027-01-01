"""Test helpers: puts ``src`` on the path and provides fake controller servers."""

import json
import os
import socket
import sys
import threading
import time

SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
if SRC not in sys.path:
    sys.path.insert(0, SRC)


class FakeController:
    """A minimal stand-in for the 8055 JSON-RPC control interface.

    Configure per-method behaviour before the client sends requests:

    * ``results[method]``: value (or ``callable(params) -> value``) to return.
      Unlisted methods return ``True``.
    * ``errors[method] = (code, message)``: reply with a JSON-RPC error.
    * ``silent``: methods that get no reply at all.
    * ``delays[method]``: seconds to wait before replying.
    * ``chunked``: methods whose reply is sent a few bytes at a time.
    """

    def __init__(self):
        self.results = {}
        self.errors = {}
        self.silent = set()
        self.delays = {}
        self.chunked = set()
        self.requests = []
        self.raw_lines = []
        self._server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._server.bind(("127.0.0.1", 0))
        self._server.listen(5)
        self.port = self._server.getsockname()[1]
        threading.Thread(target=self._serve, daemon=True).start()

    def methods(self):
        return [r["method"] for r in self.requests]

    def last(self, method):
        for request in reversed(self.requests):
            if request["method"] == method:
                return request
        raise AssertionError(f"{method} was never sent; sent: {self.methods()}")

    def close(self):
        self._server.close()

    def _serve(self):
        while True:
            try:
                conn, _ = self._server.accept()
            except OSError:
                return
            threading.Thread(target=self._handle, args=(conn,), daemon=True).start()

    def _handle(self, conn):
        buf = b""
        with conn:
            while True:
                try:
                    data = conn.recv(65536)
                except OSError:
                    return
                if not data:
                    return
                buf += data
                while b"\n" in buf:
                    line, buf = buf.split(b"\n", 1)
                    self.raw_lines.append(line)
                    request = json.loads(line)
                    self.requests.append(request)
                    try:
                        self._reply(conn, request)
                    except OSError:
                        return

    def _reply(self, conn, request):
        method = request["method"]
        if method in self.silent:
            return
        if method in self.delays:
            time.sleep(self.delays[method])
        if method in self.errors:
            code, message = self.errors[method]
            reply = {"jsonrpc": "2.0", "error": {"code": code, "message": message}, "id": request["id"]}
        else:
            value = self.results.get(method, True)
            if callable(value):
                value = value(request["params"])
            reply = {"jsonrpc": "2.0", "result": json.dumps(value), "id": request["id"]}
        data = (json.dumps(reply) + "\n").encode("utf-8")
        if method in self.chunked:
            step = max(1, len(data) // 6)
            for i in range(0, len(data), step):
                conn.sendall(data[i : i + step])
                time.sleep(0.02)
        else:
            conn.sendall(data)


class StreamServer:
    """Accepts one connection, sends ``payload``, then records what the client sends."""

    def __init__(self, payload: bytes, keep_open: bool = True):
        self.payload = payload
        self.keep_open = keep_open
        self.received = b""
        self.connected = threading.Event()
        self._server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._server.bind(("127.0.0.1", 0))
        self._server.listen(1)
        self.port = self._server.getsockname()[1]
        threading.Thread(target=self._serve, daemon=True).start()

    def _serve(self):
        try:
            conn, _ = self._server.accept()
        except OSError:
            return
        with conn:
            self.connected.set()
            # Let the client send its commands first (the log interface expects them).
            conn.settimeout(0.3)
            try:
                while True:
                    data = conn.recv(4096)
                    if not data:
                        break
                    self.received += data
                    if self.received.count(b"\n") >= 1 and not self.keep_open:
                        break
            except OSError:
                pass
            try:
                conn.sendall(self.payload)
            except OSError:
                return
            if self.keep_open:
                conn.settimeout(5)
                try:
                    while True:
                        data = conn.recv(4096)
                        if not data:
                            break
                        self.received += data
                except OSError:
                    pass

    def close(self):
        self._server.close()
