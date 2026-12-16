"""Loopback-only tests. No real device, account or model configuration required."""

import http.client
import json
import secrets
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from app.desktop import bridge


class BridgeTests(unittest.TestCase):
    def setUp(self):
        self.key = secrets.token_urlsafe(32)
        auth = patch.object(bridge, "Authority")
        auth.start().return_value.configure_mock(
            scope="scope://d/o/p",
            service="service://d/o/p/onitok-test",
            until=9999999999,
            digest="b" * 64,
        )
        self.addCleanup(auth.stop)
        self.s = bridge.Session("onitok-test", self.key)
        self.body = {
            "model": "onitok-test:latest",
            "messages": [{"role": "user", "content": "input"}],
        }

    def tearDown(self):
        self.s.close()

    def pair(self):
        status, body = self.s.browser(
            "/tab/pair",
            self.s.code,
            {
                **self.s.binding,
                "model": "onitok-test",
                "sha256": self.s.authority.digest,
            },
        )
        self.assertEqual(status, 200)
        return body["session"]

    def test_pairing_is_scoped_single_use(self):
        self.assertEqual(
            self.s.browser("/tab/pair", self.s.code, {"model": "other"})[0], 403
        )
        self.pair()
        self.assertEqual(
            self.s.browser(
                "/tab/pair",
                self.s.code,
                {
                    **self.s.binding,
                    "model": "onitok-test",
                    "sha256": self.s.authority.digest,
                },
            )[0],
            403,
        )
        self.assertEqual(self.s.browser("/tab/stop", self.key, {})[0], 403)

    def test_offline_expiry(self):
        self.assertEqual(self.s.chat(self.body)[0], 503)
        self.s.pair_until = 0
        self.assertEqual(
            self.s.browser(
                "/tab/pair",
                self.s.code,
                {
                    **self.s.binding,
                    "model": "onitok-test",
                    "sha256": self.s.authority.digest,
                },
            )[0],
            403,
        )
        self.s.until = 0
        self.assertEqual(self.s.browser("/tab/pair", self.s.code, {})[0], 410)

    def test_bounded_request(self):
        for other in (
            {"model": "other"},
            {"stream": True},
            {"max_tokens": True},
            {"max_tokens": -1},
            {"messages": []},
            {"messages": [{"role": "user", "content": "x" * 4097}]},
        ):
            self.assertEqual(self.s.chat(self.body | other)[0], 400)

    def test_browser_reply_and_replay(self):
        key = self.pair()
        with ThreadPoolExecutor(1) as pool:
            result = pool.submit(self.s.chat, self.body)
            _, job = self.s.browser("/tab/next", key, {})
            self.assertEqual(job["prompt"], "input")
            self.assertEqual(self.s.chat(self.body)[0], 429)
            self.assertEqual(self.s.browser("/tab/reply", key, {"id": "wrong"})[0], 409)
            reply = {"id": job["id"], "answer": "ok"}
            self.assertEqual(self.s.browser("/tab/reply", key, reply)[0], 200)
            self.assertEqual(
                result.result(timeout=3)[1]["choices"][0]["message"]["content"], "ok"
            )
            self.assertEqual(self.s.browser("/tab/reply", key, reply)[0], 409)

    def test_revocation_cancels_pending(self):
        key = self.pair()
        with ThreadPoolExecutor(1) as pool:
            result = pool.submit(self.s.chat, self.body)
            self.s.browser("/tab/next", key, {})
            self.s.browser("/tab/stop", key, {})
            self.assertEqual(result.result(timeout=3)[0], 410)
            self.assertFalse(self.s.ready())

    def test_no_overwrite(self):
        with (
            patch.object(bridge, "local"),
            patch.object(
                bridge,
                "ollama",
                return_value={"models": [{"name": "onitok-test:latest"}]},
            ) as backend,
        ):
            with self.assertRaises(ValueError):
                bridge.create("base", "onitok-test", "instruction", 0)
            backend.assert_called_once_with("tags")

    def test_ollama_adapter(self):
        s = bridge.Session(self.s.alias, self.key, "local:latest")
        with (
            patch.object(bridge, "generate", return_value="answer") as generate,
            patch.object(
                bridge,
                "ollama",
                return_value={"models": [{"name": "local:latest", "digest": "b" * 64}]},
            ),
        ):
            self.assertEqual(s.chat(self.body | {"max_tokens": 1000})[0], 200)
            generate.assert_called_once_with("local:latest", "input", 512)
        s.close()
        self.assertEqual(s.chat(self.body)[0], 503)

    def test_http_admission(self):
        server = bridge.serve(self.s, 0)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)

        def request(path, headers, body=None):
            client = http.client.HTTPConnection(*server.server_address, timeout=5)
            try:
                client.request(
                    "GET" if body is None else "POST",
                    path,
                    headers=headers,
                    body=json.dumps(body) if body else None,
                )
                response = client.getresponse()
                return response.status, json.loads(response.read())
            finally:
                client.close()

        agent = {"Authorization": "Bearer " + self.key}
        path = "/v1/models"
        self.assertEqual(request(path, {})[0], 401)
        self.assertEqual(request(path, agent)[0], 503)
        self.assertEqual(request(path, agent | {"Host": "invalid.example"})[0], 403)
        self.assertEqual(request(path, agent | {"Origin": bridge.ORIGIN})[0], 403)
        pair = {
            "Authorization": "Bearer " + self.s.code,
            "Content-Type": "application/json",
        }
        self.assertEqual(
            request(
                "/tab/pair",
                pair | {"Origin": "https://other.invalid"},
                {
                    **self.s.binding,
                    "model": self.s.alias,
                    "sha256": self.s.authority.digest,
                },
            )[0],
            403,
        )
        self.assertEqual(
            request(
                "/tab/pair",
                pair | {"Origin": bridge.ORIGIN},
                {
                    **self.s.binding,
                    "model": self.s.alias,
                    "sha256": self.s.authority.digest,
                },
            )[0],
            200,
        )
        self.assertEqual(request(path, agent)[1]["data"][0]["id"], "onitok-test:latest")
