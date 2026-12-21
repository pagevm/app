"""Simulate identity and permission providers only. Exercise the real decision path."""

import hashlib
import json
import os
import secrets
import sys
import tempfile
import time
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

if __name__ == "test_scope" and "bridge" in sys.modules:
    import bridge
else:
    from app.desktop import bridge

authority = sys.modules[bridge.Authority.__module__]
SCOPE = "scope://pagevm.com/team/demo/desk/ola"
SUB = "pa_" + "a" * 24
DEVICE = "laptop-01"
GRANT = "pre_0123456789abcdef"


def example(key, alias, digest, source="wasm"):
    return {
        "actions": ["models", "chat", "publish", "pair"],
        "source": source,
        "model_sha256": digest,
        "agent_key_sha256": hashlib.sha256(key.encode()).hexdigest(),
        "derived_credential_ref": {
            "entry": "studio-agent",
            "field": "api_key",
            "origin": "https://tellmesh.com",
        },
        "binding": {
            "schema": "wellmanifest.scope/binding/v1",
            "scope": SCOPE,
            "identity": {"issuer": "https://personauth.com", "sub": SUB},
            "custody": {
                "scope": SCOPE,
                "entry": "source",
                "field": "api_key",
                "origin": "https://tellmesh.com",
            },
            "runtime": {
                "scope": SCOPE,
                "vm_id": DEVICE,
                "session_ref": "session://desktop/experiment-1",
            },
            "delivery": {
                "scope": SCOPE,
                "grant_id": GRANT,
                "service_ref": "service://pagevm.com/team/demo/desk/ola/" + alias,
            },
            "consumer": {
                "scope": SCOPE,
                "operation": "proc://device/laptop-01/llm/chat/v1",
                "model": alias + ":latest",
                "exposure": "tenant-grant",
            },
        },
    }


@contextmanager
def providers(key, alias, digest, model="wasm"):
    policy = example(key, alias, digest, model)
    now = int(time.time())
    user = {
        "iss": "https://personauth.com",
        "client_id": "test-app",
        "aud": "test-app",
        "sub": SUB,
        "scope": "openid",
        "exp": now + 300,
        "tenant": "team",
    }
    grant = {
        "request_id": GRANT,
        "status": "approved",
        "device_id": DEVICE,
        "effect": "read",
        "source": "tellmesh-pregrant",
        "uri": "proc://device/laptop-01/llm/*",
        "tenant": "team",
        "grant_expires_at": now + 140,
        "requested_by": "pa:"
        + hashlib.sha256(("https://personauth.com\0" + SUB).encode()).hexdigest(),
        "decided_by": "owner",
    }

    def fetch(host, path, token):
        if (host, path, token) == (
            "personauth.com",
            "/oauth/userinfo",
            env["PAGEVM_PERSONAUTH_ACCESS_TOKEN"],
        ):
            return user
        if (host, path, token) == (
            "tellmesh.com",
            "/login/permissions-api.php?action=get&id=" + GRANT,
            env["TELLMESH_CLI_TOKEN"],
        ):
            return {"ok": True, "role": "agent_client", "item": grant}
        raise AssertionError("Unexpected identity request")

    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "binding.json"
        path.write_text(json.dumps(policy))
        env = {
            "PAGEVM_POLICY": str(path),
            "PAGEVM_SCOPE": SCOPE,
            "PAGEVM_PERSONAUTH_ACCESS_TOKEN": "pa_at_" + secrets.token_hex(8),
            "PAGEVM_PERSONAUTH_CLIENT_ID": "test-app",
            "TELLMESH_CLI_TOKEN": "hsc_" + secrets.token_hex(8),
        }
        with (
            patch.dict(os.environ, env),
            patch.object(authority, "read_json", side_effect=fetch),
        ):
            yield user, grant, path


