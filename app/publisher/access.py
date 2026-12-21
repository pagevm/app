"""Local publisher checklist. Only allowlisted links and categorical results leave the CLI."""

import argparse
import json
import os
import subprocess
import tempfile
from collections import Counter
from datetime import UTC, datetime
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
PORTALS = json.loads((HERE / "portals.json").read_text(encoding="utf-8"))
SCOPE = "scope://pagevm.com/pagevm/marketplaces"
SSO = {
    "openai": ("https://auth.openai.com",),
    "zapier": ("https://zapier.com",),
    "vscode": ("https://login.live.com", "https://login.microsoftonline.com"),
    "jetbrains": ("https://account.jetbrains.com",),
}
VAULT = "https://lockerless.com/?tab=add"
SET = "https://set.personauth.com/"
MAIL = "https://webmail.oqllm.com/"
LABEL = {
    "missing": "Sprawdź konto lub SSO",
    "login": "Wpis logowania",
    "sso": "Wpis u dostawcy logowania",
    "api": "Tylko klucz API",
    "review": "Sprawdź wpis w skarbcu",
    "choice": "Wybierz konto w skarbcu",
    "namespace": "Potwierdź własność nazwy",
}


def origin(url):
    parts = urlsplit(url)
    if parts.scheme != "https" or not parts.hostname or parts.netloc != parts.hostname:
        raise ValueError("Invalid portal")
    return "https://" + parts.hostname


def usable(row):
    health = row.get("health") or {}
    if (
        row.get("expired") is not False
        or row.get("scope") not in (None, "", SCOPE)
        or not isinstance(health, dict)
        or health.get("status") not in (None, "unknown", "working")
    ):
        return False
    if row.get("expires_at") is not None:
        try:
            return datetime.fromisoformat(row["expires_at"]) > datetime.now(UTC)
        except (AttributeError, TypeError, ValueError):
            return False
    return True


def classify(key, rows):
    if key == "mcp":
        return "namespace"
    host = origin(PORTALS[key][2])
    flags = Counter()
    for row in rows:
        hosts = row.get("origins")
        if not isinstance(hosts, list) or not any(
            h in hosts for h in (host, *SSO.get(key, ()))
        ):
            continue
        fields = row.get("fields")
        if not isinstance(fields, list) or not all(isinstance(f, str) for f in fields):
            flags["review"] += 1
            continue
        if set(fields) <= {"url", "host", "port"}:
            continue
        if len(hosts) != 1 or not usable(row):
            flags["review"] += 1
        elif row.get("credential_type") == "login_password" and {
            "username",
            "password",
        } <= set(fields):
            flags["login" if host in hosts else "sso"] += 1
        elif (
            row.get("credential_type") == "api_token"
            and "api_key" in fields
            and host in hosts
        ):
            flags["api"] += 1
        else:
            flags["review"] += 1
    if flags["login"] + flags["sso"] > 1:
        return "choice"
    return next((k for k in ("login", "sso", "api", "review") if flags[k]), "missing")


def audit():
    raw = subprocess.run(
        ["lockerless", "list"],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        check=True,
        timeout=20,
    )
    data = json.loads(raw.stdout)
    if not isinstance(data, dict) or data.get("ok") is not True:
        raise ValueError("Unavailable")
    rows = data.get("secrets")
    if not isinstance(rows, list) or not all(
        isinstance(r, dict)
        and isinstance(r.get("origins"), list)
        and all(isinstance(h, str) for h in r["origins"])
        for r in rows
    ):
        raise ValueError("Invalid inventory")
    return {key: classify(key, rows) for key in PORTALS}


def link(url, label):
    origin(url)
    return f'<a href="{escape(url)}" target="_blank" rel="noopener noreferrer">{escape(label)} ↗</a>'


