"""One loopback model per session. The TellMesh agent owns remote authorization."""

import http.client
import json
import re
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

if __package__:
    from .authority import Authority
else:
    from authority import Authority

ORIGIN = "https://app.pagevm.com"
PORT = 17433
OLLAMA_PORT = 11434
NAME = re.compile(r"pagevm-[a-z0-9][a-z0-9-]{0,36}")


def ollama(path, data=None):
    con = http.client.HTTPConnection("127.0.0.1", OLLAMA_PORT, timeout=85)
    try:
        con.request(
            "GET" if data is None else "POST",
            "/api/" + path,
            body=None if data is None else json.dumps(data).encode(),
            headers={"Content-Type": "application/json"},
        )
        res = con.getresponse()
        if res.status != 200:
            raise ValueError("Ollama odrzuciła operację.")
        return json.loads(res.read(4 * 1024 * 1024))
    finally:
        con.close()


def models():
    return [
        m["name"]
        for m in ollama("tags")["models"]
        if not m.get("remote_host")
        and not m.get("remote_model")
        and m.get("digest")
        and m.get("size", 0) > 0
        and "cloud" not in m["name"].lower()
    ]


def local(name):
    if name not in models():
        raise ValueError("Wybierz zainstalowany model lokalny.")
    info = ollama("show", {"model": name})
    if (
        info.get("remote_host")
        or info.get("remote_model")
        or "completion" not in info.get("capabilities", [])
    ):
        raise ValueError("Wymagany jest lokalny model tekstowy Ollama.")


def create(base, name, system, temp):
    if not NAME.fullmatch(name) or not 0 <= temp <= 1.5 or len(system) > 2000:
        raise ValueError("Sprawdź nazwę, temperaturę i instrukcję.")
    local(base)
    if any(m["name"].split(":")[0] == name for m in ollama("tags")["models"]):
        raise ValueError("Nazwa jest już zajęta.")
    result = ollama(
        "create",
        {
            "model": name,
            "from": base,
            "system": system,
            "parameters": {"temperature": temp},
            "stream": False,
        },
    )
    if result.get("status") != "success":
        raise ValueError("Nie udało się utworzyć modelu.")
    return name + ":latest"


def generate(model, prompt, limit):
    local(model)
    result = ollama(
        "chat",
        {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "options": {"num_predict": limit},
            "think": False,
            "stream": False,
        },
    )
    text = result["message"]["content"]
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Brak tekstu odpowiedzi.")
    return text


