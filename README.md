# web-indexer

A small search engine built end to end: crawl pages, extract the link graph, compute PageRank, index the text in Solr, and serve a search UI with spell correction and autocomplete. Built for USC CS 572 (Information Retrieval) in 2018.

A fuller write-up, with the architecture, query flow and ranking algorithms, is at [anindya.dev/web-indexer](https://anindya.dev/web-indexer/).

You can switch between two rankings for the same query. **Lucene** ranks by text relevance; **PageRank** ranks by how linked-to a page is.

## Screenshots

The demo below runs on a corpus of 260 Wikipedia articles about search, the web and computing.

**Autocomplete** suggests titles as you type.

![Autocomplete suggestions for "page"](docs/screenshots/02-autocomplete.png)

**Lucene ranking** for "search engine": best text match first.

![Lucene results for "search engine"](docs/screenshots/03-lucene.png)

**PageRank ranking** for the same query: the most linked-to pages float up, so *Artificial intelligence* and *Web browser* outrank closer text matches.

![PageRank results for "search engine"](docs/screenshots/04-pagerank.png)

**Spell correction**: "serch engin" is corrected to "search engine", with a link to search the original.

![Spell-corrected results for "serch engin"](docs/screenshots/05-spellcheck.png)

### More examples

"internet" with Lucene puts the article of that name first, then pages that are closest to the term, such as *Internet Archive* and *Heritrix*.

![Lucene results for "internet"](docs/screenshots/06-internet-lucene.png)

The same query with PageRank leads with *Search engine*, *Artificial intelligence* and *Web browser*, the pages the rest of the corpus links to most.

![PageRank results for "internet"](docs/screenshots/07-internet-pagerank.png)

A typo such as "hyprlink" is corrected to "hyperlink", and the original spelling stays one click away.

![Spell-corrected results for "hyprlink"](docs/screenshots/09-hyperlink-spell.png)

## How it works

| Part | Stack | Job |
| --- | --- | --- |
| `link-extractor` | Java, [jsoup](https://jsoup.org/) | Turns crawled HTML into an edge list: one edge per hyperlink |
| `page-rank` | Python, [NetworkX](https://networkx.github.io/) | Scores every page from the edge list |
| `tika-parser` | Java, [Apache Tika](https://tika.apache.org/) | Extracts text from all pages to build the spell-check dictionary |
| `website` | PHP, AngularJS, Solr | Search, spell correction (`SpellCorrector.php`) and autocomplete over Solr |

## Run it locally

Needs Java 17+, Python 3 with `networkx numpy scipy`, PHP 8 and Apache Solr 9+.

```sh
cd demo
./demo.sh setup   # crawls the corpus, runs the pipeline, indexes into Solr
./demo.sh start   # serves http://127.0.0.1:8765
./demo.sh stop
```

`demo/` runs the original `link-extractor`, `page-rank` and `website` code, with path and PHP 8 fixes applied to a copy under `demo/.work`.

## About the demo data

The original project indexed an NBC News crawl provided by the course, which isn't in this repo. The demo substitutes Wikipedia articles (text is [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/); each result links to its source article). Other stand-ins, since the 2018 setup no longer runs as-is:

- The spell-check dictionary is generated with a Python script instead of the Tika step.
- PageRank is stored as a plain Solr field instead of an external file field.
- A small shim replaces the missing `solr-php-client` library.
- Solr 10 and PHP 8 replace the 2018 versions.
