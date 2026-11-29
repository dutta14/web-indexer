#!/usr/bin/env bash
# Runs the web indexer locally: crawl -> link extraction -> PageRank -> Solr index -> search UI.
#
#   ./demo.sh setup   build the corpus and index it (one-off, a few minutes)
#   ./demo.sh start   start Solr and the PHP server, then open http://127.0.0.1:8765
#   ./demo.sh stop    stop both
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd -P)"
WORK="$HERE/.work"
PORT="${PORT:-8765}"
SOLR_BIN="${SOLR_BIN:-$(command -v solr || echo /opt/homebrew/opt/solr/bin/solr)}"
JARS=(
  org/jsoup/jsoup/1.17.2/jsoup-1.17.2.jar
  com/opencsv/opencsv/5.9/opencsv-5.9.jar
  org/apache/commons/commons-lang3/3.14.0/commons-lang3-3.14.0.jar
  org/apache/commons/commons-text/1.11.0/commons-text-1.11.0.jar
  commons-beanutils/commons-beanutils/1.9.4/commons-beanutils-1.9.4.jar
  commons-logging/commons-logging/1.2/commons-logging-1.2.jar
  commons-collections/commons-collections/3.2.2/commons-collections-3.2.2.jar
  org/apache/commons/commons-collections4/4.4/commons-collections4-4.4.jar
)

need() { command -v "$1" >/dev/null || { echo "missing: $1 ($2)"; exit 1; }; }

start_solr() {
  mkdir -p "$WORK/solr-home"
  if [ ! -f "$WORK/solr-home/solr.xml" ]; then
    for c in "$(dirname "$SOLR_BIN")/../server/solr/solr.xml" /opt/homebrew/var/lib/solr/solr.xml /usr/local/var/lib/solr/solr.xml; do
      [ -f "$c" ] && { cp "$c" "$WORK/solr-home/"; break; }
    done
    [ -f "$WORK/solr-home/solr.xml" ] || { echo "could not find a solr.xml to copy into $WORK/solr-home"; exit 1; }
  fi
  curl -sf localhost:8983/solr/ >/dev/null || "$SOLR_BIN" start --user-managed --solr-home "$WORK/solr-home" -p 8983
}

setup() {
  need java "JDK 17+"; need javac "JDK 17+"; need python3 "Python 3"; need php "PHP 8"; need "$SOLR_BIN" "Apache Solr 9+; set SOLR_BIN"
  python3 -c "import networkx, numpy, scipy" 2>/dev/null || { echo "pip install networkx numpy scipy"; exit 1; }
  mkdir -p "$WORK/lib"
  for j in "${JARS[@]}"; do [ -f "$WORK/lib/$(basename "$j")" ] || curl -sfo "$WORK/lib/$(basename "$j")" "https://repo1.maven.org/maven2/$j"; done
  CP="$(ls "$WORK"/lib/*.jar | tr '\n' ':')"

  [ -f "$WORK/UrlToHtml.csv" ] || python3 "$HERE/crawl.py"
  python3 "$HERE/clean.py"
  python3 "$HERE/stage.py"

  echo "link-extractor"; javac -cp "$CP" -d "$WORK/java" "$WORK/java/ExtractLinks.java"
  (cd "$WORK" && java -cp "$WORK/java:$CP" ExtractLinks)
  echo "page-rank"; python3 "$WORK/page_rank.py"

  start_solr
  "$SOLR_BIN" delete -c anindya >/dev/null 2>&1 || true
  "$SOLR_BIN" create -c anindya >/dev/null
  python3 "$HERE/index.py"
}

start() {
  [ -d "$WORK/website" ] || { echo "run ./demo.sh setup first"; exit 1; }
  start_solr
  [ -f "$WORK/php.pid" ] && kill -0 "$(cat "$WORK/php.pid")" 2>/dev/null && { echo "http://127.0.0.1:$PORT"; return; }
  php -d display_errors=0 -d memory_limit=2048M -d "auto_prepend_file=$WORK/website/compat.php" \
    -S "127.0.0.1:$PORT" -t "$WORK/website" >"$WORK/php.log" 2>&1 &
  echo $! >"$WORK/php.pid"
  echo "http://127.0.0.1:$PORT"
}

stop() {
  [ -f "$WORK/php.pid" ] && kill "$(cat "$WORK/php.pid")" 2>/dev/null || true
  rm -f "$WORK/php.pid"
  "$SOLR_BIN" stop -p 8983 || true
}

case "${1:-}" in
  setup) setup ;;
  start) start ;;
  stop) stop ;;
  *) sed -n '2,6p' "$0" ;;
esac
