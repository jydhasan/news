"""
Dhaka Tribune (dhakatribune.com) - FULL DAY scraper using the site's own AJAX API
(no browser/Playwright needed -- much faster!)

Ei script prothome archive page theke initial ~16 ta headline + widget id ber kore,
tarpor sorasori Dhaka Tribune er internal AJAX API
(https://www.dhakatribune.com/api/theme_engine/get_ajax_contents) call kore
baki shob headline load kore, jotokhon na server bole "finished".

Install dependencies first:
    pip install requests beautifulsoup4

Usage:
    python dhakatribune_api_scraper.py
"""

import re
import time
import csv
import requests
from datetime import date, timedelta
from urllib.parse import urlparse
from bs4 import BeautifulSoup

# ---- Configuration ----
START_DATE = date(2026, 7, 1)
END_DATE = date(2026, 7, 1)     # inclusive

OUTPUT_CSV = "dhakatribune_full_range.csv"
DELAY_SECONDS = 1.0
MAX_PAGES = 30   # safety limit per day (30 x 16 = 480 headlines max per day)

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "X-Requested-With": "XMLHttpRequest",
}

BASE_URL = "https://www.dhakatribune.com/archive"
AJAX_URL = "https://www.dhakatribune.com/api/theme_engine/get_ajax_contents"


def extract_category(url):
    path = urlparse(url).path
    parts = [p for p in path.split("/") if p]
    if not parts:
        return "Unknown"
    return parts[0].replace("-", " ").title()


def parse_articles_from_html(html_fragment, target_date, seen_links):
    """Parse a chunk of HTML (either the full page or an AJAX fragment)
    and return a list of article dicts, skipping already-seen links."""
    soup = BeautifulSoup(html_fragment, "html.parser")
    articles = []

    for h2 in soup.find_all("h2", class_="title"):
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

        articles.append({
            "date": target_date.isoformat(),
            "category": extract_category(full_link),
            "title": title,
            "link": full_link,
        })

    return articles


def scrape_one_day(target_date):
    date_str = target_date.strftime("%Y-%m-%d")
    url = f"{BASE_URL}/{date_str}"

    resp = requests.get(url, headers=headers, timeout=15)
    resp.raise_for_status()
    html = resp.text

    seen_links = set()
    day_articles = []

    # 1) Parse the initial ~16 headlines from the main page
    day_articles.extend(parse_articles_from_html(html, target_date, seen_links))

    # 2) Find the widget id (e.g. "ajax_load_more_600_btn" -> widget id = 600)
    m = re.search(r'ajax_load_more_(\d+)_btn', html)
    if not m:
        print("    Could not find widget id -- only initial batch available.")
        return day_articles

    widget_id = m.group(1)

    # 3) Find how many items load per page (e.g. "number_of_items_600 = 16")
    m2 = re.search(rf'number_of_items_{widget_id}\s*=\s*(\d+)', html)
    page_size = int(m2.group(1)) if m2 else 16

    start = page_size  # we already have the first batch

    for page_num in range(MAX_PAGES):
        params = {
            "widget": widget_id,
            "start": start,
            "count": page_size,
            "page_id": 0,
            "subpage_id": 0,
            "author": 0,
            "tags": "",
            "archive_time": date_str,
            "filter": "",
        }

        try:
            ajax_resp = requests.get(AJAX_URL, params=params, headers=headers, timeout=15)
            ajax_resp.raise_for_status()
            data = ajax_resp.json()
        except Exception as e:
            print(f"    [AJAX ERROR] {e}")
            break

        html_chunk = data.get("html")
        if not html_chunk:
            break  # no more content

        new_articles = parse_articles_from_html(html_chunk, target_date, seen_links)
        if not new_articles:
            break

        day_articles.extend(new_articles)
        start += page_size

        if data.get("finished"):
            break

        time.sleep(0.5)  # be polite between AJAX calls

    return day_articles


def daterange(start, end):
    for n in range((end - start).days + 1):
        yield start + timedelta(days=n)


def main():
    all_articles = []

    for d in daterange(START_DATE, END_DATE):
        print(f"Scraping {d} ...")
        day_articles = scrape_one_day(d)
        print(f"  -> {len(day_articles)} headlines found (full day via API)")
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
