# -*- coding: utf-8 -*-
"""
Ittefaq (ittefaq.com.bd) archive scraper using requests + BeautifulSoup
Same CMS (Witter v-4.0) as Dhaka Tribune, so tries the same AJAX load-more pattern.

Install:
    pip install requests beautifulsoup4

Run:
    python ittefaq_scraper.py
"""

import re
import time
import csv
from datetime import date, timedelta
from urllib.parse import urlparse
import requests
from bs4 import BeautifulSoup

# ---- Configuration ----
START_DATE = date(2026, 7, 1)
END_DATE = date(2026, 7, 1)      # inclusive; change for multi-day range

OUTPUT_CSV = "ittefaq_archive.csv"
DELAY_SECONDS = 1.0
MAX_PAGES = 30

BASE_URL = "https://www.ittefaq.com.bd/archive"
AJAX_URL = "https://www.ittefaq.com.bd/api/theme_engine/get_ajax_contents"

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "X-Requested-With": "XMLHttpRequest",
}

# article urls look like: https://www.ittefaq.com.bd/796416/<slug>
ARTICLE_RE = re.compile(r"^https://www\.ittefaq\.com\.bd/\d{5,}/")


def extract_category(url):
    path = urlparse(url).path
    parts = [p for p in path.split("/") if p]
    return parts[0] if parts else "Unknown"


def parse_articles_from_html(html_fragment, target_date, seen_links):
    soup = BeautifulSoup(html_fragment, "html.parser")
    articles = []

    for h2 in soup.find_all("h2"):
        a_tag = h2.find("a", href=True)
        if not a_tag:
            continue

        href = a_tag["href"].strip()
        title = a_tag.get_text(strip=True)

        if href.startswith("//"):
            href = "https:" + href
        elif href.startswith("/"):
            href = "https://www.ittefaq.com.bd" + href

        if not title or len(title) < 5:
            continue
        if not ARTICLE_RE.match(href):
            continue
        if href in seen_links:
            continue

        seen_links.add(href)
        articles.append({
            "date": target_date.isoformat(),
            "category": extract_category(href),
            "title": title,
            "link": href,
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

    # 1) initial batch from the main page
    day_articles.extend(parse_articles_from_html(html, target_date, seen_links))
    print(f"    initial batch: {len(day_articles)}")

    # 2) find widget id, e.g. "ajax_load_more_600_btn"
    m = re.search(r'ajax_load_more_(\d+)_btn', html)
    if not m:
        print("    [i] load-more widget id not found -- only initial batch available.")
        return day_articles

    widget_id = m.group(1)

    m2 = re.search(rf'number_of_items_{widget_id}\s*=\s*(\d+)', html)
    page_size = int(m2.group(1)) if m2 else 20

    start = page_size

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
            break

        new_articles = parse_articles_from_html(html_chunk, target_date, seen_links)
        if not new_articles:
            break

        day_articles.extend(new_articles)
        print(f"    page {page_num+1}: +{len(new_articles)} (total {len(day_articles)})")
        start += page_size

        if data.get("finished"):
            break

        time.sleep(0.5)

    return day_articles


def daterange(start, end):
    for n in range((end - start).days + 1):
        yield start + timedelta(days=n)


def main():
    all_articles = []

    for d in daterange(START_DATE, END_DATE):
        print(f"Scraping {d} ...")
        day_articles = scrape_one_day(d)
        print(f"  -> {len(day_articles)} headlines found for {d}")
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