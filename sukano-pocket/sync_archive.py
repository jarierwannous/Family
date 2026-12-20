#!/usr/bin/env python3
"""Update only public Sukano puzzle metadata (date, id and difficulty score).
No game contents, solutions, authentication, or personal data are collected.
"""
import json
import re
import time
from datetime import date, datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen

SOURCE = "https://sukano-puzzles.com/puzzles/lists"
TARGET = Path(__file__).with_name("puzzles.json")
PLAY = re.compile(r"(?:https://(?:www\.)?sukano-puzzles\.com)?/puzzles/play/(\d+)/?$")
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
SCORE = re.compile(r"\d[\d, ]*")

class ArchiveParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows = []
        self.row = None
        self.cell = None
        self.puzzle_id = None

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.row, self.cell, self.puzzle_id = [], None, None
        elif tag in ("td", "th") and self.row is not None:
            self.cell = []
        elif tag == "a" and self.row is not None and self.cell is not None:
            link = dict(attrs).get("href", "")
            match = PLAY.fullmatch(link)
            if match:
                self.puzzle_id = int(match.group(1))

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.row is not None and self.cell is not None:
            self.row.append("".join(self.cell).strip())
            self.cell = None
        elif tag == "tr":
            row, puzzle_id = self.row, self.puzzle_id
            self.row, self.cell, self.puzzle_id = None, None, None
            if row is None or puzzle_id is None:
                return
            if len(row) < 3 or not DATE.fullmatch(row[0]) or not SCORE.fullmatch(row[2]):
                raise ValueError(f"Unexpected puzzle row: {puzzle_id}")
            day = date.fromisoformat(row[0]).isoformat()
            score = int(row[2].replace(",", "").replace(" ", ""))
            self.rows.append({"id": puzzle_id, "date": day, "score": score})

def parse_archive(html):
    parser = ArchiveParser()
    parser.feed(html)
    if not parser.rows:
        raise ValueError("No puzzle rows found")
    if len({p["id"] for p in parser.rows}) != len(parser.rows):
        raise ValueError("Duplicate puzzle IDs in archive page")
    if any(a["date"] < b["date"] for a, b in zip(parser.rows, parser.rows[1:])):
        raise ValueError("Archive page is not sorted by date")
    return parser.rows

def fetch_page(page):
    url = SOURCE if page == 1 else f"{SOURCE}/page:{page}"
    req = Request(url, headers={"User-Agent": "Sukano Pocket archive metadata sync (non-commercial; github.com/jarierwannous/Family)", "Accept": "text/html"})
    with urlopen(req, timeout=25) as response:
        html = response.read(2_000_000).decode(response.headers.get_content_charset() or "utf-8", errors="replace")
    rows = parse_archive(html)
    print(f"Page {page}: {len(rows)} puzzles ({rows[0]['date']} – {rows[-1]['date']})", flush=True)
    time.sleep(1.0)
    return rows

def update():
    previous = json.loads(TARGET.read_text(encoding="utf-8"))
    by_id = {p["id"]: p for p in previous["puzzles"]}
    first = fetch_page(1)
    if by_id and first[0]["date"] < max(p["date"] for p in by_id.values()):
        raise ValueError("Source returned a stale first page; retaining previous archive")
    for p in first:
        by_id[p["id"]] = p
    page_size = len(first)
    last = first
    done = page_size < 20
    # Refresh the latest four pages each run; progressively index older pages.
    for number in range(2, 5):
        if done:
            break
        rows = fetch_page(number)
        if rows[0]["date"] >= last[-1]["date"]:
            raise ValueError("Pagination returned overlapping or incorrectly ordered pages")
        by_id.update((p["id"], p) for p in rows)
        last = rows
        done = len(rows) < page_size
    cursor = previous.get("backfillPage", 5)
    if not done and cursor is not None:
        # Backfill 8 pages per run, with an overlap on the next run to account
        # for daily puzzles shifting the original site's pagination.
        start = max(5, int(cursor))
        for number in range(start, start + 8):
            rows = fetch_page(number)
            by_id.update((p["id"], p) for p in rows)
            if len(rows) < page_size:
                done = True
                break
        cursor = None if done else start + 7
    else:
        cursor = None
    puzzles = sorted(by_id.values(), key=lambda p: (p["date"], p["id"]), reverse=True)
    if puzzles == previous["puzzles"] and cursor == previous.get("backfillPage"):
        print("No changes to puzzle metadata")
        return
    result = {"source": SOURCE, "updatedAt": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"), "backfillPage": cursor, "puzzles": puzzles}
    temp = TARGET.with_suffix(".tmp")
    temp.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    temp.replace(TARGET)
    print(f"Indexed {len(puzzles)} puzzles; latest {puzzles[0]['date']}")

if __name__ == "__main__":
    update()
