"""
TBS News (tbsnews.net) - Date RANGE scraper
Nirdisto start_date theke end_date porjonto protidin er archive page theke
shob headline + category + link ber kore ekta CSV file e save kore.

Install dependencies first:
    pip install requests beautifulsoup4

Usage:
    python tbs_range_scraper.py
"""

import requests
import time
import csv
from datetime import date, timedelta
from urllib.parse import urlparse
from bs4 import BeautifulSoup

# ---- Configuration ----
START_DATE = date(2026, 1, 1)
END_DATE = date(2026, 1, 7)     # inclusive

OUTPUT_CSV = "tbs_news_range.csv"

DELAY_SECONDS = 1.5   # server ke overload na kortey protibar request er majhe wait

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
}

IGNORE_SEGMENTS = {"archive", "tags", "author", "cdn-cgi", "search"}


def extract_category(path: str):
    parts = [p for p in path.split("/") if p]
    if not parts:
        return None, None
    main = parts[0]
    if main in IGNORE_SEGMENTS:
        return None, None
    sub = None
    if len(parts) >= 3:
        candidate = parts[1]
        if not any(ch.isdigit() for ch in candidate) and len(candidate) <= 20:
            sub = candidate
    return main, sub


def scrape_one_day(target_date):
    url = f"https://www.tbsnews.net/archive/{target_date.year}/{target_date.month:02d}/{target_date.day:02d}"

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
        title = a_tag.get_text(strip=True)

        if not title or len(title) < 15:
            continue

        if href.startswith("/"):
            full_link = "https://www.tbsnews.net" + href
        elif href.startswith("http"):
            full_link = href
        else:
            continue

        if full_link in seen_links or "cdn-cgi" in full_link:
            continue
        seen_links.add(full_link)

        path = urlparse(full_link).path
        main_cat, sub_cat = extract_category(path)
        if main_cat is None:
            continue

        category_display = main_cat.replace("-", " ").title()
        if sub_cat:
            category_display += " / " + sub_cat.replace("-", " ").title()

        day_articles.append({
            "date": target_date.isoformat(),
            "category": category_display,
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
        time.sleep(DELAY_SECONDS)   # be polite to the server

    print(f"\nTotal headlines collected: {len(all_articles)}")

    # Save to CSV
    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=["date", "category", "title", "link"])
        writer.writeheader()
        writer.writerows(all_articles)

    print(f"Saved to: {OUTPUT_CSV}")


if __name__ == "__main__":
    main()
