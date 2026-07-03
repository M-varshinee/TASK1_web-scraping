"""
Books to Scrape - Web Scraper (Improved)
==========================================

Scrapes book listings from https://books.toscrape.com and saves the
results as CSV, JSON, and Excel.

Improvements over the original script:
  1. Auto-detects the last page instead of a hardcoded page count.
  2. Retries failed requests (with backoff) instead of giving up on a page.
  3. Per-book try/except, so one malformed listing doesn't lose the rest
     of the page's data.
  4. Rating converted to a numeric 1-5 value (still keeps the word too).
  5. Polite scraping: configurable delay between requests + a real
     requests.Session with connection pooling.
  6. Cross-platform "open file when done" (Windows/macOS/Linux), and it's
     optional (--open flag) instead of always firing.
  7. Optional deep scrape (--detailed) that visits each product page to
     pull UPC, category/genre, description, and review count -- useful
     when you need a richer, analysis-ready dataset rather than just the
     listing-page summary.
  8. CLI arguments so you can build custom datasets: page range, output
     folder, output filename, delay, etc.
  9. Proper logging (console + log file) instead of only print statements.
  10. Data validation / cleaning pass before saving (dedupe, type checks,
      empty-field check) and a small text report of what was found.

Usage:
    python scrape_books.py
    python scrape_books.py --pages 5 --delay 0.5 --detailed
    python scrape_books.py --start-page 3 --pages 4 --out-dir data --open
"""

import argparse
import json
import logging
import os
import platform
import re
import subprocess
import sys
import time
from datetime import datetime

import pandas as pd
import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# ==========================================
# Constants
# ==========================================

CATALOGUE_BASE = "https://books.toscrape.com/catalogue/"
LISTING_URL_TMPL = CATALOGUE_BASE + "page-{}.html"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/137.0 Safari/537.36"
    )
}

RATING_WORD_TO_NUM = {
    "One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5,
}


# ==========================================
# Logging setup
# ==========================================

def setup_logging(out_dir: str) -> logging.Logger:
    os.makedirs(out_dir, exist_ok=True)
    log_path = os.path.join(out_dir, "scraper.log")

    logger = logging.getLogger("books_scraper")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    fmt = logging.Formatter("%(asctime)s | %(levelname)-7s | %(message)s",
                             datefmt="%H:%M:%S")

    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(fmt)
    logger.addHandler(console)

    file_handler = logging.FileHandler(log_path, encoding="utf-8")
    file_handler.setFormatter(fmt)
    logger.addHandler(file_handler)

    return logger


# ==========================================
# Session with retries
# ==========================================

def build_session() -> requests.Session:
    session = requests.Session()
    retry_strategy = Retry(
        total=4,
        backoff_factor=0.7,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
    )
    adapter = HTTPAdapter(max_retries=retry_strategy)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    session.headers.update(HEADERS)
    return session


# ==========================================
# Page discovery
# ==========================================

def discover_last_page(session: requests.Session, logger: logging.Logger) -> int:
    """Find the actual last page number instead of assuming it."""
    try:
        resp = session.get(LISTING_URL_TMPL.format(1), timeout=10)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        pager = soup.find("li", class_="current")
        if pager:
            match = re.search(r"Page\s+\d+\s+of\s+(\d+)", pager.get_text(strip=True))
            if match:
                total = int(match.group(1))
                logger.info(f"Detected {total} total pages on the site.")
                return total
    except requests.exceptions.RequestException as e:
        logger.warning(f"Could not auto-detect page count ({e}); defaulting to 50.")
    return 50


# ==========================================
# Detail page enrichment (optional)
# ==========================================

