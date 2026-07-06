"""
Kalerkantho (kalerkantho.com) - Date RANGE scraper
Nirdisto start_date theke end_date porjonto protidin er archive page theke
shob headline + category + link ber kore CSV te save kore.

*** IMPORTANT ***
Ei site Cloudflare bot-protection (JS challenge) use kore, tai plain
`requests` diye 403 Forbidden ashe. Ei script `cloudscraper` library use
kore, jeta Cloudflare er common JS challenge solve korte pare.

Install dependencies first:
    pip install cloudscraper beautifulsoup4

Usage:
    python kalerkantho_range_scraper.py
"""

import re
import time
import csv
import cloudscraper
from datetime import date, timedelta
from bs4 import BeautifulSoup

# ---- Configuration ----
START_DATE = date(2026, 7, 1)
END_DATE = date(2026, 7, 1)     # inclusive

OUTPUT_CSV = "kalerkantho_news_range.csv"
DELAY_SECONDS = 2.0

BASE_URL = "https://www.kalerkantho.com/archive"

# cloudscraper automatically handles Cloudflare's JS challenge & sets cookies
scraper = cloudscraper.create_scraper(
    browser={
        "browser": "chrome",
        "platform": "windows",
        "mobile": False,
    }
)

# Matches links like:
#   https://www.kalerkantho.com/feature/first-page/2026/07/01/1705210
ARTICLE_LINK_RE = re.compile(r"/feature/([a-zA-Z\-]+)/(\d{4})/(\d{2})/(\d{2})/(\d+)")


def scrape_one_day(target_date):
    date_str = target_date.strftime("%Y-%m-%d")
    url = f"{BASE_URL}/{date_str}"

    try:
        response = scraper.get(url, timeout=20)
        response.raise_for_status()
    except Exception as e:
        print(f"  [ERROR] {target_date}: {e}")
        return []

    soup = BeautifulSoup(response.text, "html.parser")

    day_articles = []
    seen_links = set()

    for a_tag in soup.find_all("a", href=True):
        href = a_tag["href"]
        title = a_tag.get_text(strip=True)

        m = ARTICLE_LINK_RE.search(href)
        if not m:
            continue  # not an article link (nav, category link, etc.)

        if not title or len(title) < 3:
            continue

        if href.startswith("http"):
            full_link = href
        else:
            full_link = "https://www.kalerkantho.com" + href

        if full_link in seen_links:
            continue
        seen_links.add(full_link)

        category_slug = m.group(1)
        category = category_slug.replace("-", " ").title()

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
