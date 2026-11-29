"""Step 2: reduce each saved Wikipedia page to its article body.

Wikipedia's navigation, sidebars and tables of contents would otherwise dominate both
the link graph and the result snippets. The output pages carry <title>, og:url and
og:description tags, as the news pages in the original dataset did.
"""
import csv, html, os, re
from html.parser import HTMLParser

WORK = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".work")
RAW, OUT = os.path.join(WORK, "corpus-raw"), os.path.join(WORK, "corpus")
DROP = ("sup", "style", "script", "table", "figure")


class Article(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title, self.paras = "", []
        self._t = self._skip = self._c = self._p = self._d = 0
        self._cur = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "title":
            self._t = 1
        if tag in DROP:
            self._skip += 1
        if tag == "div" and a.get("id") == "mw-content-text":
            self._c, self._d = 1, 0
        elif self._c and tag == "div":
            self._d += 1
        if self._c and not self._skip:
            if tag == "p":
                self._p, self._cur = 1, []
            elif tag == "a" and self._p:
                href = a.get("href", "")
                if href.startswith("/wiki/"):
                    href = "https://en.wikipedia.org" + href
                if href.startswith("https://en.wikipedia.org/wiki/"):
                    self._cur.append('<a href="%s">' % html.escape(href, quote=True))
                else:
                    self._cur.append("<a>")

    def handle_endtag(self, tag):
        if tag == "title":
            self._t = 0
        if tag in DROP and self._skip:
            self._skip -= 1
        if self._c and self._p and tag == "a":
            self._cur.append("</a>")
        if self._c and self._p and tag == "p":
            self._p = 0
            s = "".join(self._cur).strip()
            if re.sub(r"<[^>]+>", "", s).strip():
                self.paras.append(s)
        if self._c and tag == "div":
            if self._d == 0:
                self._c = 0
            else:
                self._d -= 1

    def handle_data(self, d):
        if self._t:
            self.title += d
        if self._c and self._p and not self._skip:
            self._cur.append(html.escape(d))


os.makedirs(OUT, exist_ok=True)
done = set()
for name, url in csv.reader(open(os.path.join(WORK, "UrlToHtml.csv"))):
    if name in done:
        continue
    done.add(name)
    a = Article()
    a.feed(open(os.path.join(RAW, name), encoding="utf-8").read())
    title = re.sub(r" - Wikipedia$", "", a.title.strip())
    first = html.unescape(re.sub(r"<[^>]+>", "", a.paras[0])) if a.paras else ""
    if len(first) > 200:
        first = first[:200].rsplit(" ", 1)[0] + "…"
    page = (
        '<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">\n'
        f"<title>{html.escape(title)}</title>\n"
        f'<meta property="og:url" content="{html.escape(url, quote=True)}">\n'
        f'<meta property="og:description" content="{html.escape(first, quote=True)}">\n'
        f"</head><body>\n<h1>{html.escape(title)}</h1>\n"
        + "\n".join(f"<p>{p}</p>" for p in a.paras)
        + "\n</body></html>\n"
    )
    open(os.path.join(OUT, name), "w", encoding="utf-8").write(page)
print(f"cleaned {len(done)} pages")
