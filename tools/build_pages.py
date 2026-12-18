"""Prepare the static GitHub Pages files from the canonical Python app."""

import argparse
from hashlib import sha256
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def build_pages(destination):
    web = ROOT / "maelstrom" / "web"
    runtime = ROOT / "pages_runtime"
    assets = {
        **{file: web / file for file in ("styles.css", "app.js", "memory.js", "memory-document.js",
                                         "pdf-preview.js", "latex.js", "latex-worker.js")},
        **{file: runtime / file for file in ("pages.js", "pages-worker.js")},
        **{f"maelstrom/{file}": ROOT / "maelstrom" / file
           for file in ("__init__.py", "gas.py", "report.py", "memoria.tex")},
        "maelstrom/browser.py": runtime / "browser.py",
    }
    contents = {name: source.read_bytes() for name, source in assets.items()}
    digest = sha256()
    for name, data in sorted(contents.items()):
        digest.update(name.encode("utf-8"))
        digest.update(b"\0")
        digest.update(data)
    prefix = "assets/" + digest.hexdigest()[:16]
    for name, data in contents.items():
        target = destination / prefix / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

    html = (web / "index.html").read_text(encoding="utf-8")
    html = html.replace('<html lang="es">', '<html lang="es" data-mode="pages">', 1)
    html = html.replace('<head>', '<head>\n  <link rel="icon" href="data:,">', 1)
    html = html.replace('href="./styles.css"', f'href="./{prefix}/styles.css"', 1)
    html = html.replace('src="./app.js"', f'src="./{prefix}/app.js"', 1)
    (destination / "index.html").write_text(html, encoding="utf-8")
    (destination / ".nojekyll").touch()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    build_pages(args.destination)
