"""
The Financial Express (today.thefinancialexpress.com.bd) - Date RANGE scraper
Nirdisto start_date theke end_date porjonto protidin er ekta CSV file e
shob headline + link save kore.

IMPORTANT: Eii site er date format holo MM-DD-YYYY
    Example: date=01-07-2026  ->  1 July 2026 (NOT January 7!)

Install dependencies first:
    pip install requests beautifulsoup4

Usage:
    python fe_range_scraper.py
"""

import re
import time
import csv
import requests
from datetime import date, timedelta
from urllib.parse import urlparse
from bs4 import BeautifulSoup

# ---- Configuration ----
START_DATE = date(2026, 1, 1)
END_DATE = date(2026, 1, 7)     # inclusive

OUTPUT_CSV = "fe_news_range.csv"
DELAY_SECONDS = 1.5

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
}

BASE_URL = "https://today.thefinancialexpress.com.bd/public/"


def extract_category(url):
    """Category = first path segment after /public/, e.g.
    /public/first-page/...       -> First Page
    /public/politics-policies/...-> Politics Policies
    /public/stock-corporate/...  -> Stock Corporate
    """
    path = urlparse(url).path  # e.g. /public/first-page/slug-12345
    parts = [p for p in path.split("/") if p]
    if len(parts) < 2 or parts[0] != "public":
        return "Unknown"
    return parts[1].replace("-", " ").title()


def clean_title(raw_text):
    """
    Kichu link e title + summary ekshathe joda thake (no space in between),
    jemon: 'New BB chief too chooses monetary contractionBangladesh Bank continues...'
    Ei function ta try kore title ar summary alada korte, lowercase->Uppercase
    boundary dhore.
    """
    parts = re.split(r'(?<=[a-z0-9\)\%])(?=[A-Z])', raw_text, maxsplit=1)
    return parts[0].strip()


def scrape_one_day(target_date):
    date_str = target_date.strftime("%m-%d-%Y")   # MM-DD-YYYY format
    url = f"{BASE_URL}?date={date_str}"

    try:
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"  [ERROR] {target_date}: {e}")
        return []

    soup = BeautifulSoup(response.text, "html.parser")

    day_articles = []
    seen_links = set()

    for a_tag in soup.find_all("a", href=True):
        href = a_tag["href"]
        raw_text = a_tag.get_text(strip=True)

        if not raw_text or len(raw_text) < 15:
            continue

        # Only keep links that look like real article URLs:
        # they end with a long numeric ID, e.g. .../some-slug-1782843035
        if not re.search(r'-\d{6,}$', href):
            continue

        if href.startswith("/"):
            full_link = "https://today.thefinancialexpress.com.bd" + href
        elif href.startswith("http"):
            full_link = href
        else:
            continue

        if full_link in seen_links:
            continue
        seen_links.add(full_link)

        title = clean_title(raw_text)
        category = extract_category(full_link)

        day_articles.append({
            "date": target_date.isoformat(),
            "category": category,
            "title": title,
            "link": full_link,
        })

    return day_articles


def daterange(start, end):
    for n in range((end - start).days + 1):
        yield start + timedelta(days=n)


def main():
    all_articles = []

    for d in daterange(START_DATE, END_DATE):
        print(f"Scraping {d} ...")
        day_articles = scrape_one_day(d)
        print(f"  -> {len(day_articles)} headlines found")
        all_articles.extend(day_articles)
        time.sleep(DELAY_SECONDS)

    print(f"\nTotal headlines collected: {len(all_articles)}")

    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=["date", "category", "title", "link"])
        writer.writeheader()
        writer.writerows(all_articles)

    print(f"Saved to: {OUTPUT_CSV}")


if __name__ == "__main__":
    main()
