"""
Simple scraper: TBS News (tbsnews.net) archive page theke news headline + link ber kora.

Install dependencies first:
    pip install requests beautifulsoup4

Usage:
    python tbs_archive_scraper.py
"""

import requests
from bs4 import BeautifulSoup

# ---- Configuration ----
YEAR = 2026
MONTH = 1
DAY = 7

url = f"https://www.tbsnews.net/archive/{YEAR}/{MONTH:02d}/{DAY:02d}"

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
}

response = requests.get(url, headers=headers, timeout=15)
response.raise_for_status()

soup = BeautifulSoup(response.text, "html.parser")

# Most TBS article cards are wrapped in <a> tags that link to article pages.
# We filter links that look like real articles (not tags/authors/etc).
articles = []
seen_links = set()

for a_tag in soup.find_all("a", href=True):
    href = a_tag["href"]
    title = a_tag.get_text(strip=True)

    if not title or len(title) < 15:
        continue  # skip empty / very short text (likely not a headline)

    # Normalize relative URLs
    if href.startswith("/"):
        full_link = "https://www.tbsnews.net" + href
    elif href.startswith("http"):
        full_link = href
    else:
        continue

    if full_link in seen_links:
        continue
    seen_links.add(full_link)

    articles.append({
        "title": title,
        "link": full_link
    })

print(f"Total headlines found: {len(articles)}\n")

for i, art in enumerate(articles, start=1):
    print(f"{i}. {art['title']}")
    print(f"   {art['link']}\n")
