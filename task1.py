import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import re
import os

# ==========================================
# Configuration
# ==========================================

BASE_URL = "https://books.toscrape.com/catalogue/page-{}.html"
TOTAL_PAGES = 10

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/137.0 Safari/537.36"
    )
}

# ==========================================
# Start Timer
# ==========================================

start_time = time.time()

print("=" * 60)
print("         BOOKS TO SCRAPE WEB SCRAPER")
print("=" * 60)

books_data = []

session = requests.Session()

# ==========================================
# Scrape Pages
# ==========================================

for page in range(1, TOTAL_PAGES + 1):

    print(f"Scraping Page {page}/{TOTAL_PAGES}...")

    url = BASE_URL.format(page)

    try:
        response = session.get(url, headers=HEADERS, timeout=10)
        response.encoding = "utf-8"
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        books = soup.find_all("article", class_="product_pod")

        for book in books:

            # Book Title
            title = book.h3.a["title"]

            # Price
            price_text = book.find(
                "p",
                class_="price_color"
            ).get_text(strip=True)

            price = float(re.search(r"\d+\.\d+", price_text).group())

            # Rating
            rating = book.find(
                "p",
                class_="star-rating"
            )["class"][1]

            # Availability
            availability = book.find(
                "p",
                class_="instock availability"
            ).get_text(strip=True)

            # Product Link
            product_link = (
                "https://books.toscrape.com/catalogue/"
                + book.h3.a["href"].replace("../", "")
            )

            # Image Link
            image_link = (
                "https://books.toscrape.com/"
                + book.img["src"].replace("../", "")
            )

            books_data.append({
                "Title": title,
                "Price (£)": price,
                "Rating": rating,
                "Availability": availability,
                "Product Link": product_link,
                "Image Link": image_link
            })

    except requests.exceptions.RequestException as e:
        print(f"Error on Page {page}: {e}")

# ==========================================
# Create DataFrame
# ==========================================

df = pd.DataFrame(books_data)

# Remove duplicates
df.drop_duplicates(inplace=True)

# ==========================================
# Save Files
# ==========================================

csv_file = "books_dataset.csv"
excel_file = "books_dataset.xlsx"

df.to_csv(csv_file, index=False)

try:
    df.to_excel(excel_file, index=False)
    excel_created = True
except ImportError:
    excel_created = False
    print("\nopenpyxl is not installed.")
    print("Install it using:")
    print("pip install openpyxl")

# ==========================================
# Summary
# ==========================================

print("\n" + "=" * 60)
print("SCRAPING COMPLETED")
print("=" * 60)

print(f"Total Books Scraped : {len(df)}")
print(f"Average Price       : £{df['Price (£)'].mean():.2f}")
print(f"Highest Price       : £{df['Price (£)'].max():.2f}")
print(f"Lowest Price        : £{df['Price (£)'].min():.2f}")

print("\nBooks by Rating")
print(df["Rating"].value_counts())

execution_time = time.time() - start_time

print(f"\nExecution Time : {execution_time:.2f} seconds")

print("\nFiles Saved Successfully")
print(csv_file)

if excel_created:
    print(excel_file)

# ==========================================
# Automatically Open Files (Windows)
# ==========================================

print("\nOpening files...")

try:
    os.startfile(csv_file)
except Exception as e:
    print("Could not open CSV:", e)

if excel_created:
    try:
        os.startfile(excel_file)
    except Exception as e:
        print("Could not open Excel:", e)

print("\nProgram Finished Successfully.")