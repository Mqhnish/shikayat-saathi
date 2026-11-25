#!/usr/bin/env python3
"""Export the idea brief and build summary to PDF for the Drive folder.

  .venv/bin/pip install markdown          # once; only this script needs it
  .venv/bin/python scripts/export_pdfs.py  # writes drive-folder/IdeaBrief.pdf and drive-folder/BuildSummary.pdf

Uses headless Google Chrome to print. Placeholders still waiting for the deployment ([... after deploy], [live URL ...])
are highlighted in yellow so they cannot slip into the submission unnoticed; the script lists any it finds.
"""
from __future__ import annotations

import html
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "drive-folder"
DOCS = {"IdeaBrief.pdf": ROOT / "docs" / "IDEA-BRIEF.md", "BuildSummary.pdf": ROOT / "docs" / "BUILD-SUMMARY.md"}
CHROME_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    shutil.which("google-chrome") or "", shutil.which("chromium") or "", shutil.which("chrome") or "",
]
PLACEHOLDER = re.compile(r"\[[^\]\[]{0,80}?(?:after\s+deploy|live\s+URL|to\s+measure)[^\]\[]{0,80}\]")

CSS = """
@page { size: A4; margin: 13mm 15mm 12mm; }
html { font-family: "Helvetica Neue", Helvetica, Arial, "Kohinoor Devanagari", "Noto Sans Devanagari", sans-serif;
       font-size: 9.4pt; line-height: 1.4; color: #111; }
body { margin: 0; }
h1 { font-size: 17pt; margin: 0 0 2pt; letter-spacing: -0.01em; }
.sub { color: #555; margin: 0 0 10pt; font-size: 9pt; border-bottom: 0.6pt solid #bbb; padding-bottom: 6pt; }
h2 { font-size: 11pt; margin: 11pt 0 3pt; color: #0b5c5c; }
p, li { margin: 0 0 4pt; }
ul, ol { margin: 0 0 5pt; padding-left: 15pt; }
code { font-family: Menlo, Consolas, monospace; font-size: 8.4pt; }
table { border-collapse: collapse; width: 100%; font-size: 8.1pt; line-height: 1.32; margin: 4pt 0 6pt; }
th, td { border-bottom: 0.5pt solid #c8c8c8; padding: 3pt 4pt; vertical-align: top; text-align: left; }
th { border-bottom: 0.9pt solid #555; font-weight: 600; }
tr { page-break-inside: avoid; }
mark { background: #ffe86b; padding: 0 1pt; }
a { color: #0b5c5c; text-decoration: none; }
"""


def chrome() -> str:
    for c in CHROME_CANDIDATES:
        if c and Path(c).exists():
            return c
    sys.exit("Google Chrome not found; open the generated HTML and print to PDF instead.")


def to_html(md_text: str, title: str) -> str:
    # Drop the author's note to ourselves ("*(Submit as PDF ...)*") and pull the H1 out for the header block.
    md_text = re.sub(r"^\*\(Submit as PDF.*?\)\*\s*$", "", md_text, flags=re.M)
    m = re.match(r"#\s+(.+)\n", md_text)
    h1 = m.group(1).strip() if m else title
    body_md = md_text[m.end():] if m else md_text
    body = markdown.markdown(body_md, extensions=["tables", "sane_lists"])
    body = re.sub(r"(https://[^\s<]+)", r'<a href="\1">\1</a>', body)
    body = PLACEHOLDER.sub(lambda x: f"<mark>{x.group(0)}</mark>", body)
    sub = "Shikayat Saathi · Team Tokenisers · Campus to Cloud Hackathon (AWS), Techfest 2026-27, IIT Bombay"
    return (f"<!doctype html><html lang='en'><head><meta charset='utf-8'><title>{html.escape(h1)}</title>"
            f"<style>{CSS}</style></head><body><h1>{html.escape(h1)}</h1><p class='sub'>{sub}</p>{body}</body></html>")


def main() -> int:
    OUT.mkdir(exist_ok=True)
    exe = chrome()
    left = []
    with tempfile.TemporaryDirectory() as tmp:
        for name, src in DOCS.items():
            text = src.read_text(encoding="utf-8")
            left += [f"{src.name}: {' '.join(p.split())}" for p in PLACEHOLDER.findall(text)]
            page = Path(tmp) / (src.stem + ".html")
            page.write_text(to_html(text, src.stem), encoding="utf-8")
            pdf = OUT / name
            subprocess.run([exe, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={tmp}/profile",
                            f"--print-to-pdf={pdf}", page.as_uri()], check=True, capture_output=True, timeout=120)
            print(f"wrote {pdf.relative_to(ROOT)}")
    if left:
        print("\nPlaceholders still to fill (highlighted in the PDFs):")
        print("\n".join(f"  {p}" for p in left))
    return 0


if __name__ == "__main__":
    sys.exit(main())
