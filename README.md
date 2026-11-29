# web-indexer

A small search engine built end to end: crawl pages, extract the link graph, compute PageRank, index the text in Solr, and serve a search UI with spell correction and autocomplete. Built for USC CS 572 (Information Retrieval) in 2018.

**Architecture, query flow, the Lucene and PageRank algorithms, results and limitations are written up at [anindya.dev/web-indexer](https://anindya.dev/web-indexer/).**

![PageRank results for "search engine" in the search UI](docs/screenshots/04-pagerank.png)

The same query can be ranked two ways: **Lucene** by text relevance, **PageRank** by how linked-to a page is. More screenshots are on the project page.

## Layout

| Directory | Stack | Job |
| --- | --- | --- |
| `link-extractor` | Java, jsoup | Crawled HTML to an edge list |
| `page-rank` | Python, NetworkX | Scores every page from the edge list |
| `tika-parser` | Java, Apache Tika | Extracts text for the spell-check dictionary |
| `website` | PHP, AngularJS, Solr | Search, spell correction and autocomplete |
| `demo` | Shell, Python | Runs all of the above locally on a Wikipedia corpus |

## Run it locally

Needs Java 17+, Python 3 with `networkx numpy scipy`, PHP 8 and Apache Solr 9+.

```sh
cd demo
./demo.sh setup   # crawls the corpus, runs the pipeline, indexes into Solr
./demo.sh start   # serves http://127.0.0.1:8765
./demo.sh stop
```

The demo indexes 260 Wikipedia articles (text is [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/); each result links to its source) in place of the NBC News crawl the course provided. What else differs from the 2018 setup is listed in the [write-up](https://anindya.dev/web-indexer/).

## License

[MIT](LICENSE). `website/SpellCorrector.php` is by Felipe Ribeiro, also MIT, and keeps its own notice.
