#!/usr/bin/env python3
"""Draw social-card.jpg, the picture a link to this site shows in a chat or a post (1200 x 630).

    python3 -I scripts/make-share-card.py [--fonts FOLDER]

The name and the line are read from index.html (its h1 and its welcome line) and the address from its canonical
link, so the card says what the front page says. The layout is scripts/share-card/card.html, and the mark beside it
is an exact copy from brand-assets (scripts/share-card/PROVENANCE.md).

Needs a Mac with Google Chrome, which runs without a window. The two typefaces are the site's own, Young Serif and
Figtree, read from the changelog-astro clone beside this one, or from --fonts. Nothing is fetched from anywhere.
Before a new design, keep the card it replaces: git mv social-card.jpg social-card-<its date>.jpg
Afterwards, refresh the cached previews: SOCIAL-PREVIEWS.md in the organization's .github repository.
"""
import argparse
import html
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PARTS = ROOT / "scripts" / "share-card"
CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")


def stop(message):
    sys.exit(f"make-share-card: {message}")


def words(page, pattern, what):
    found = re.search(pattern, page, re.S)
    if not found:
        stop(f"could not find {what} in index.html; has its shape changed?")
    text = re.sub(r"<cite>.*?</cite>|<[^>]+>", " ", found.group(1), flags=re.S)
    return html.escape(html.unescape(" ".join(text.split())))


def main():
    args = argparse.ArgumentParser(description="Draw social-card.jpg from the front page's own words.")
    args.add_argument("--fonts", type=Path, default=ROOT.parent / "changelog-astro" / "astro" / "src" / "og" / "fonts")
    fonts = args.parse_args().fonts.resolve()
    for name in ("YoungSerif-400.ttf", "Figtree-500.ttf", "Figtree-700.ttf"):
        if not (fonts / name).is_file():
            stop(f"{name} is not in {fonts}; pass --fonts with the folder that holds it.")
    if not CHROME.exists():
        stop(f"Google Chrome is not at {CHROME}.")

    page = (ROOT / "index.html").read_text(encoding="utf-8")
    fill = {
        "name": words(page, r"<h1>(.*?)</h1>", "the name (h1)"),
        "line": words(page, r'<p class="welcome">(.*?)</p>', "the welcome line"),
        "address": words(page, r'<link rel="canonical" href="https://([^"/]+)/">', "the canonical address"),
        "fonts": fonts.as_uri(),
        "mark": (PARTS / "spore-print-clear-on-dark.svg").as_uri(),
    }
    card = (PARTS / "card.html").read_text(encoding="utf-8")
    for key, value in fill.items():
        card = card.replace("{{" + key + "}}", value)

    target = ROOT / "social-card.jpg"
    with tempfile.TemporaryDirectory(prefix="share-card-") as work:
        source, shot = Path(work, "card.html"), Path(work, "card.png")
        source.write_text(card, encoding="utf-8")
        run = subprocess.run(
            [CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
             "--force-device-scale-factor=1", "--allow-file-access-from-files", f"--user-data-dir={work}/profile",
             "--window-size=1200,630", "--virtual-time-budget=4000", f"--screenshot={shot}", source.as_uri()],
            capture_output=True, text=True, timeout=90)
        if run.returncode or not shot.exists():
            stop(f"Chrome could not draw the card: {run.stderr.strip()[-400:]}")
        subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "92", shot, "--out", target],
                       check=True, capture_output=True)
    print(f"drew {target.name}: {fill['name']} / {fill['line']} / {fill['address']}")


if __name__ == "__main__":
    main()
