/**
 * Adds news rows (headline, date, link) to a Google Sheet and skips links that are already there.
 *
 * Two ways to use it:
 *  1. Web app: the Python script sends the rows with a POST request (doPost).
 *  2. Manual: run addFromCsvUrl() inside the editor to load the CSV published on GitHub.
 *
 * Setup: open the Sheet > Extensions > Apps Script > paste this file > Deploy as a web app.
 */

const SHEET_NAME = 'News';
const HEADER = ['Headline', 'Date', 'Link'];

// For the manual option: raw URL of news.csv in your GitHub repo.
const CSV_URL = 'https://raw.githubusercontent.com/YOUR_USERNAME/YOUR_REPO/main/news.csv';

/** Returns the News sheet, creating it (with a header row) if needed. */
function getSheet_() {
  const spreadsheet = SpreadsheetApp.getActiveSpreadsheet();
  let sheet = spreadsheet.getSheetByName(SHEET_NAME);
  if (!sheet) {
    sheet = spreadsheet.insertSheet(SHEET_NAME);
  }
  if (sheet.getLastRow() === 0) {
    sheet.appendRow(HEADER);
  }
  return sheet;
}

/** Links already in the sheet (column C), used to avoid duplicates. */
function getExistingLinks_(sheet) {
  const lastRow = sheet.getLastRow();
  if (lastRow < 2) {
    return new Set();
  }
  const links = sheet.getRange(2, 3, lastRow - 1, 1).getValues().flat();
  return new Set(links);
}

/** Appends [headline, date, link] rows that are not in the sheet yet. Returns how many were added. */
function addRows_(rows) {
  const sheet = getSheet_();
  const existing = getExistingLinks_(sheet);
  const newRows = rows.filter(function (row) {
    if (!row[2] || existing.has(row[2])) {
      return false;
    }
    existing.add(row[2]);
    return true;
  });
  if (newRows.length > 0) {
    sheet.getRange(sheet.getLastRow() + 1, 1, newRows.length, HEADER.length).setValues(newRows);
  }
  return newRows.length;
}

/** Web app entry point: receives {"rows": [{headline, date, link}, ...]} from the Python script. */
function doPost(e) {
  let added = 0;
  try {
    const data = JSON.parse(e.postData.contents);
    const rows = data.rows.map(function (r) {
      return [r.headline, r.date, r.link];
    });
    added = addRows_(rows);
    return jsonResponse_({ status: 'ok', added: added });
  } catch (error) {
    return jsonResponse_({ status: 'error', message: String(error) });
  }
}

function jsonResponse_(object) {
  return ContentService.createTextOutput(JSON.stringify(object)).setMimeType(ContentService.MimeType.JSON);
}

/** Manual option: reads news.csv from CSV_URL and adds the new rows. Run it from the editor. */
function addFromCsvUrl() {
  const text = UrlFetchApp.fetch(CSV_URL).getContentText();
  const table = Utilities.parseCsv(text);
  const rows = table.slice(1).filter(function (row) {
    return row.length >= 3;
  });
  const added = addRows_(rows);
  Logger.log('Added ' + added + ' new rows');
}
