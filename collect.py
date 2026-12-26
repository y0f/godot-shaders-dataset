"""Collects the shaders on godotshaders.com into shaders.jsonl. Standard library only.

Pages are kept in raw/, so a second run only fetches new or changed shaders.
"""
import html, json, re, time, urllib.error, urllib.request
from pathlib import Path
from urllib.parse import urljoin

SITE = "https://godotshaders.com"
RAW = Path("raw")
DELAY = 1.0
LICENSES = {"creativecommons.org/publicdomain/zero": "CC0-1.0", "opensource.org": "MIT", "gnu.org": "GPL-3.0",
            "creativecommons.org/licenses/by-nc-sa/3.0": "CC-BY-NC-SA-3.0"}  # the last one is for Shadertoy ports


def get(url):
    for attempt in range(4):
        time.sleep(DELAY * (1 if attempt == 0 else 15 * attempt))
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "godot-shaders-dataset/1.0"})
            return urllib.request.urlopen(request, timeout=30).read().decode("utf-8")
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                return None
            error = e
        except OSError as e:
            error = e
    raise SystemExit(f"{url}: {error}")


def index():
    """Shader URLs with the time each was last changed."""
    pages = {}
    for sitemap in re.findall(r"<loc>\S*?(/shader-sitemap\d*\.xml)</loc>", get(SITE + "/sitemap_index.xml")):
        for slug, changed in re.findall(r"<loc>\S+?/shader/([^/<]+)/</loc>\s*<lastmod>([^<]+)</lastmod>", get(SITE + sitemap)):
            pages[slug] = changed
    return pages


def one(pattern, text):
    m = re.search(pattern, text, re.S)
    return html.unescape(m.group(1)).strip() if m else None


def text(markup):
    """HTML to plain text; links become "text (url)"."""
    def link(m):
        url, label = urljoin(SITE + "/x/", html.unescape(m[1])), re.sub("<[^>]+>", "", m[2]).strip()
        return label if url == html.unescape(label) else f"{label} ({url})" if label else ""

    s = re.sub(r"<(script|style|figure|iframe|ins)\b.*?</\1>", "", markup or "", flags=re.S)
    s = re.sub(r'<a [^>]*?href="([^"]+)"[^>]*>(.*?)</a>', link, s, flags=re.S)
    s = re.sub(r"\s*\n\s*", " ", re.sub(r"<pre.*?</pre>", lambda m: m[0].replace("\n", "\0"), s, flags=re.S)).replace("\0", "\n")
    s = re.sub(r"<li[^>]*>", "\n- ", re.sub(r"<br\s*/?>", "\n", re.sub(r"</(p|h\d|ul|ol|pre|div)>", "\n\n", s)))
    s = html.unescape(re.sub(r"<[^>]+>", "", s)).replace("\xa0", " ")
    return re.sub(r"\n{3,}", "\n\n", re.sub(r"[ \t]*\n[ \t]*", "\n", s)).strip()


def parse(slug, page):
    classes = one(r'<article id="post-\d+" class="([^"]*)"', page) or ""
    link = one(r"<div class='shader_license_block'.*?<a href='([^']+)'", page) or ""
    code = one(r'<h5>Shader code</h5>\s*<pre[^>]*><code[^>]*>(.*?)</code>', page).replace("\r\n", "\n")
    return {
        "id": int(one(r'<article id="post-(\d+)"', page)),
        "title": one(r'<h1 class="entry-title">(.*?)</h1>', page),
        "author": one(r'<a class="url fn n"[^>]*>(.*?)</a>', page),
        "url": f"{SITE}/shader/{slug}/",
        "license": next((v for k, v in LICENSES.items() if k in link), None),
        "description": text(one(r'<div class="entry-content single-content">(.*?)<h5>Shader code</h5>', page)),
        "type": one(r"(?m:^)\s*shader_type\s+(\w+)", code) or one(r"\bshader_type-(\w+)", classes),  # the site has it wrong at times
        "tags": [html.unescape(t) for t in re.findall(r'/shader-tag/[^"]+" style[^>]*>(.*?)</a>', page)],
        "published": one(r'class="entry-date published[^"]*" datetime="([^"]+)"', page)[:10],
        "likes": int(one(r'data-ulike-counter-value="\+?(\d+)', page)),
        "code": code,
    }


def main():
    RAW.mkdir(exist_ok=True)
    pages = index()
    print(len(pages), "shaders on the site", flush=True)
    rows = []
    for n, (slug, changed) in enumerate(sorted(pages.items()), 1):
        file = RAW / (re.sub(r"[^\w.-]", "_", slug) + ".html")
        stamp = f"<!-- {changed} -->\n"
        page = file.read_text("utf-8") if file.exists() else ""
        if not page.startswith(stamp):
            page = get(f"{SITE}/shader/{slug}/")
            if page is None:
                print("gone:", slug, flush=True)
                continue
            file.write_text(stamp + page, "utf-8", newline="")
        rows.append(parse(slug, page))
        if n % 100 == 0:
            print(n, flush=True)
    with open("shaders.jsonl", "w", encoding="utf-8", newline="\n") as out:
        for row in sorted(rows, key=lambda r: r["id"]):
            out.write(json.dumps(row, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
