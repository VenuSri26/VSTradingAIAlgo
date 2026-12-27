"""Desktop-only broker sign-in. The callback port is reserved only during login."""
import json
import os
import re
import secrets
import socket
import tempfile
import threading
import time
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

DASHBOARD = "http://127.0.0.1:8014"
CALLBACK = "/zerodha/callback"
TTL = 300
COOKIE = "vst_kite_login"


class Vault:
    def __init__(self, folder: Path):
        self.path = folder / "kite-primary.dpapi"

    def read(self):
        if not self.path.exists():
            return None
        import win32crypt
        raw = win32crypt.CryptUnprotectData(self.path.read_bytes(), None, None, None, 1)[1]
        return json.loads(raw)

    def session(self, folder):
        entry = self.read()
        return (entry["key"], entry["token"]) if entry and entry.get("token") else None

    def save(self, key, secret, token):
        import win32crypt
        raw = json.dumps(dict(key=key, secret=secret, token=token)).encode()
        encrypted = win32crypt.CryptProtectData(raw, "VSTradingAI Local", None, None, None, 1)
        with tempfile.NamedTemporaryFile(dir=self.path.parent, delete=False) as f:
            tmp = Path(f.name)
            f.write(encrypted)
        try:
            tmp.replace(self.path)
        finally:
            tmp.unlink(missing_ok=True)


def exchange(key, secret, request_token):
    from app.kite_reads import KiteConnect
    kite = KiteConnect(api_key=key, timeout=10)
    result = kite.generate_session(request_token, api_secret=secret)
    if not result.get("access_token") or result.get("api_key", key) != key:
        raise ValueError("Invalid session response")
    return result["access_token"]


class CallbackServer(HTTPServer):
    allow_reuse_address = False

    def server_bind(self):
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()

    def handle_error(self, request, client_address):
        # Never write a callback URL or broker exception to logs.
        pass


class Handler(BaseHTTPRequestHandler):
    timeout = 4

    def log_message(self, *args):
        pass

    def do_GET(self):
        login = self.server.login
        target = urlsplit(self.path)
        if (self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}"
                or target.path != CALLBACK or target.netloc or target.scheme):
            self.send_error(404)
            return
        cookies = SimpleCookie(self.headers.get("Cookie", ""))
        nonce = cookies.get(COOKIE)
        valid = login.finish(parse_qs(target.query, max_num_fields=16), nonce.value if nonce else "")
        self.send_response(303)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        if valid:
            self.send_header("Set-Cookie", f"{COOKIE}=; Path={CALLBACK}; HttpOnly; SameSite=Lax; Max-Age=0")
        self.send_header("Location", DASHBOARD + ("/settings" if valid else "/settings?login=unmatched"))
        self.end_headers()


class DesktopLogin:
    def __init__(self, vault, exchange_session=exchange, port=8000):
        self.vault, self.exchange, self.port = vault, exchange_session, port
        self.lock = threading.RLock()
        self.server = self.pending = None
        self.result = "IDLE"
        try:
            self.configured = bool(vault.read())
        except Exception:
            self.configured = False
            self.result = "STORAGE_UNAVAILABLE"

    def status(self):
        with self.lock:
            return {"configured": self.configured, "result": self.result}

    def start(self, key="", secret=""):
        with self.lock:
            if self.result == "EXCHANGING":
                raise RuntimeError("busy")
            if not key and not secret:
                saved = self.vault.read()
                if saved:
                    key, secret = saved["key"], saved["secret"]
            if not all(re.fullmatch(r"[A-Za-z0-9]{4,128}", s) for s in (key, secret)):
                raise ValueError("Both app settings are required")
            if self.server is None:
                self.server = CallbackServer(("127.0.0.1", self.port), Handler)
                self.server.timeout = .5
                self.server.login = self
                threading.Thread(target=self._listen, args=(self.server,), daemon=True).start()
            state, nonce = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
            self.pending = (state, nonce, time.monotonic() + TTL, key, secret)
            self.result = "WAITING"
            url = "https://kite.zerodha.com/connect/login?" + urlencode({
                "v": 3, "api_key": key, "redirect_params": urlencode({"vst_state": state})})
            return url, nonce

    def _listen(self, server):
        try:
            while True:
                with self.lock:
                    if not self.pending or self.server is not server:
                        return
                    if time.monotonic() >= self.pending[2]:
                        self.pending = None
                        self.result = "TIMEOUT"
                        return
                server.handle_request()
        finally:
            with self.lock:
                server.server_close()
                if self.server is server:
                    self.server = None

    def finish(self, query, cookie):
        with self.lock:
            if not self.pending:
                return False
            state, nonce, deadline, key, secret = self.pending
            values = query.get("vst_state", [])
            if (time.monotonic() >= deadline or len(values) != 1 or not values[0].isascii()
                    or not cookie.isascii() or not secrets.compare_digest(values[0], state)
                    or not secrets.compare_digest(cookie, nonce)):
                return False
            self.pending = None
            tokens = query.get("request_token", [])
            if len(tokens) != 1 or query.get("status", ["success"]) != ["success"]:
                self.result = "CANCELLED"
                return True
            self.result = "EXCHANGING"
        try:
            token = self.exchange(key, secret, tokens[0])
        except Exception:
            self.result = "EXCHANGE_FAILED"
            return True
        try:
            self.vault.save(key, secret, token)
        except Exception:
            self.result = "STORAGE_UNAVAILABLE"
            return True
        with self.lock:
            self.configured = True
            self.result = "SAVED"
        return True


def install(app, login):
    from fastapi import Request
    from fastapi.responses import RedirectResponse

    @app.post("/_desktop/kite/start", include_in_schema=False)
    async def start(request: Request):
        if (request.headers.get("origin") != DASHBOARD or
                request.headers.get("content-type", "").split(";")[0] != "application/x-www-form-urlencoded"):
            return RedirectResponse("/settings?login=denied", status_code=303)
        try:
            raw = await request.body()
            if len(raw) > 1024:
                raise ValueError()
            form = parse_qs(raw.decode(), max_num_fields=2)
            url, nonce = login.start(form.get("key", [""])[0].strip(), form.get("secret", [""])[0].strip())
        except OSError:
            return RedirectResponse("/settings?login=port", status_code=303)
        except ValueError:
            return RedirectResponse("/settings?login=invalid", status_code=303)
        except Exception:
            return RedirectResponse("/settings?login=failed", status_code=303)
        response = RedirectResponse(url, status_code=303, headers={"Cache-Control": "no-store"})
        response.set_cookie(COOKIE, nonce, max_age=TTL, path=CALLBACK, httponly=True, samesite="lax")
        return response
