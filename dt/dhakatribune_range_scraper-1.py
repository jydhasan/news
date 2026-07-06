"""
Dhaka Tribune (dhakatribune.com) - Date RANGE scraper
Nirdisto start_date theke end_date porjonto protidin er archive page theke
headline + link ber kore CSV file e save kore.

*** IMPORTANT LIMITATION ***
Dhaka Tribune er archive page "infinite scroll" die kaj kore -- prothome
shudhu ~16 ta headline server theke ashe, baki gulo scroll korle JavaScript
die load hoy. Ei script shudhu shei prothom ~16 ta (initial server-rendered)
headline dhorte parbe, protidin er SHOB news na. Jodi full day er shob
news lagey, tahole Selenium/Playwright die actual browser scroll simulate
korte hobe (onek beshi complex).

Install dependencies first:
    pip install requests beautifulsoup4

Usage:
    python dhakatribune_range_scraper.py
"""

import time
import csv
import requests
from datetime import date, timedelta
from urllib.parse import urlparse
from bs4 import BeautifulSoup

# ---- Configuration ----
START_DATE = date(2026, 7, 1)
END_DATE = date(2026, 7, 1)     # inclusive

OUTPUT_CSV = "dhakatribune_news_range.csv"
DELAY_SECONDS = 1.5

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
}

BASE_URL = "https://www.dhakatribune.com/archive"


def extract_category(url):
    """Category = first path segment, e.g.
    /bangladesh/foreign-affairs/...  -> Bangladesh
    /business/banks/...              -> Business
    """
    path = urlparse(url).path
    parts = [p for p in path.split("/") if p]
    if not parts:
        return "Unknown"
    return parts[0].replace("-", " ").title()


def scrape_one_day(target_date):
    date_str = target_date.strftime("%Y-%m-%d")   # YYYY-MM-DD format
    url = f"{BASE_URL}/{date_str}"

    try:
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"  [ERROR] {target_date}: {e}")
        return []

    soup = BeautifulSoup(response.text, "html.parser")

    day_articles = []
    seen_links = set()

    # Article headlines on this site are wrapped in <h2> tags containing an <a>
    for h2 in soup.find_all("h2"):
        a_tag = h2.find("a", href=True)
        if not a_tag:
            continue

        href = a_tag["href"]
        title = a_tag.get_text(strip=True)

        if not title or len(title) < 10:
            continue

        if href.startswith("//"):
            full_link = "https:" + href
        elif href.startswith("http"):
            full_link = href
        elif href.startswith("/"):
            full_link = "https://www.dhakatribune.com" + href
        else:
            continue

        if full_link in seen_links:
            continue
        seen_links.add(full_link)

        day_articles.append({
            "date": target_date.isoformat(),
            "category": extract_category(full_link),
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
        print(f"  -> {len(day_articles)} headlines found (initial load only)")
        all_articles.extend(day_articles)
        time.sleep(DELAY_SECONDS)

    print(f"\nTotal headlines collected: {len(all_articles)}")

    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=["date", "category", "title", "link"])
        writer.writeheader()
        writer.writerows(all_articles)

    print(f"Saved to: {OUTPUT_CSV}")
    print("\nNOTE: This only captures the initial ~16 headlines per day that")
    print("load without scrolling. Full-day coverage needs a browser-based")
    print("scraper (Selenium/Playwright) since the rest loads via JS scroll.")


if __name__ == "__main__":
    main()
