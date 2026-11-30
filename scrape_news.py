"""
News scraper: collect the headline, date and link of the latest articles from a
public news website, remove duplicates and save them to a CSV file.
Optionally send the new rows to a Google Sheet through an Apps Script web app.

Usage:
    python scrape_news.py                          # default feed, writes news.csv
    python scrape_news.py --limit 20               # only the 20 latest articles
    python scrape_news.py --sheet-url <web app URL>   # also add the rows to the Sheet
    python scrape_news.py --mode html --url <page>    # scrape a normal HTML page instead

Needs: pip install requests beautifulsoup4 lxml
"""

import argparse
import csv
import sys
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit

import requests
from bs4 import BeautifulSoup

# Default source: BBC Entertainment & Arts RSS feed (public, structured, meant to be read by programs).
FEED_URL = "https://feeds.bbci.co.uk/news/entertainment_and_arts/rss.xml"
OUTPUT_CSV = "news.csv"
FIELDS = ["headline", "date", "link"]
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; NewsScraper/1.0; learning project)"}


def fetch(url):
    """Download a page. Raises an error for 4xx/5xx so problems are not hidden."""
    response = requests.get(url, headers=HEADERS, timeout=20)
    response.raise_for_status()
    return response.text


def clean_link(url):
    """Remove tracking parts (?at_medium=RSS...) so the same article is not stored twice."""
    parts = urlsplit(url.strip())
    return urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))


def to_iso(date_text):
    """Turn 'Mon, 30 Nov 2026 10:00:00 GMT' (or an ISO date) into ISO format. Keep the text if unknown."""
    if not date_text:
        return ""
    try:
        return parsedate_to_datetime(date_text).isoformat(timespec="seconds")
    except (TypeError, ValueError):
        return date_text.strip()


def parse_rss(xml_text, limit):
    """Read RSS (<item>) or Atom (<entry>) and return a list of dicts."""
    soup = BeautifulSoup(xml_text, "xml")
    rows = []
    for item in soup.find_all(["item", "entry"]):
        title = item.find("title")
        link = item.find("link")
        date = item.find(["pubDate", "published", "updated"])
        if not title or not link:
            continue
        href = link.get("href") or link.get_text(strip=True)
        if not href:
            continue
        rows.append({
            "headline": " ".join(title.get_text().split()),
            "date": to_iso(date.get_text() if date else ""),
            "link": clean_link(href),
        })
        if len(rows) >= limit:
            break
    return rows


def parse_html(html, base_url, limit):
    """Fallback for sites without a feed: read <article> blocks (headline link + <time> tag)."""
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for article in soup.find_all("article"):
        heading = article.find(["h1", "h2", "h3"])
        anchor = (heading.find("a", href=True) if heading else None) or article.find("a", href=True)
        if not anchor:
            continue
        time_tag = article.find("time")
        date_text = ""
        if time_tag:
            date_text = time_tag.get("datetime") or time_tag.get_text(strip=True)
        text = heading.get_text() if heading else anchor.get_text()
        rows.append({
            "headline": " ".join(text.split()),
            "date": to_iso(date_text),
            "link": clean_link(urljoin(base_url, anchor["href"])),
        })
        if len(rows) >= limit:
            break
    return rows


def load_existing_links(path):
    """Links already saved in the CSV, so running the script again never adds duplicates."""
    if not Path(path).exists():
        return set()
    with open(path, newline="", encoding="utf-8") as f:
        return {row["link"] for row in csv.DictReader(f)}


def remove_duplicates(rows, seen_links):
    """Keep only rows whose link has not been seen (also removes duplicates inside the new rows)."""
    unique = []
    for row in rows:
        if row["link"] in seen_links:
            continue
        seen_links.add(row["link"])
        unique.append(row)
    return unique


def append_to_csv(path, rows):
    """Append rows to the CSV and write the header only for a new file."""
    is_new = not Path(path).exists()
    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if is_new:
            writer.writeheader()
        writer.writerows(rows)


def push_to_sheet(web_app_url, rows):
    """Send rows to the Google Apps Script web app, which appends them to the Sheet."""
    response = requests.post(web_app_url, json={"rows": rows}, timeout=30)
    response.raise_for_status()
    return response.text


def main():
    parser = argparse.ArgumentParser(description="Collect latest news headlines into a CSV file.")
    parser.add_argument("--url", default=FEED_URL, help="feed or page URL")
    parser.add_argument("--mode", choices=["rss", "html"], default="rss")
    parser.add_argument("--limit", type=int, default=30, help="max number of articles to read")
    parser.add_argument("--out", default=OUTPUT_CSV, help="CSV file to write")
    parser.add_argument("--input-file", help="read from a local file instead of the web (for testing)")
    parser.add_argument("--sheet-url", help="Apps Script web app URL; new rows are also added to the Sheet")
    args = parser.parse_args()

    try:
        if args.input_file:
            text = Path(args.input_file).read_text(encoding="utf-8")
        else:
            text = fetch(args.url)
    except (requests.RequestException, OSError) as error:
        sys.exit(f"Could not read the source: {error}")

    rows = parse_rss(text, args.limit) if args.mode == "rss" else parse_html(text, args.url, args.limit)
    if not rows:
        sys.exit("No articles found. Check the URL or the mode (rss / html).")

    new_rows = remove_duplicates(rows, load_existing_links(args.out))
    if new_rows:
        append_to_csv(args.out, new_rows)
    print(f"Read {len(rows)} articles, {len(new_rows)} new, saved to {args.out}")

    if args.sheet_url and new_rows:
        print("Sheet response:", push_to_sheet(args.sheet_url, new_rows))


if __name__ == "__main__":
    main()