def scrape_book_detail(session: requests.Session, url: str) -> dict:
    """Visit a single product page for extra fields."""
    extra = {"UPC": None, "Category": None, "Description": None, "Reviews": None}
    try:
        resp = session.get(url, timeout=10)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        table = soup.find("table", class_="table table-striped")
        if table:
            rows = {row.th.get_text(strip=True): row.td.get_text(strip=True)
                    for row in table.find_all("tr")}
            extra["UPC"] = rows.get("UPC")
            extra["Reviews"] = rows.get("Number of reviews")

        breadcrumb = soup.find("ul", class_="breadcrumb")
        if breadcrumb:
            crumbs = [a.get_text(strip=True) for a in breadcrumb.find_all("a")]
            if len(crumbs) >= 3:
                extra["Category"] = crumbs[2]

        desc_header = soup.find("div", id="product_description")
        if desc_header:
            desc_p = desc_header.find_next_sibling("p")
            if desc_p:
                extra["Description"] = desc_p.get_text(strip=True)

    except requests.exceptions.RequestException:
        pass  # keep the None defaults; listing-page data is still saved

    return extra


# ==========================================
# Core scrape
# ==========================================

def scrape_books(start_page: int, num_pages: int, delay: float,
                  detailed: bool, session: requests.Session,
                  logger: logging.Logger) -> list:
    books_data = []
    end_page = start_page + num_pages - 1

    for page in range(start_page, end_page + 1):
        url = LISTING_URL_TMPL.format(page)
        logger.info(f"Scraping page {page} ({url})")

        try:
            response = session.get(url, timeout=10)
            response.encoding = "utf-8"
            response.raise_for_status()
        except requests.exceptions.RequestException as e:
            logger.error(f"Page {page} failed after retries: {e}")
            continue

        soup = BeautifulSoup(response.text, "html.parser")
        books = soup.find_all("article", class_="product_pod")

        if not books:
            logger.info(f"No books found on page {page}; stopping.")
            break

        for book in books:
            try:
                title = book.h3.a["title"]

                price_text = book.find("p", class_="price_color").get_text(strip=True)
                price_match = re.search(r"[\d.]+", price_text)
                price = float(price_match.group()) if price_match else None

                rating_word = book.find("p", class_="star-rating")["class"][1]
                rating_num = RATING_WORD_TO_NUM.get(rating_word)

                availability = book.find(
                    "p", class_="instock availability"
                ).get_text(strip=True)

                product_link = CATALOGUE_BASE + book.h3.a["href"].replace("../", "")
                image_link = "https://books.toscrape.com/" + book.img["src"].replace("../", "")

                record = {
                    "Title": title,
                    "Price (£)": price,
                    "Rating (word)": rating_word,
                    "Rating (1-5)": rating_num,
                    "Availability": availability,
                    "Product Link": product_link,
                    "Image Link": image_link,
                }

                if detailed:
                    record.update(scrape_book_detail(session, product_link))
                    time.sleep(delay)  # be polite on the extra request too

                books_data.append(record)

            except (AttributeError, TypeError, KeyError) as e:
                logger.warning(f"Skipped a malformed book entry on page {page}: {e}")
                continue

        time.sleep(delay)

    return books_data


# ==========================================
# Save + report
# ==========================================

def clean_and_validate(books_data: list, logger: logging.Logger) -> pd.DataFrame:
    df = pd.DataFrame(books_data)

    before = len(df)
    df.drop_duplicates(subset=["Product Link"], inplace=True)
    df.reset_index(drop=True, inplace=True)
    removed = before - len(df)
    if removed:
        logger.info(f"Removed {removed} duplicate rows.")

    missing_price = df["Price (£)"].isna().sum()
    missing_rating = df["Rating (1-5)"].isna().sum()
    if missing_price or missing_rating:
        logger.warning(
            f"Data quality check: {missing_price} rows missing price, "
            f"{missing_rating} rows missing rating."
        )

    return df


