"""Generate the standalone PageVM blog using only the Python standard library.

Static Polish tutorials for [blog.pagevm.com](https://blog.pagevm.com/). The separate Studio packager has its own allowlist. The blog uses the shared PageVM icon and no JavaScript, analytics, credentials or model files.

## Publish an article

1. Write a trusted UTF-8 HTML fragment in `posts/<key>.html` with headings starting at h2. Use short paragraphs, list the model and settings for experiments and distinguish observed results from expectations.
2. Place an SVG cover named `<key>.svg` and an approved PNG screenshot under `images/`. Inspect the screenshot for personal data and pairing codes. Add descriptive Polish alt text and a caption. Link the image to its full-size copy.
3. Insert the article in the ordered `POSTS` list in `build.py`. Preserve existing URL slugs. The first entry is featured. The feed, navigation and sitemap follow the same list.
4. Build into a fresh directory, test, then publish only its contents. Keep the prior document root until the public hashes and links have been verified.

From the repository root with Python 3.10+, Chrome and Playwright installed from the existing test requirements, set OUT to a new directory in the primary repository's ignored recovery area.

```sh
python3 app/blog/build.py "$OUT"
python3 tests/blog_browser.py "$OUT"
python3 tests/blog_browser.py "$OUT" --public
```

The public test follows deployment. For local checks the browser maps only the blog origin to the new build.
"""

import argparse
import re
from dataclasses import dataclass
from datetime import date, datetime
from email.utils import format_datetime
from html import escape
from pathlib import Path
from shutil import copyfile
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent
SITE = "https://blog.pagevm.com/"
DESCRIPTION = "Polskie poradniki i eksperymenty z lokalnymi modelami językowymi. Od pierwszego GGUF po RAG i udostępnianie przez TellMesh."


@dataclass(frozen=True)
class Post:
    slug: str
    cover: str
    topic: str
    title: str
    summary: str
    screenshot: str
    published: str
    action: str
    url: str

    @property
    def path(self):
        return self.slug + ".html"

    @property
    def body(self):
        return (ROOT / "posts" / (self.cover + ".html")).read_text(encoding="utf-8")

    @property
    def meta(self):
        stamp = date.fromisoformat(self.published).strftime("%d.%m.%Y")
        words = len(re.sub("<[^>]+>", "", self.body).split())
        return f'<div class="meta"><span>{escape(self.topic)}</span><time datetime="{self.published}">{stamp}</time> · {1 + words // 180} min czytania</div>'


POSTS = [
    Post(
        "modele-decyzyjne-w-przegladarce",
        "decyzje",
        "Modele decyzyjne",
        "Modele decyzyjne poniżej 500 MB w przeglądarce",
        "Jak uruchomić LiquidAI d1-omni 600M (System One), FunctionGemma i Qwen3 w PageVM Lab oraz Studio bez wysyłania danych na serwer.",
        "decyzje.png",
        "2026-12-21",
        "Otwórz d1-omni w Lab",
        "https://lab.pagevm.com/#model=d1-omni-600m",
    ),
    Post(
        "rag-fioletowy-rower",
        "rower",
        "Eksperyment",
        "Skąd model zna kod fioletowego roweru?",
        "Dwie próby, ten sam model i jedno zdanie z notatki. Sprawdź w PageVM Lab, jak RAG zmienia odpowiedź małego modelu.",
        "rag.png",
        "2026-12-16",
        "Powtórz próbę w Lab",
        "https://lab.pagevm.com/",
    ),
    Post(
        "pierwszy-gguf",
        "plik",
        "Pierwsze kroki",
        "Pierwszy model GGUF w przeglądarce",
        "Wybierz plik, sprawdź jego pochodzenie i uruchom SmolLM2 na CPU.",
        "katalog.png",
        "2026-12-16",
        "Wybierz model",
        "https://download.pagevm.com/",
    ),
    Post(
        "profil-w-studio",
        "profil",
        "Studio",
        "Jak zapisać własny wariant modelu?",
        "Zmień instrukcję, porównaj odpowiedzi i zachowaj ustawienia w pliku JSON.",
        "studio.png",
        "2026-12-16",
        "Utwórz profil",
        "https://app.pagevm.com/",
    ),
    Post(
        "model-przez-tellmesh",
        "most",
        "Integracje",
        "Z komputera do API przez TellMesh",
        "Prześledź drogę żądania z OQLLM do modelu w Ollama lub otwartej karcie.",
        "desktop.png",
        "2026-12-16",
        "Sprawdź konfigurację",
        "https://app.pagevm.com/guide.html#sharing",
    ),
]

LOGO = '<a class="brand" href="./" aria-label="PageVM Blog"><img src="icon.svg" width="36" height="36" alt="">pagevm <span>blog</span></a>'
RSS = '<a class="rss" href="rss.xml"><svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><circle cx="3" cy="13" r="2"/><path d="M1 7a8 8 0 0 1 8 8M1 2a13 13 0 0 1 13 13" fill="none" stroke="currentColor" stroke-width="2"/></svg>RSS</a>'


