"""Step 3: stage runnable copies of the original code, with only the machine-specific bits changed.

The original sources hard-code Windows paths on the author's laptop and target PHP 5.
Everything is copied into demo/.work and patched there, so the project files stay as written.
"""
import os, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WORK = os.path.join(HERE, ".work")
WIN_DIR = r'"C:\\Users\\anind\\Downloads\\NBC_News-20180407T052036Z-001\\NBC_News\\HTML files\\HTML files'


def patch(path, replacements):
    text = open(path, encoding="utf-8").read()
    for old, new in replacements:
        assert old in text, f"{path}: expected text not found: {old[:50]}"
        text = text.replace(old, new)
    open(path, "w", encoding="utf-8").write(text)


def copy(src, dst):
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    shutil.copytree(src, dst) if os.path.isdir(src) else shutil.copy(src, dst)


os.makedirs(os.path.join(WORK, "java"), exist_ok=True)
java = os.path.join(WORK, "java", "ExtractLinks.java")
copy(os.path.join(ROOT, "link-extractor/src/main/java/ExtractLinks.java"), java)
patch(java, [
    (WIN_DIR + '";', f'"{os.path.join(WORK, "corpus")}";'),
    (r'"C:\\Users\\anind\\Downloads\\NBC_News-20180407T052036Z-001\\NBC_News\\UrlToHtml_NBCNews.csv"',
     f'"{os.path.join(WORK, "UrlToHtml.csv")}"'),
    # opencsv 5 throws a checked CsvValidationException from readNext()
    ("catch (IOException e) {\n            e.printStackTrace();\n        }\n    }\n\n    private Set<String> createEdges",
     "catch (Exception e) {\n            e.printStackTrace();\n        }\n    }\n\n    private Set<String> createEdges"),
])

rank = os.path.join(WORK, "page_rank.py")
copy(os.path.join(ROOT, "page-rank/page_rank.py"), rank)
patch(rank, [
    ('"edgeList.txt"', f'"{os.path.join(WORK, "edgeList.txt")}"'),
    ("'external_pageRankFile.txt'", f"'{os.path.join(WORK, 'external_pageRankFile.txt')}'"),
    (WIN_DIR + r'\\"', f'"{os.path.join(WORK, "corpus")}/"'),
])

site = os.path.join(WORK, "website")
copy(os.path.join(ROOT, "website"), site)
patch(os.path.join(site, "search.php"), [
    (WIN_DIR + r'\\";', '"corpus/";'),
    ('fgetcsv($handle, ",")', 'fgetcsv($handle, 0, ",")'),  # PHP 8 treats the 2nd argument as a length
])
dst = os.path.join(site, "solr-php-client", "Apache", "Solr")
os.makedirs(dst, exist_ok=True)
shutil.copy(os.path.join(HERE, "shim", "Service.php"), dst)
shutil.copy(os.path.join(HERE, "shim", "compat.php"), os.path.join(site, "compat.php"))
shutil.copy(os.path.join(WORK, "UrlToHtml.csv"), os.path.join(site, "UrlToHtml_NBCNews.csv"))
link = os.path.join(site, "corpus")
if os.path.islink(link):
    os.remove(link)
os.symlink(os.path.join(WORK, "corpus"), link)
print("staged")