def save_outputs(df: pd.DataFrame, out_dir: str, basename: str,
                  logger: logging.Logger) -> dict:
    os.makedirs(out_dir, exist_ok=True)
    paths = {
        "csv": os.path.join(out_dir, f"{basename}.csv"),
        "json": os.path.join(out_dir, f"{basename}.json"),
        "xlsx": os.path.join(out_dir, f"{basename}.xlsx"),
    }

    df.to_csv(paths["csv"], index=False)
    df.to_json(paths["json"], orient="records", indent=2, force_ascii=False)

    try:
        df.to_excel(paths["xlsx"], index=False)
    except ImportError:
        logger.warning("openpyxl not installed; skipping Excel export. "
                        "Install with: pip install openpyxl")
        del paths["xlsx"]

    return paths


def open_file_cross_platform(path: str, logger: logging.Logger):
    try:
        system = platform.system()
        if system == "Windows":
            os.startfile(path)  # type: ignore[attr-defined]
        elif system == "Darwin":
            subprocess.run(["open", path], check=False)
        else:
            subprocess.run(["xdg-open", path], check=False)
    except Exception as e:
        logger.warning(f"Could not open {path}: {e}")


def print_summary(df: pd.DataFrame, elapsed: float, paths: dict, logger: logging.Logger):
    logger.info("=" * 60)
    logger.info("SCRAPING COMPLETE")
    logger.info("=" * 60)
    logger.info(f"Total books scraped : {len(df)}")
    if not df.empty:
        logger.info(f"Average price       : £{df['Price (£)'].mean():.2f}")
        logger.info(f"Highest price       : £{df['Price (£)'].max():.2f}")
        logger.info(f"Lowest price        : £{df['Price (£)'].min():.2f}")
        logger.info("Books by rating:\n" + df["Rating (1-5)"].value_counts().sort_index().to_string())
    logger.info(f"Execution time      : {elapsed:.2f} seconds")
    logger.info("Files saved:")
    for kind, path in paths.items():
        logger.info(f"  [{kind.upper()}] {path}")


# ==========================================
# CLI
# ==========================================

def parse_args():
    parser = argparse.ArgumentParser(description="Scrape books.toscrape.com into a clean dataset.")
    parser.add_argument("--start-page", type=int, default=1, help="First page to scrape (default: 1)")
    parser.add_argument("--pages", type=int, default=None,
                         help="Number of pages to scrape. Default: all pages found on the site.")
    parser.add_argument("--delay", type=float, default=0.3,
                         help="Delay in seconds between requests (default: 0.3)")
    parser.add_argument("--detailed", action="store_true",
                         help="Also visit each product page for UPC, category, description, review count")
    parser.add_argument("--out-dir", type=str, default="output", help="Output folder (default: ./output)")
    parser.add_argument("--basename", type=str, default=None,
                         help="Base filename for outputs (default: books_dataset_<timestamp>)")
    parser.add_argument("--open", action="store_true", help="Open the CSV/Excel files when done")
    return parser.parse_args()


def main():
    args = parse_args()
    logger = setup_logging(args.out_dir)

    print("=" * 60)
    print("         BOOKS TO SCRAPE WEB SCRAPER")
    print("=" * 60)

    session = build_session()
    start_time = time.time()

    total_available = discover_last_page(session, logger)
    num_pages = args.pages if args.pages is not None else total_available

    if args.start_page + num_pages - 1 > total_available:
        num_pages = max(1, total_available - args.start_page + 1)
        logger.info(f"Adjusted page count to stay within site limit: {num_pages} pages.")

    books_data = scrape_books(
        start_page=args.start_page,
        num_pages=num_pages,
        delay=args.delay,
        detailed=args.detailed,
        session=session,
        logger=logger,
    )

    if not books_data:
        logger.error("No data scraped. Exiting without writing files.")
        return

    df = clean_and_validate(books_data, logger)

    basename = args.basename or f"books_dataset_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    paths = save_outputs(df, args.out_dir, basename, logger)

    elapsed = time.time() - start_time
    print_summary(df, elapsed, paths, logger)

    if args.open:
        for kind in ("csv", "xlsx"):
            if kind in paths:
                open_file_cross_platform(paths[kind], logger)

    logger.info("Program finished successfully.")


if __name__ == "__main__":
    main()