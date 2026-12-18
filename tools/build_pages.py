"""Prepare the static GitHub Pages files from the canonical Python app."""

import argparse
from pathlib import Path
from shutil import copyfile


ROOT = Path(__file__).resolve().parents[1]


def build_pages(destination):
    python_destination = destination / "maelstrom"
    python_destination.mkdir(parents=True, exist_ok=True)
    (destination / ".nojekyll").touch()

    web = ROOT / "maelstrom" / "web"
    html = (web / "index.html").read_text(encoding="utf-8")
    html = html.replace('<html lang="es">', '<html lang="es" data-mode="pages">', 1)
    html = html.replace('<head>', '<head>\n  <link rel="icon" href="data:,">', 1)
    (destination / "index.html").write_text(
        html, encoding="utf-8",
    )
    for file in ("styles.css", "app.js"):
        copyfile(web / file, destination / file)
    for file in ("pages.js", "pages-worker.js"):
        copyfile(ROOT / "pages_runtime" / file, destination / file)
    for file in ("__init__.py", "gas.py", "report.py"):
        copyfile(ROOT / "maelstrom" / file, python_destination / file)
    copyfile(ROOT / "pages_runtime" / "browser.py", python_destination / "browser.py")
    copyfile(ROOT / "requirements.txt", python_destination / "reportlab-version.txt")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    build_pages(args.destination)
