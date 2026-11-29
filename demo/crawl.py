"""Step 1: crawl a small, link-dense corpus of Wikipedia articles.

The original project crawled a dump of NBC News pages from a course dataset that is not
public. This stand-in builds the same inputs (a folder of HTML files plus a file-to-URL
CSV) from a few hundred Wikipedia articles about the web and search.
"""
import csv, os, re, time, urllib.parse, urllib.request
from html.parser import HTMLParser

WORK = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".work")
RAW = os.path.join(WORK, "corpus-raw")
TARGET = 260
UA = "web-indexer-demo/1.0 (https://github.com/dutta14/web-indexer; small educational crawl)"
SEEDS = ["Web_crawler", "Search_engine", "PageRank", "Apache_Lucene", "Apache_Solr", "Information_retrieval",
         "Inverted_index", "Google_Search", "Hyperlink", "World_Wide_Web", "Natural_language_processing",
         "Spell_checker", "Tf%E2%80%93idf", "Sergey_Brin", "Larry_Page", "Tim_Berners-Lee", "Alan_Turing",
         "Artificial_intelligence", "Machine_learning", "Graph_theory"]
# Boilerplate pages that every article links to would dominate PageRank.
SKIP = re.compile(r"(Main_Page|_\(identifier\)|/Wayback_Machine|/Wikipedia$|/Wikimedia|/Creative_Commons)")


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            m = re.match(r"^(?:https://en\.wikipedia\.org)?/wiki/([^#?:]+)$", dict(attrs).get("href", ""))
            if m:
                self.links.append(m.group(1))


os.makedirs(RAW, exist_ok=True)
queue, seen, canon, rows = list(SEEDS), set(SEEDS), set(), []
while queue and len(canon) < TARGET:
    title = queue.pop(0)
    url = "https://en.wikipedia.org/wiki/" + title
    if SKIP.search(url):
        continue
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        page = urllib.request.urlopen(req, timeout=30).read().decode("utf-8")
    except Exception as e:
        print("skip", title, e)
        continue
    m = re.search(r'<link rel="canonical" href="([^"]+)"', page)
    target = m.group(1) if m else url
    if SKIP.search(target):
        continue
    if target in canon:
        # a redirect alias of a page we already have: map the alias to the same file
        rows.append((next(n for n, u in rows if u == target), url))
        continue
    canon.add(target)
    name = "%04d.html" % len(canon)
    open(os.path.join(RAW, name), "w", encoding="utf-8").write(page)
    rows.append((name, target))
    if url != target:
        rows.append((name, url))
    parser = Links()
    parser.feed(page)
    for link in parser.links:
        if link not in seen:
            seen.add(link)
            queue.append(link)
    time.sleep(0.3)
    if len(canon) % 25 == 0:
        print(f"{len(canon)} pages", flush=True)

with open(os.path.join(WORK, "UrlToHtml.csv"), "w", newline="") as f:
    csv.writer(f).writerows(rows)
print(f"crawled {len(canon)} pages")