class ScopeTests(unittest.TestCase):
    def setUp(self):
        self.key = secrets.token_urlsafe(32)
        self.alias = "pagevm-test"
        self.digest = "a" * 64
        self.policy = example(self.key, self.alias, self.digest)
        self.args = self.alias, None, self.key

    def test_grammar(self):
        for scope in ("scope://d/o/p", "scope://d/o/p/w", SCOPE):
            self.assertEqual(authority.address(scope).uri, scope)
        for scope in (
            "scope://d/o",
            "scope://d/o/p/pa_subject",
            "scope://d/o/p/..",
            "scope://D/o/p",
            "scope://d/o/p ",
            "scope://d/o/p/w/u/a",
            "scope://d/o/p//u",
        ):
            with self.assertRaises(ValueError):
                authority.address(scope)

    def test_binding_fails_closed(self):
        authority.validate(self.policy, *self.args)
        for section, k, v in [
            ("runtime", "scope", SCOPE + "x"),
            ("custody", "scope", SCOPE[:-4]),
            ("consumer", "scope", SCOPE[:-4]),
            ("delivery", "scope", SCOPE + "x"),
            (
                "delivery",
                "service_ref",
                "service://pagevm.com/team/demo/desk/pagevm-test",
            ),
            ("identity", "issuer", "https://other.invalid"),
            ("identity", "sub", "local:test"),
            ("consumer", "exposure", "public-router"),
            ("consumer", "model", "other"),
            ("consumer", "operation", "proc://device/other/llm/chat/v1"),
            ("runtime", "access-token", "forbidden"),
        ]:
            with (
                self.subTest(section=section, key=k),
                patch.dict(self.policy["binding"][section], {k: v}),
                self.assertRaises(ValueError),
            ):
                authority.validate(self.policy, *self.args)
        for k, v in [
            ("actions", ["chat"]),
            ("source", "base"),
            ("agent_key_sha256", "x"),
            ("secret", "no"),
        ]:
            with patch.dict(self.policy, {k: v}), self.assertRaises(ValueError):
                authority.validate(self.policy, *self.args)
        with (
            patch.dict(self.policy["derived_credential_ref"], entry="source"),
            self.assertRaises(ValueError),
        ):
            authority.validate(self.policy, *self.args)

    def test_missing_policy(self):
        with patch.dict(os.environ, {}, clear=True), self.assertRaises(ValueError):
            bridge.Session(*self.args[::2])

    def test_identity_grant_and_revocation(self):
        with providers(self.key, self.alias, self.digest) as (user, grant, path):
            auth = authority.Authority(*self.args)
            for record, changes in [
                (
                    user,
                    {
                        "exp": 0,
                        "aud": "other",
                        "client_id": "other",
                        "iss": "other",
                        "sub": "other",
                        "scope": "profile",
                        "tenant": "other",
                    },
                ),
                (
                    grant,
                    {
                        "device_id": "other",
                        "uri": "proc://device/laptop-01/*",
                        "status": "revoked",
                        "scope_uri": SCOPE + "/else",
                        "tenant": "other",
                        "effect": "write",
                        "requested_by": "other",
                        "grant_expires_at": 0,
                        "request_id": "other",
                        "source": "other",
                    },
                ),
            ]:
                for field, value in changes.items():
                    with self.subTest(field=field), patch.dict(record, {field: value}):
                        self.assertFalse(auth.allow("chat"))
            self.assertFalse(auth.allow("other"))
            self.assertTrue(auth.allow("chat"))
            path.write_text("{}")
            self.assertFalse(auth.allow("chat"))

    def test_pair_requires_exact_address_and_weights(self):
        with providers(self.key, self.alias, self.digest):
            s = bridge.Session(self.alias, self.key)
            self.addCleanup(s.close)
            body = {**s.binding, "model": s.alias, "sha256": self.digest}
            for k in body:
                self.assertEqual(
                    s.browser("/tab/pair", s.code, body | {k: "other"})[0], 403
                )
            self.assertEqual(s.browser("/tab/pair", s.code, body)[0], 200)

    def test_revocation_during_generation(self):
        with providers(self.key, self.alias, self.digest, "base") as (_, grant, _path):
            s = bridge.Session(self.alias, self.key, "base")
            body = {
                "model": s.model_id,
                "messages": [{"role": "user", "content": "test"}],
            }

            def revoke(*args):
                grant["status"] = "revoked"
                return "must not leave the adapter"

            with (
                patch.object(bridge, "generate", side_effect=revoke) as run,
                patch.object(
                    bridge,
                    "ollama",
                    return_value={"models": [{"name": "base", "digest": self.digest}]},
                ),
            ):
                self.assertEqual(s.chat(body | {"scope": SCOPE + "x"})[0], 403)
                run.assert_not_called()
                self.assertEqual(s.chat(body), (403, {}))
                run.assert_called_once()
                self.assertFalse(s.active)
