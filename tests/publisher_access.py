import csv
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.publisher import access as a


def account(origin="https://claude.ai", **kw):
    return dict(
        {
            "origins": [origin],
            "credential_type": "login_password",
            "fields": ["username", "password"],
            "expired": False,
            "name": "CONFIDENTIAL",
            "note": "https://untrusted.invalid/",
        },
        **kw,
    )


class Publisher(unittest.TestCase):
    def test_exact_origin(self):
        for suffix in [".evil.invalid", "/login", ":8443", "@attacker.invalid"]:
            self.assertEqual(
                a.classify("claude", [account("https://claude.ai" + suffix)]), "missing"
            )
        self.assertEqual(a.classify("claude", [account()]), "login")

    def test_bookmark_never_counts(self):
        self.assertEqual(a.classify("claude", [account(fields=["url"])]), "missing")
        self.assertEqual(a.classify("mcp", []), "namespace")

    def test_verify_expiration_health_and_scope(self):
        for kw in [
            {"expired": True},
            {"expires_at": "2000-01-01T10:00:00Z"},
            {"expires_at": "invalid"},
            {"scope": "scope://another.org"},
            {"health": {"status": "failed"}},
            {"fields": None},
            {"origins": ["https://claude.ai", "https://elsewhere.invalid"]},
        ]:
            self.assertEqual(a.classify("claude", [account(**kw)]), "review")
        self.assertEqual(a.classify("claude", [account(scope=a.SCOPE)]), "login")
        self.assertEqual(
            a.classify(
                "claude",
                [account(scope="scope://onitok.com/onitok-com/marketplaces")],
            ),
            "review",
        )

    def test_multiple_candidates(self):
        self.assertEqual(a.classify("claude", [account(), account()]), "choice")
        self.assertEqual(
            a.classify("vscode", [account(url) for url in a.SSO["vscode"]]), "choice"
        )

    def test_api_does_not_confirm_login(self):
        self.assertEqual(
            a.classify(
                "claude", [account(credential_type="api_token", fields=["api_key"])]
            ),
            "api",
        )
        self.assertEqual(
            a.classify(
                "openai",
                [
                    account(
                        "https://api.openai.com",
                        credential_type="api_token",
                        fields=["api_key"],
                    )
                ],
            ),
            "missing",
        )
        self.assertEqual(
            a.classify("openai", [account("https://auth.openai.com")]), "sso"
        )

    @patch.object(subprocess, "run")
    def test_inventory_and_redaction(self, run):
        run.return_value.stdout = json.dumps({"ok": True, "secrets": [account()]})
        summary = a.audit()
        page = a.report(summary)
        self.assertEqual(run.call_args.args[0], ["lockerless", "list"])
        self.assertEqual(len(summary), 15)
        self.assertEqual(page.count("<article>"), 15)
        for marker in ["CONFIDENTIAL", "untrusted.invalid", "<form", "<script"]:
            self.assertNotIn(marker, page + json.dumps(summary))

    @patch.object(subprocess, "run")
    def test_error_stops_before_browser(self, run):
        for data in [
            b"{}",
            b"not-json",
            b'{"ok":false,"secrets":[]}',
            b'{"ok":true,"secrets":[{}]}',
        ]:
            run.return_value.stdout = data
            with self.assertRaises(ValueError):
                a.audit()
        run.side_effect = subprocess.TimeoutExpired("lockerless", timeout=1)
        with self.assertRaises(subprocess.TimeoutExpired):
            a.audit()

    def test_invalid_links(self):
        for addr in [
            "javascript:alert(1)",
            "https://user@evil.invalid",
            "http://claude.ai",
            "file:///etc/hosts",
            "https://example.com:8443",
        ]:
            with self.assertRaises(ValueError):
                a.link(addr, "test")

    def test_local_file(self):
        with tempfile.TemporaryDirectory(dir=a.storage()) as folder:
            target = a.write_report(Path(folder), "safe")
            self.assertEqual(target.stat().st_mode & 0o777, 0o600)
            self.assertEqual(target.read_text(), "safe")

    @patch.object(subprocess, "run")
    def test_browser_handoff(self, run):
        path = Path("/example/path with spaces/report.html")
        a.handoff(path, True)
        self.assertEqual(
            run.call_args.args[0],
            [
                "firefox",
                "--new-tab",
                a.MAIL,
                "--new-tab",
                a.VAULT,
                "--new-tab",
                a.SET,
                "--new-tab",
                path.as_uri(),
            ],
        )
        a.handoff(path)
        self.assertNotIn(a.MAIL, run.call_args.args[0])

    @patch.object(subprocess, "run")
    def test_guide_stops_at_boundary(self, run):
        run.return_value.returncode = 2
        self.assertEqual(a.guide(a.storage(), True), 2)
        argv = run.call_args.args[0]
        self.assertIn("--no-transfer-session", argv)
        self.assertIn("check=python3 app/publisher/access.py open --mail", argv)
        self.assertNotIn("--human-done", argv)
        self.assertNotIn("--allow-shell-probes", argv)

    def test_cli_rejects_external_targets(self):
        cmd = [
            "python3",
            str(a.HERE / "access.py"),
            "open",
            "--mail",
            "https://evil.invalid",
        ]
        result = subprocess.run(cmd, check=False, capture_output=True)
        self.assertEqual(result.returncode, 2)

    def test_catalog_parity_when_docs_present(self):
        path = a.HERE.parents[1] / "docs/SERVICE/marketplaces.csv"
        if path.exists():
            with path.open(encoding="utf-8") as file:
                raw_rows = list(csv.DictReader(file))
            if raw_rows and all(
                r["Wpis Lockerless"].startswith("portal-pagevm-") for r in raw_rows
            ):
                rows = {
                    r["Wpis Lockerless"].removeprefix("portal-pagevm-"): [
                        r[k]
                        for k in ("Priorytet", "Portal", "Panel", "Wymagany dostęp")
                    ]
                    for r in raw_rows
                }
                self.assertEqual(rows, a.PORTALS)
        self.assertEqual(len({a.origin(p[2]) for p in a.PORTALS.values()}), 15)
