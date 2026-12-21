"""Check the local static build or the standalone public blog with Chrome."""

import argparse
from pathlib import Path
from urllib.parse import urlparse
from xml.etree import ElementTree as ET

from playwright.sync_api import sync_playwright

SITE = "https://blog.pagevm.com/"


def verify(directory):
    feed = ET.parse(directory / "rss.xml")
    links = [node.text for node in feed.findall("./channel/item/link")]
    assert len(links) >= 4 and len(set(links)) == len(links)
    urls = [n.text for n in ET.parse(directory / "sitemap.xml").findall(".//{*}loc")]
    assert urls == [SITE, *links]
    for svg in directory.glob("*.svg"):
        ET.parse(svg)
    assert (directory / "robots.txt").read_text().endswith(SITE + "sitemap.xml\n")
    print("XML OK", len(links), "articles")
    return links


def run(directory, public):
    links = verify(directory)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)
        page.on("requestfailed", lambda req: errors.append(req.url))
        if not public:

            def local(route):
                name = urlparse(route.request.url).path[1:] or "index.html"
                path = directory / name
                if path.parent != directory or not path.is_file():
                    return route.abort()
                route.fulfill(path=path)

            page.route(SITE + "**", local)
        page.goto(SITE)
        assert page.locator("main a").evaluate_all("as=>as.map(a=>a.href)") == links
        page.locator(".lead").click()
        for i, url in enumerate(links):
            assert page.url == url
            assert page.locator("figure img").get_attribute("alt")
            assert page.locator("figure a").get_attribute("href") == page.locator(
                "figure img"
            ).get_attribute("src")
            page.locator("aside a").click()
        page.locator(".back").click()
        assert page.url == SITE
        for url in [SITE, *links]:
            page.goto(url)
            assert page.locator("h1").count() == 1
            assert page.locator("link[rel=canonical]").get_attribute("href") == url
            assert (
                page.locator("link[rel=alternate]").get_attribute("href")
                == SITE + "rss.xml"
            )
            assert page.evaluate(
                "Array.from(document.images).every(i=>i.naturalWidth>0)"
            )
            assert page.evaluate(
                "getComputedStyle(document.querySelector('header .bar')).display==='flex'"
            )
            for href in page.locator("a").evaluate_all("as=>as.map(a=>a.href)"):
                dest = urlparse(href)
                assert dest.scheme == "https"
                if dest.netloc == "blog.pagevm.com":
                    assert (directory / (dest.path[1:] or "index.html")).is_file()
                else:
                    assert dest.netloc in (
                        "app.pagevm.com",
                        "download.pagevm.com",
                        "lab.pagevm.com",
                        "pagevm.com",
                    )
            for width in [320, 390, 768, 1024, 1440]:
                page.set_viewport_size({"width": width, "height": 850})
                assert page.evaluate(
                    "document.documentElement.scrollWidth <= innerWidth"
                ), (url, width)
        assert not errors, errors
        print(
            "Chrome OK",
            "public" if public else "local",
            len(links) + 1,
            "pages, 5 widths, all images, links, navigation",
        )
        browser.close()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("--public", action="store_true")
    args = cli.parse_args()
    run(args.directory, args.public)
