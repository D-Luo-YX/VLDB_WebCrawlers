# -*- coding: utf-8 -*-
"""
Crawl all workshop papers from https://www.vldb.org/2025/Workshops/vldb.html:
Output columns: workshop, title, pdf_url
Strategy:
- Workshop sections are separated by sub-headings (e.g., "## ADMS / ## AIDB / ...")
- Within each workshop section, collect all <a href="...pdf"> text as the title, and the href as the pdf_url
- Perform urljoin on the href to convert it to an absolute URL
- Use ftfy to fix garbled characters and line break hyphens in the title
- Write CSV files (utf-8 sig) as you crawl
"""
import csv
import re
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup, NavigableString, Tag
from ftfy import fix_text

PAGE_URL = "https://www.vldb.org/2025/Workshops/vldb.html"
OUT_CSV  = "vldb_2025_workshops.csv"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/123.0.0.0 Safari/537.36"
}


WORKSHOP_TAGS = {
    "ADMS", "AIDB", "CDMS", "DaSH", "DATAI", "GuideAI",
    "LS-NSL", "LSGDA", "QDB", "TaDA", "DEC",
    "LLM+Graph", "LLM+Spatial", "PhD"
}

def clean_text(s: str) -> str:
    """Fix common garbled characters, line break hyphens, and compress whitespace."""
    if not s:
        return ""
    s = fix_text(s)
    s = re.sub(r"-\s*\n\s*", "-", s)
    s = re.sub(r"\s*\n\s*", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s

def fetch_html(url: str) -> str:
    r = requests.get(url, headers=HEADERS, timeout=30)
    r.raise_for_status()
    return r.text

def is_workshop_header(tag: Tag) -> bool:
    """Determine if this is the start of a workshop section ('## ADMS' etc.)."""
    if not isinstance(tag, Tag):
        return False
    if tag.name not in ("h2", "h3"):
        return False
    txt = clean_text(tag.get_text(" ", strip=True))
    return txt in WORKSHOP_TAGS

def iter_until_next_header(start: Tag):
    """Traverse the subsequent sibling nodes of start in sequence until the next h2/h3 is encountered."""
    cur = start.next_sibling
    while cur:
        if isinstance(cur, Tag) and cur.name in ("h2", "h3"):
            break
        yield cur
        cur = cur.next_sibling

def extract_pdfs_in_block(block_root, base_url: str):
    """Extract all .pdf links within a segment (a collection of sibling nodes)."""
    for node in block_root:
        if not isinstance(node, Tag):
            continue
        for a in node.find_all("a", href=True):
            href = a["href"]
            if ".pdf" not in href.lower():
                continue
            if href.startswith("#"):
                continue
            pdf_url = href if href.startswith(("http://", "https://")) else urljoin(base_url, href)
            title = clean_text(a.get_text(" ", strip=True)) or clean_text(pdf_url.rsplit("/", 1)[-1].replace(".pdf", ""))
            yield title, pdf_url

def main():
    html = fetch_html(PAGE_URL)
    soup = BeautifulSoup(html, "html.parser")

    # Find all workshops starting with the title (in document order)
    headers = [h for h in soup.find_all(["h2", "h3"]) if is_workshop_header(h)]

    if not headers:
        print("No workshop headings (h2/h3) were found. Please check if the page structure has changed.")
        return

    total = 0
    with open(OUT_CSV, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["workshop", "title", "pdf_url"])

        for h in headers:
            workshop = clean_text(h.get_text(" ", strip=True))
            block = list(iter_until_next_header(h))
            items = list(extract_pdfs_in_block(block, PAGE_URL))

            if not items:
                print(f"{workshop}: No .pdf links found in this paragraph.")
                continue

            print(f"\n=== {workshop} ===")
            for title, pdf_url in items:
                w.writerow([workshop, title, pdf_url])
                f.flush()  # 
                total += 1
                print(f"- {title[:100]}  |  {pdf_url}")

    print(f"\n Completed: {total} Saved to {OUT_CSV}")

if __name__ == "__main__":
    main()
