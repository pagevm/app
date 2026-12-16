# Onitok Blog

Static Polish tutorials for [blog.onitok.com](https://blog.onitok.com/). The separate Studio packager has its own allowlist. The blog uses the shared Onitok icon and no JavaScript, analytics, credentials or model files.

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
