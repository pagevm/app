"""Exercise the packaged browser client in a disposable Chrome context."""

import argparse
import json
import secrets
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app" / "desktop"))
import bridge
from test_scope import SCOPE, providers


def run(site, model):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page()
        page.set_default_timeout(90000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("dialog", lambda d: d.accept())
        cdp = page.context.new_cdp_session(page)
        context_id = cdp.send("Target.getTargetInfo")["targetInfo"]["browserContextId"]
        cdp.send(
            "Browser.setPermission",
            {
                "permission": {"name": "loopback-network"},
                "setting": "granted",
                "origin": bridge.ORIGIN,
                "browserContextId": context_id,
            },
        )
        if site != "public":

            def assets(route):
                name = urlparse(route.request.url).path[1:] or "index.html"
                if Path(name).name != name:
                    return route.abort()
                route.fulfill(path=Path(site) / name)

            page.route(bridge.ORIGIN + "/**", assets)
        page.goto(bridge.ORIGIN + "/", wait_until="networkidle")
        for width in [320, 390, 1360]:
            page.set_viewport_size({"width": width, "height": 920})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.context.set_offline(True)
        page.fill("#scope", "scope://d/o/p/../u")
        page.click("#apply")
        expect(page.locator("#error")).to_contain_text("Użyj scope")
        page.fill("#scope", SCOPE)
        page.click("#apply")
        expect(page.locator("#activeScope")).to_have_text(SCOPE)
        page.set_input_files("#file", model)
        page.locator("#run:enabled").wait_for()
        page.fill("#system", "")
        page.fill("#prompt", "The capital of France is")
        page.locator("#temp").press("Home")
        with page.expect_download() as save:
            page.click("#save")
        saved = Path(save.value.path())
        profile = json.loads(saved.read_text())
        assert profile["scope"] == SCOPE and profile["service_ref"].endswith(
            "/ola/pagevm-asystent"
        )
        page.set_input_files(
            "#profile",
            {
                "name": "sibling.json",
                "mimeType": "application/json",
                "buffer": json.dumps(profile | {"scope": SCOPE + "x"}).encode(),
            },
        )
        expect(page.locator("#error")).to_contain_text("Niezgodny zakres")
        page.fill("#alias", "pagevm-other")
        page.set_input_files(
            "#profile",
            {
                "name": "wrong.json",
                "mimeType": "application/json",
                "buffer": json.dumps(profile | {"sha256": "0" * 64}).encode(),
            },
        )
        expect(page.locator("#error")).to_contain_text("SHA-256")
        page.set_input_files("#profile", saved)
        expect(page.locator("#alias")).to_have_value(profile["model"])
        page.click("#run")
        page.locator("#run:enabled").wait_for()
        assert page.inner_text("#result").strip() and page.is_hidden("#error")
        page.context.set_offline(False)
        key = secrets.token_urlsafe(32)
        with providers(key, profile["model"], profile["sha256"]):
            relay(page, errors, browser, profile, key)


def relay(page, errors, browser, profile, key):
    s = bridge.Session(profile["model"], key)
    server = bridge.serve(s)
    try:
        page.fill("#code", s.code)
        page.click("#pair")
        expect(page.locator("#mode")).to_have_text("Karta aktywna")
        with ThreadPoolExecutor(1) as pool:
            reply = pool.submit(
                s.chat,
                {
                    "model": s.model_id,
                    "messages": [
                        {"role": "user", "content": "The capital of France is"}
                    ],
                    "max_tokens": 16,
                },
            )
            while not reply.done():
                page.wait_for_timeout(100)
            assert reply.result()[0] == 200
        page.click("#pair")
        deadline = time.monotonic() + 3
        while s.active and time.monotonic() < deadline:
            page.wait_for_timeout(80)
        assert not s.active
    finally:
        s.close()
        server.shutdown()
        server.server_close()
        browser.close()
    assert not errors, errors
    print(
        "Studio OK: 3 widths, offline inference, profile integrity, browser relay, stop"
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("site")
    cli.add_argument("model", type=Path)
    args = cli.parse_args()
    run(args.site, args.model)
