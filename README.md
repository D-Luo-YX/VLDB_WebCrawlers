# VLDB_WebCrawlers

**VLDB_WebCrawlers** is a reproducible web-scraping project designed to collect full papers and workshop materials from the **VLDB (Very Large Data Bases) Conference** website.  
It provides both an interactive notebook for quick experimentation and standalone Python modules for automated runs.

## ✨ Features

- **Conference Paper Collection** – Downloads titles, and PDF/URL links of VLDB main-conference papers.
- **Workshop Paper Collection** – Crawls and stores workshop paper information.

## Execute the remaining notebook cells to start crawling.
```bash
git clone https://github.com/D-Luo-YX/VLDB_WebCrawlers.git
cd VLDB_WebCrawlers


python -m venv .venv
source .venv/bin/activate        # Linux / macOS
.\.venv\Scripts\Activate         # Windows


pip install -r requirements.txt


```
Run The Code and Get the url .csv file
```
jupyter notebook VLDB_WebCrawlers.ipynb
# or
python VLDB_Conference.py
python VLDB_Workshop.py
```
