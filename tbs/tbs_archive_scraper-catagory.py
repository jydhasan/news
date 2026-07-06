"""
Simple scraper: TBS News (tbsnews.net) archive page theke news headline + category + link ber kora.

Category URL theke ber kora hocche (URL path-er first 1-2 segment), karon
tbsnews.net er URL structure e category already ache. Jemon:
    /economy/stocks/...        -> Economy / Stocks
    /bangladesh/politics/...   -> Bangladesh / Politics
    /sports/cricket/...        -> Sports / Cricket
    /world/south-asia/...      -> World / South Asia
    /splash/...                -> Splash
    /videos/tbs-today/...      -> Videos / Tbs Today

Install dependencies first:
    pip install requests beautifulsoup4

Usage:
    python tbs_archive_scraper.py
"""

import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse

# ---- Configuration ----
YEAR = 2026
MONTH = 1
DAY = 7

# Set to None to see ALL categories, or set to a category name to filter
# (matches against the first path segment, e.g. "economy", "bangladesh", "sports", "world", "splash")
FILTER_CATEGORY = "economy"   # e.g. "economy"
# FILTER_CATEGORY = None   # e.g. "economy"

url = f"https://www.tbsnews.net/archive/{YEAR}/{MONTH:02d}/{DAY:02d}"

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
}

response = requests.get(url, headers=headers, timeout=15)
response.raise_for_status()

soup = BeautifulSoup(response.text, "html.parser")

# Segments that are NOT real news categories -- skip these
IGNORE_SEGMENTS = {"archive", "tags", "author", "cdn-cgi", "search"}


def extract_category(path: str):
    """Return (main_category, sub_category) from a URL path like /economy/stocks/slug-123."""
    parts = [p for p in path.split("/") if p]
    if not parts:
        return None, None

    main = parts[0]
    if main in IGNORE_SEGMENTS:
        return None, None

    sub = None
    if len(parts) >= 3:
        # second segment is a sub-category only if it looks like a short
        # category slug (no digits, not too long) rather than an article slug
        candidate = parts[1]
        if not any(ch.isdigit() for ch in candidate) and len(candidate) <= 20:
            sub = candidate

    return main, sub


articles = []
seen_links = set()

for a_tag in soup.find_all("a", href=True):
    href = a_tag["href"]
    title = a_tag.get_text(strip=True)

    if not title or len(title) < 15:
        continue  # skip empty / very short text (likely not a headline)

    if href.startswith("/"):
        full_link = "https://www.tbsnews.net" + href
    elif href.startswith("http"):
        full_link = href
    else:
        continue

    if full_link in seen_links:
        continue
    seen_links.add(full_link)

    if "cdn-cgi" in full_link:  # skip cloudflare email-protection links
        continue

    path = urlparse(full_link).path
    main_cat, sub_cat = extract_category(path)

    if main_cat is None:
        continue  # skip non-article links (archive nav, tags, etc.)

    category_display = main_cat.replace("-", " ").title()
    if sub_cat:
        category_display += " / " + sub_cat.replace("-", " ").title()

    articles.append({
        "title": title,
        "link": full_link,
        "category": category_display,
        "main_category": main_cat
    })

# Apply category filter if set
if FILTER_CATEGORY:
    articles = [a for a in articles if a["main_category"].lower() == FILTER_CATEGORY.lower()]

print(f"Total headlines found: {len(articles)}\n")

for i, art in enumerate(articles, start=1):
    print(f"{i}. [{art['category']}] {art['title']}")
    print(f"   {art['link']}\n")
