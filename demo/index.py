"""Step 4: configure the Solr core and index the corpus.

Stands in for two things the original relied on and did not keep: the Solr schema, and the
Tika-based indexing run. It also writes big.txt, the dictionary SpellCorrector.php reads.
"""
import csv, json, os, re, urllib.request
from html.parser import HTMLParser

WORK = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".work")
SOLR = "http://localhost:8983/solr/anindya"


def call(path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(SOLR + path, data=data, headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req))


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title, self.desc, self.url, self.text = "", "", "", []
        self._t = self._body = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "title":
            self._t = 1
        if tag == "body":
            self._body = 1
        if tag == "meta":
            if a.get("property") == "og:description":
                self.desc = a.get("content", "")
            if a.get("property") == "og:url":
                self.url = a.get("content", "")

    def handle_endtag(self, tag):
        if tag == "title":
            self._t = 0

    def handle_data(self, d):
        if self._t:
            self.title += d
        if self._body:
            self.text.append(d)


# Schema: single-valued fields, and everything searchable through the default field.
call("/schema", {"add-field": [
    {"name": "title", "type": "text_general", "stored": True, "multiValued": False},
    {"name": "og_description", "type": "text_general", "stored": True, "multiValued": False},
    {"name": "og_url", "type": "string", "stored": True, "multiValued": False},
    {"name": "content", "type": "text_general", "stored": True, "multiValued": False},
    {"name": "pageRankFile", "type": "pfloat", "stored": True, "indexed": True, "docValues": True,
     "multiValued": False}]})
call("/schema", {"add-copy-field": [{"source": s, "dest": "_text_"} for s in ("title", "og_description", "content")]})

# Autocomplete: page titles, matched on any word, as suggest.php expects from /suggest.
call("/config", {
    "add-searchcomponent": {"name": "suggest", "class": "solr.SuggestComponent", "suggester": {
        "name": "suggest", "lookupImpl": "AnalyzingInfixLookupFactory", "dictionaryImpl": "DocumentDictionaryFactory",
        "field": "title", "weightField": "pageRankFile", "suggestAnalyzerFieldType": "text_general",
        "indexPath": "suggester_infix", "highlight": "false", "buildOnCommit": "false", "buildOnStartup": "false"}},
    "add-requesthandler": {"name": "/suggest", "class": "solr.SearchHandler", "startup": "lazy",
                           "defaults": {"suggest": "true", "suggest.count": "8", "suggest.dictionary": "suggest"},
                           "components": ["suggest"]}})

ranks = {}
for line in open(os.path.join(WORK, "external_pageRankFile.txt")):
    key, value = line.strip().rsplit("=", 1)
    ranks[os.path.basename(key)] = float(value)

docs = []
big = open(os.path.join(WORK, "website", "big.txt"), "w")
for name in sorted(os.listdir(os.path.join(WORK, "corpus"))):
    page = Page()
    page.feed(open(os.path.join(WORK, "corpus", name), encoding="utf-8").read())
    body = re.sub(r"\s+", " ", " ".join(page.text)).strip()
    big.write(body.lower() + "\n")
    docs.append({"id": f"corpus/{name}", "title": page.title.strip(), "og_url": page.url,
                 "og_description": page.desc, "content": body, "pageRankFile": ranks.get(name, 0.0)})
big.close()

call("/update?commit=true", docs)
call("/suggest?q=a&suggest.build=true")
print(f"indexed {len(docs)} documents")