def report(status):
    parts = [
        """<!doctype html><html lang="pl"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Dostępy wydawcy • PageVM</title>
<style>
*{box-sizing:border-box}body{max-width:1080px;padding:4vw;margin:auto;background:#f5f6f9;color:#14203c;font:16px/1.5 system-ui}
small{font-weight:700;letter-spacing:.1em;color:#534697}h1{font-size:clamp(2rem,4vw,3rem);margin:.3em 0;line-height:1.15}
section,article{background:white;border:1px solid #d6dbe6;border-radius:16px;padding:20px;margin-top:12px}
section{border-left:5px solid #574fbd}article{display:grid;grid-template-columns:1fr 1.4fr;gap:12px}
a{color:#3340a5;text-underline-offset:4px;font-weight:600}p{margin:.5em 0}code{overflow-wrap:anywhere}
span{display:inline-block;background:#eeedff;color:#343277;border-radius:6px;padding:4px 9px;font-size:.88rem}
@media(max-width:680px){article{grid-template-columns:1fr}}
</style><main><small>PAGEVM / OQLLM &nbsp; • &nbsp; RAPORT LOKALNY</small>
<h1>Dostępy wydawcy</h1>
<p>Stan metadanych Lockerless z """
        + datetime.now().astimezone().strftime("%d.%m.%Y %H:%M %Z")
        + """.
Każdą rolę wydawcy potwierdź w panelu. Brak wpisu może oznaczać logowanie przez SSO.</p>
<section><strong>Jak uzupełnić pojedynczy dostęp</strong>
<ol><li>Otwórz panel. Użyj aktywnej sesji lub autouzupełniania Firefoksa. Kod wpisz wyłącznie w formularzu dostawcy.</li>
<li>W menu Firefoksa wybierz Hasła. Sprawdź dokładny adres logowania. Przy SSO zostaw dane u dostawcy tożsamości.</li>
<li>Jeśli brakuje własnego wpisu, w Lockerless wybierz Nowy sekret → Login + Hasło.
Zapisz wyłącznie wybrane konto na faktycznej domenie logowania. Zachowaj istniejące wpisy.
Pomiń eksport całego profilu. Po zapisaniu odśwież raport poleceniem z dołu strony.</li></ol>""",
        " &nbsp; ".join(
            [
                link(VAULT, "Nowy sekret"),
                link(MAIL, "Webmail OQLLM"),
                link(SET, "Zgłoszenie PersonAuth"),
            ]
        ),
        """<details><summary>PageVM w PersonAuth</summary>Sprawdź istniejące zgłoszenia. Dla nowego portalu użyj publicznego klienta
<code>pagevm-app</code>, PKCE S256, zgody użytkownika, zakresu <code>openid</code> i docelowego adresu callback portalu PageVM
(np. <code>https://app.pagevm.com/callback.php</code> po uruchomieniu hosta). Właściciel zatwierdza w panelu administratora.</details></section>""",
    ]
    group = None
    for key, (priority, name, url, need) in PORTALS.items():
        if priority != group:
            title = {
                "P0": "MCP i aplikacje AI",
                "P1": "Edytory i IDE",
                "P2": "Automatyzacje i pakiety",
            }[priority]
            parts.append(f"<h2>{priority} · {title}</h2>")
            group = priority
        state = status[key]
        hint = ""
        if state == "missing":
            hint = f"<p>W Firefoksie sprawdź <code>{escape(urlsplit(url).hostname)}</code>. Przy osobnym koncie dodaj tylko ten wpis po sprawdzeniu adresu.</p>"
        elif state in ("sso", "choice") and key in SSO:
            hint = f"<p>Sprawdź logowanie przez <code>{escape(' lub '.join(SSO[key]))}</code>.</p>"
        parts.append(
            f"<article><div>{link(url, name)}<p><span>{LABEL[state]}</span></p></div><div>{escape(need)}{hint}</div></article>"
        )
    parts.append(
        "<p>Odśwież w katalogu repozytorium poleceniem <code>python3 app/publisher/access.py report</code> i przeładuj stronę.</p></main></html>"
    )
    return "\n".join(parts)


def storage():
    common = subprocess.check_output(
        ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
        cwd=HERE,
        text=True,
        stderr=subprocess.DEVNULL,
    ).strip()
    folder = Path(common).parent / ".subactor/recovery/publisher"
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    return folder


def write_report(folder, html):
    path = folder / "access.html"
    with tempfile.NamedTemporaryFile(
        mode="w", dir=folder, encoding="utf-8", delete=False
    ) as handle:
        handle.write(html)
    os.replace(handle.name, path)
    return path


def handoff(path, mail=False):
    tabs = ([MAIL] if mail else []) + [VAULT, SET, path.as_uri()]
    subprocess.run(
        ["firefox", *[arg for url in tabs for arg in ("--new-tab", url)]],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=15,
        check=True,
    )


def guide(folder, mail):
    cmd = "python3 app/publisher/access.py open" + (" --mail" if mail else "")
    return subprocess.run(
        [
            "cotutorial",
            "run",
            str(HERE / "publisher.cotutorial.json"),
            "--env",
            "local",
            "--executor",
            "shell",
            "--browser",
            "firefox",
            "--no-transfer-session",
            "--yes",
            "--cmd",
            "check=" + cmd,
            "--receipt-out",
            str(folder / "receipt.json"),
            "--uribus-log",
            str(folder / "events.jsonl"),
            "--urtlog-state",
            str(folder / "urtlog"),
        ],
        check=False,
        cwd=HERE.parents[1],
        env={**os.environ, "COTUTORIAL_RUNS_DIR": str(folder / "runs")},
    ).returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["report", "open", "guide"])
    parser.add_argument(
        "--mail", action="store_true", help="Open the OQLLM webmail landing page"
    )
    args = parser.parse_args()
    os.umask(0o077)
    try:
        folder = storage()
        if args.action == "guide":
            return guide(folder, args.mail)
        status = audit()
        path = write_report(folder, report(status))
        print(json.dumps(status, sort_keys=True))
        if args.action == "open":
            handoff(path, args.mail)
        else:
            print(path)
        return 0
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print("Publisher check incomplete.", type(error).__name__)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