def page(body, post=None):
    title = escape(
        post.title + " · PageVM Blog"
        if post
        else "PageVM Blog · Lokalne modele językowe w praktyce"
    )
    desc = escape(post.summary if post else DESCRIPTION)
    url = SITE + (post.path if post else "")
    return f"""<!doctype html>
<html lang="pl"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self'; style-src 'self'; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title><meta name="description" content="{desc}"><meta name="referrer" content="no-referrer">
<link rel="canonical" href="{url}"><link rel="alternate" type="application/rss+xml" title="PageVM Blog" href="{SITE}rss.xml">
<meta property="og:url" content="{url}"><meta property="og:locale" content="pl_PL"><meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}"><meta property="og:type" content="{"article" if post else "website"}">
<meta property="og:image" content="{SITE}{post.screenshot if post else POSTS[0].screenshot}">
<link rel="stylesheet" href="blog.css"><link rel="icon" href="icon.svg"></head>
<body><a class="skip" href="#tresc">Przejdź do treści</a>
<header><div class="wrap bar">{LOGO}<nav aria-label="Główna">
<a href="./#wpisy">Artykuły</a><a href="https://pagevm.com/">PageVM ↗</a><a href="https://lab.pagevm.com/">Lab ↗</a>
<a href="https://download.pagevm.com/">Katalog ↗</a>{RSS}</nav>
<a class="button" href="https://app.pagevm.com/">Otwórz Studio ↗</a></div></header>
<main id="tresc" class="wrap">{body}</main>
<footer><div class="wrap bar">{LOGO}<a href="https://pagevm.com/">PageVM ↗</a><a href="https://app.pagevm.com/guide.html">Instrukcja Studio ↗</a>
<a href="https://lab.pagevm.com/">PageVM Lab ↗</a>{RSS}</div></footer></body></html>"""


def cover(post):
    return f'<img class="cover" src="{post.cover}.svg" alt="">'


def home():
    first = POSTS[0]
    cards = "".join(
        f"""<a class="card" href="{p.path}">{cover(p)}{p.meta}
    <h3>{escape(p.title)} <span aria-hidden="true">↗</span></h3><p>{escape(p.summary)}</p></a>"""
        for p in POSTS[1:]
    )
    return page(f"""<a class="lead" href="{first.path}"><div>{first.meta}
    <h1>{escape(first.title)}</h1><p>{escape(first.summary)}</p>
    <strong class="read">Czytaj artykuł <span aria-hidden="true">→</span></strong></div>{cover(first)}</a>
    <section id="wpisy"><h2>Więcej artykułów</h2><div class="grid">{cards}</div></section>""")


def article(post, following):
    return page(
        f"""<article><a class="back" href="./">← Wszystkie wpisy</a>
    {post.meta}<h1>{escape(post.title)}</h1>
    <div class="text">{post.body}</div><a class="button" href="{post.url}">{escape(post.action)} ↗</a>
    <aside><div>Następny artykuł</div><a href="{following.path}">{escape(following.title)} →</a></aside></article>""",
        post,
    )


def build(dest):
    dest.mkdir(parents=True, exist_ok=False)

    def put(filename, text):
        (dest / filename).write_text(text, encoding="utf-8")

    copyfile(ROOT.parent / "web/icon.svg", dest / "icon.svg")
    copyfile(ROOT / "blog.css", dest / "blog.css")
    put("index.html", home())
    put("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {SITE}sitemap.xml\n")
    sitemap = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    ET.SubElement(ET.SubElement(sitemap, "url"), "loc").text = SITE
    rss = ET.Element("rss", version="2.0")
    channel = ET.SubElement(rss, "channel")
    for field, text in [
        ("title", "PageVM Blog"),
        ("link", SITE),
        ("description", DESCRIPTION),
        ("language", "pl"),
    ]:
        ET.SubElement(channel, field).text = text
    for i, post in enumerate(POSTS):
        for name in (post.cover + ".svg", post.screenshot):
            copyfile(ROOT / "images" / name, dest / name)
        put(post.path, article(post, POSTS[(i + 1) % len(POSTS)]))
        url = SITE + post.path
        ET.SubElement(ET.SubElement(sitemap, "url"), "loc").text = url
        item = ET.SubElement(channel, "item")
        day = datetime.fromisoformat(post.published + "T00:00:00+00:00")
        for key, value in [
            ("title", post.title),
            ("link", url),
            ("guid", url),
            ("category", post.topic),
            ("description", post.summary),
            ("pubDate", format_datetime(day)),
        ]:
            ET.SubElement(item, key).text = value
    for name, root in (("rss.xml", rss), ("sitemap.xml", sitemap)):
        ET.ElementTree(root).write(dest / name, encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("destination", type=Path)
    build(cli.parse_args().destination)