class Session:
    def __init__(self, alias, token, model=None):
        if not NAME.fullmatch(alias) or not re.fullmatch(
            r"[A-Za-z0-9_-]{32,128}", token
        ):
            raise ValueError("Wymagana nazwa pagevm-… i klucz agenta (32–128 znaków).")
        self.alias, self.token, self.model = alias, token, model
        self.authority = Authority(alias, model, token)
        self.binding = {
            "scope": self.authority.scope,
            "service_ref": self.authority.service,
        }
        self.model_id = alias + ":latest"
        self.code = secrets.token_urlsafe(24)
        self.until = time.monotonic() + 3600
        self.pair_until = time.monotonic() + 180
        self.seen = 0
        self.session = None
        self.job = None
        self.cv = threading.Condition()
        self.active = True
        self.busy = threading.Lock()

    def close(self):
        with self.cv:
            self.active = False
            self.session = None
            self.job = None
            self.cv.notify_all()

    def authorized(self, action):
        if (
            not self.authority.allow(action)
            or not self.active
            or time.monotonic() >= self.until
        ):
            return False
        if self.model:
            return any(
                m["name"] == self.model
                and m.get("digest", "").removeprefix("sha256:") == self.authority.digest
                for m in ollama("tags")["models"]
            )
        return True

    def ready(self):
        return (
            self.active
            and time.monotonic() < self.until
            and time.time() < self.authority.until
            and (
                self.model is not None
                or (self.session is not None and time.monotonic() - self.seen < 18)
            )
        )

    def browser(self, path, key, body):
        if not self.active or time.monotonic() >= self.until or self.model is not None:
            return 410, {}
        if path == "/tab/pair" and (
            self.session
            or not secrets.compare_digest(key, self.code)
            or time.monotonic() > self.pair_until
            or body
            != {
                **self.binding,
                "model": self.alias,
                "sha256": self.authority.digest,
            }
            or not self.authorized("pair")
        ):
            return 403, {}
        with self.cv:
            if (
                self.model is not None
                or not self.active
                or time.monotonic() >= self.until
            ):
                return 410, {}
            if path == "/tab/pair":
                if (
                    self.session
                    or time.monotonic() > self.pair_until
                    or not secrets.compare_digest(key, self.code)
                    or body.get("model") != self.alias
                    or time.time() >= self.authority.until
                ):
                    return 403, {}
                self.session = secrets.token_urlsafe(32)
                self.seen = time.monotonic()
                return 200, {"session": self.session, **self.binding}
            if not self.session or not secrets.compare_digest(key, self.session):
                return 403, {}
            if path == "/tab/stop":
                self.close()
                return 200, {}
            if time.time() >= self.authority.until:
                self.close()
                return 410, {}
            if path == "/tab/next":
                self.seen = time.monotonic()
                self.cv.wait_for(
                    lambda: not self.active or (self.job and not self.job.get("sent")),
                    timeout=6,
                )
                if (
                    not self.active
                    or time.monotonic() >= self.until
                    or time.time() >= self.authority.until
                ):
                    return 200, {"closed": True}
                if not self.job or self.job.get("sent"):
                    return 200, {}
                self.job["sent"] = True
                return 200, {
                    **self.binding,
                    **{k: self.job[k] for k in ("id", "prompt", "limit")},
                }
            if path == "/tab/reply":
                if (
                    not self.job
                    or not self.job.get("sent")
                    or self.job["id"] != body.get("id")
                    or "answer" in self.job
                ):
                    return 409, {}
                answer = body.get("answer")
                self.job["answer"] = (
                    answer
                    if isinstance(answer, str) and 0 < len(answer) <= 12000
                    else ""
                )
                self.seen = time.monotonic()
                self.cv.notify_all()
                return 200, {}
            return 404, {}

    def chat(self, body):
        # The local agent authenticates via the key dedicated to this pinned binding.
        if any(k in body and body[k] != v for k, v in self.binding.items()) or any(
            k in body for k in ("identity", "grant_id", "binding", "sub")
        ):
            return 403, {}
        if body.get("model") != self.model_id or body.get("stream", False) is not False:
            return 400, {}
        messages = body.get("messages")
        limit = body.get("max_tokens", 128)
        if (
            not isinstance(messages, list)
            or not 1 <= len(messages) <= 8
            or type(limit) != int
            or not 1 <= limit <= 4096
        ):
            return 400, {}
        parts = []
        for m in messages:
            if (
                not isinstance(m, dict)
                or m.get("role") not in ("system", "user", "assistant")
                or not isinstance(m.get("content"), str)
            ):
                return 400, {}
            parts.append(m["content"])
        prompt = "\n".join(parts)
        if not prompt.strip() or len(prompt) > 4096:
            return 400, {}
        if not self.busy.acquire(False):
            return 429, {}
        try:
            if not self.ready():
                return 503, {}
            if not self.authorized("chat"):
                self.close()
                return 403, {}
            if self.model:
                answer = generate(self.model, prompt, min(limit, 512))
            else:
                with self.cv:
                    if not self.ready():
                        return 410, {}
                    self.job = {
                        "id": secrets.token_hex(16),
                        "prompt": prompt,
                        "limit": min(limit, 128),
                    }
                    self.cv.notify_all()
                    self.cv.wait_for(
                        lambda: not self.active or "answer" in self.job, timeout=85
                    )
                    answer = (self.job or {}).get("answer")
                    self.job = None
            if not self.active or time.monotonic() >= self.until:
                return 410, {}
            if not answer:
                return 503, {}
            if not self.authorized("chat"):
                self.close()
                return 403, {}
            return 200, {
                "id": "chatcmpl-" + secrets.token_hex(12),
                "object": "chat.completion",
                "created": int(time.time()),
                "model": self.model_id,
                "choices": [
                    {
                        "index": 0,
                        "message": {"role": "assistant", "content": answer},
                        "finish_reason": "stop",
                    }
                ],
            }
        finally:
            self.busy.release()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, status, data):
        raw = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(raw)))
        if (
            self.path.startswith("/tab/")
            and self.headers.get("Origin") == self.server.origin
        ):
            self.send_header("Access-Control-Allow-Origin", self.server.origin)
            self.send_header(
                "Access-Control-Allow-Headers", "Authorization, Content-Type"
            )
            self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
            self.send_header("Access-Control-Allow-Private-Network", "true")
        self.end_headers()
        self.wfile.write(raw)

    def handle_api(self):
        self.connection.settimeout(8)
        s = self.server.session
        if self.headers.get("Host") != "127.0.0.1:" + str(self.server.server_port):
            return 403, {}
        tab = self.path.startswith("/tab/")
        if tab:
            if self.headers.get("Origin") != self.server.origin:
                return 403, {}
            if self.command == "OPTIONS":
                return 200, {}
        elif self.headers.get("Origin") is not None:
            return 403, {}
        auth = self.headers.get("Authorization", "")
        if not auth.startswith("Bearer ") or not auth.isascii():
            return 401, {}
        key = auth[7:]
        if not tab:
            if not secrets.compare_digest(key, s.token):
                return 401, {}
            if self.command == "GET" and self.path == "/v1/models":
                if not s.ready():
                    return 503, {}
                if not s.authorized("models"):
                    return 403, {}
                return 200, {
                    "object": "list",
                    "data": [
                        {
                            "id": s.model_id,
                            "object": "model",
                            "owned_by": "pagevm",
                            **s.binding,
                        }
                    ],
                }
        if self.command != "POST":
            return 404, {}
        length = int(self.headers.get("Content-Length", "0"))
        if (
            length < 2
            or length > 65536
            or self.headers.get_content_type() != "application/json"
        ):
            return 400, {}
        body = json.loads(self.rfile.read(length))
        if not isinstance(body, dict):
            return 400, {}
        if tab:
            return s.browser(self.path, key, body)
        if self.path == "/v1/chat/completions":
            return s.chat(body)
        return 404, {}

    def do_GET(self):
        try:
            out = self.handle_api()
        except (ValueError, TypeError, KeyError, OSError, http.client.HTTPException):
            out = (502, {})
        self.reply(*out)

    do_POST = do_OPTIONS = do_GET


def serve(session, port=PORT):
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.session = session
    server.origin = ORIGIN
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server
