# -*- coding: utf-8 -*-

import csv
import json
import re
import sys
import time
from typing import List, Tuple
from urllib.parse import urljoin

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import TimeoutException, WebDriverException, NoSuchElementException, StaleElementReferenceException
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

BASE_URL = "http://vldb.org/pvldb/volumes/18/"
WAIT_SEC = 25

# ---------- TiTle ----------
def _collapse_triples(s: str) -> str:
    return re.sub(r'([A-Za-z])\1{2,}', r'\1\1', s)

def _insert_missing_spaces(s: str) -> str:
    s = re.sub(r'(?<=\w)and(?=\w)', r' and ', s)
    s = re.sub(r'(?<=[,:;])(?=\S)', r' ', s)
    return s

def _fix_mojibake(s: str) -> str:
    if "Ã" in s or "�" in s:
        try:
            candidate = s.encode("latin1", errors="ignore").decode("utf-8", errors="ignore")
            if candidate.count("Ã") < s.count("Ã"):
                return candidate
        except Exception:
            pass
    return s

def clean_title(raw: str) -> str:
    if not raw:
        return ""
    t = raw.strip()
    t = _fix_mojibake(t)
    t = _insert_missing_spaces(t)
    t = _collapse_triples(t)
    t = re.sub(r"\s+", " ", t).strip()
    return t

# ---------- Selenium ----------
def robust_scroll(driver, rounds: int = 12, pause: float = 1.0):
    last_h = -1
    for _ in range(rounds):
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(pause)
        h = driver.execute_script("return document.body.scrollHeight")
        if h == last_h:
            break
        last_h = h

def extract_issue_no_from_id(issue_id: str) -> str:
    m = re.match(r"issue-(\d+)$", issue_id or "")
    return m.group(1) if m else "?"

def collect_cards_in_order(driver) -> List[Tuple[str, object]]:
    result = []
    issue_divs = driver.find_elements(By.CSS_SELECTOR, 'div[id^="issue-"]')
    for issue_div in issue_divs:
        issue_no = extract_issue_no_from_id(issue_div.get_attribute("id") or "")
        cards = issue_div.find_elements(By.CSS_SELECTOR, 'a[href*="/pvldb/volumes/18/paper/"]')
        for card in cards:
            result.append((issue_no, card))
    return result

def scrape():
    opts = Options()
    opts.add_argument("--disable-gpu")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--window-size=1366,1000")
    opts.add_argument("--headless=new")

    try:
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=opts)
    except WebDriverException as e:
        print(f" Failed to launch the browser:{e}", file=sys.stderr)
        sys.exit(2)

    csv_path = "vldb_vol18_titles_pdfs.csv"
    ndjson_path = "vldb_vol18_titles_pdfs.ndjson"
    json_path = "vldb_vol18_titles_pdfs.json"

    all_records = []

    try:
        driver.get(BASE_URL)
        wait = WebDriverWait(driver, WAIT_SEC)
        wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, 'div[id^="issue-"]')))

        robust_scroll(driver, rounds=14, pause=1.0)
        cards = collect_cards_in_order(driver)

        if not cards:
            print("No paper cards found")
            return

        with open(csv_path, "w", newline="", encoding="utf-8") as f_csv, \
             open(ndjson_path, "w", encoding="utf-8") as f_ndjson:

            writer = csv.writer(f_csv)
            writer.writerow(["issue", "title", "paper_url", "pdf_url"])

            for idx, (issue_no, card) in enumerate(cards, 1):
                try:
                    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", card)
                    time.sleep(0.05)
                except Exception:
                    pass

                try:
                    h5 = card.find_element(By.CSS_SELECTOR, "h5")
                    raw_title = h5.text
                except (NoSuchElementException, StaleElementReferenceException):
                    raw_title = ""
                title = clean_title(raw_title)

                #  url
                paper_url = card.get_attribute("href") or ""
                if paper_url.startswith("/"):
                    paper_url = urljoin(BASE_URL, paper_url)

                # PDF url
                pdf_url = ""
                try:
                    pdf_a = card.find_element(By.CSS_SELECTOR, 'a[href$=".pdf"]')
                    href = pdf_a.get_attribute("href") or ""
                    pdf_url = href if href.startswith("http") else urljoin(BASE_URL, href)
                except NoSuchElementException:
                    pass

                rec = {"issue": issue_no, "title": title, "paper_url": paper_url, "pdf_url": pdf_url}

                # Write to CSV
                writer.writerow([rec["issue"], rec["title"], rec["paper_url"], rec["pdf_url"]])
                f_csv.flush()
                f_ndjson.write(json.dumps(rec, ensure_ascii=False) + "\n")
                f_ndjson.flush()

                all_records.append(rec)

                print(f"[{idx}/{len(cards)}] No.{issue_no} | {title or '(no title)'}")

                time.sleep(0.15)

    except TimeoutException:
        print("Timeout: The page did not render properly", file=sys.stderr)
    finally:
        driver.quit()

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(all_records, f, ensure_ascii=False, indent=2)

    print(f"\n Completed, result file:\n- CSV: {csv_path}\n- NDJSON: {ndjson_path}\n- JSON: {json_path}")

if __name__ == "__main__":
    scrape()
