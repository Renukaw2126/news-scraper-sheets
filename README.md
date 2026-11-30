# News Scraper to Google Sheets

A small Python script that collects the headline, date and link of the latest articles from a public news source, removes duplicates and saves them to a CSV file. A Google Apps Script then adds the rows to a Google Sheet.

## What it does

1. `scrape_news.py` reads the BBC Entertainment & Arts RSS feed (public and meant for programs), using `requests` and `BeautifulSoup`.
2. It cleans each link (removes tracking parameters) so the same article is never stored twice.
3. It appends new rows to `news.csv`. Running it again adds nothing that is already saved.
4. Optionally it sends the new rows to a Google Sheet through the Apps Script web app in `Code.gs`, which also skips links already in the Sheet.

## Run it

```
pip install requests beautifulsoup4 lxml
python scrape_news.py
python scrape_news.py --limit 20
python scrape_news.py --sheet-url "<your Apps Script web app URL>"
```

For a site without a feed, use `--mode html --url <page>` (reads `<article>` blocks).

## Google Sheet setup

1. Create a Google Sheet. Open Extensions > Apps Script and paste `Code.gs`.
2. Deploy > New deployment > type Web app > Execute as: Me > Who has access: Anyone > Deploy. Copy the web app URL.
3. Run the script with `--sheet-url` and that URL. New rows appear in the `News` sheet.
4. Manual option: push `news.csv` to GitHub, put its raw URL in `CSV_URL` in `Code.gs`, and run `addFromCsvUrl()` in the editor.

## Files

- `scrape_news.py`: the scraper
- `Code.gs`: the Google Apps Script
- `news.csv`: sample output
