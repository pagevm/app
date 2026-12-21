"""Run in an isolated recovery directory with the PersonAuth PHP reference."""
import os
import socket
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, os.environ["SCOPE_STANDARD"])
from reference import parse_scope, parse_service_ref


def preview(page, url):
    response = page.goto(url)
    assert response.status == 200 and "no-store" in response.headers["cache-control"]
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
    assert page.get_by_text("Tryb lokalny").is_visible()
    assert not page.locator("form").count()
    for width in (1340, 360):
        page.set_viewport_size({"width": width, "height": 900})
        assert page.evaluate("document.body.scrollWidth <= innerWidth")
        assert page.evaluate("Array.from(document.querySelectorAll('.copy')).every(b => b.offsetHeight < 42)")
        page.screenshot(path=str(out / f"preview-{width}.png"), full_page=True)
    page.fill("#project", "sk-fake")
    assert page.locator("#results").is_hidden()
    page.fill("#project", "moj-projekt")
    rows = page.locator("code").all_text_contents()
    assert rows[0] == "scope://pagevm.com/team/moj-projekt/desk/ola"
    assert parse_service_ref(rows[1]).scope == parse_scope(rows[0])
    assert rows[2:] == ["proc://device/laptop-01/llm/chat/v1", "tellmesh/laptop-01/pagevm-asystent:latest"]
    page.locator(".copy").first.click()
    assert page.evaluate("navigator.clipboard.readText()") == rows[0]
    assert page.request.get(url + "callback.php").status == 403
    assert page.request.post(url, form={"action": "login"}).status == 403
    print("OK preview, official scope parser, clipboard, mobile, guest denial")


def signed_in(page, url):
    (out / "personauth.enabled").touch()
    (out / "deny-once").touch()
    page.goto(url)
    page.get_by_text("Zaloguj przez PersonAuth").click()
    page.get_by_text("Odmówiono zgody", exact=False).wait_for()
    assert page.url == url and not page.get_by_text("Ponów logowanie").count()
    (out / "expire-once").touch()
    page.get_by_text("Zaloguj przez PersonAuth").click()
    page.get_by_text("Minęło 5 minut", exact=False).wait_for()
    assert page.url == url and not page.get_by_text("Wyloguj").count()
    with sqlite3.connect(out / "provider.db") as db:
        assert db.execute("SELECT COUNT(*) FROM access_tokens").fetchone()[0] == 0
    page.get_by_text("Ponów logowanie").click()
    print("OK consent refusal, clean return, expiry without token exchange and explicit retry")
    page.wait_for_selector("input[name=project]")
    assert "pa_at_" not in page.content() and "test@example.invalid" not in page.content()
    page.fill("[name=project]", "demo")
    page.fill("[name=workspace]", "desk")
    page.get_by_text("Utwórz i wybierz").click()
    page.fill("[name=alias]", "pagevm-asystent")
    page.fill("[name=device]", "laptop-01")
    page.get_by_text("Zapisz w katalogu").click()
    page.wait_for_selector(".model")
    assert page.evaluate("document.body.scrollWidth <= innerWidth")
    page.set_viewport_size({"width": 1280, "height": 900})
    page.screenshot(path=str(out / "catalog.png"), full_page=True)
    scope = page.locator("code").first.text_content()
    assert parse_service_ref(page.locator(".model code").first.text_content()).scope == parse_scope(scope)
    csrf = page.locator("[name=csrf]").first.input_value()
    stale = dict(action="remove", scope=scope, csrf=csrf, alias="pagevm-asystent", device="laptop-01")

    def post(data):
        cookie, = page.context.cookies()
        assert cookie["secure"] and cookie["httpOnly"] and cookie["sameSite"] == "Lax"
        headers = {"Cookie": cookie["name"] + "=" + cookie["value"]}
        return page.request.post(url, form=data, headers=headers).status

    assert post({**stale, "csrf": "wrong"}) == 403
    page.get_by_text("Dodaj przestrzeń").click()
    page.fill("[name=project]", "demo")
    page.fill("[name=workspace]", "other")
    page.get_by_text("Utwórz i wybierz").click()
    assert not page.locator(".model").count()
    status = post(stale)
    assert status == 409, status
    page.select_option("[name=target]", scope)
    page.get_by_text("Zastosuj").click()
    page.get_by_text("Usuń wpis", exact=True).click()
    page.get_by_text("Potwierdź usunięcie wpisu").click()
    assert not page.locator(".model").count()
    page.get_by_text("Wyloguj").click()
    page.wait_for_selector("text=Zaloguj przez PersonAuth")
    with sqlite3.connect(out / "provider.db") as db:
        assert db.execute("SELECT revoked FROM access_tokens").fetchall() == [(1,)]
        page.get_by_text("Zaloguj przez PersonAuth").click()
        page.wait_for_selector("input[name=alias]")
        db.execute("UPDATE access_tokens SET revoked=1")
    assert page.goto(url).status == 401
    print("OK PKCE, account, model add/list/remove, CSRF, stale tabs, logout, provider revocation")


def browser(url, local):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page(permissions=["clipboard-read", "clipboard-write"])
        page.set_default_timeout(5000)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("console", lambda msg: errors.append(msg.text) if "pattern attribute" in msg.text.lower() else None)
        preview(page, url)
        if local:
            signed_in(page, url)
        assert not errors, errors
        browser.close()


out = Path(os.environ["PORTAL_FIXTURE"])
if "--live" in sys.argv:
    browser("https://user.pagevm.com/", False)
else:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    addr = f"127.0.0.1:{port}"
    proc = subprocess.Popen(["php", "-S", addr, "-t", sys.argv[1], "tests/portal_router.php"],
                            stderr=subprocess.DEVNULL)
    try:
        time.sleep(0.3)
        assert proc.poll() is None
        browser(f"http://{addr}/", True)
    finally:
        proc.terminate()
        proc.wait()
