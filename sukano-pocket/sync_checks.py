"""Build spoiler-free checks for solutions linked by the public Sukano archive."""
import hashlib
import io
import json
import re
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen

from PIL import Image, ImageChops
from sync_archive import SOURCE

TARGET = Path(__file__).with_name("checks.json")
BASE = "https://sukano-puzzles.com/puzzles/"
REFERENCE = 5893
# Independently transcribed from the published image, for validating the reader.
EXPECTED = "b1cbc58a42678368d76198e122d5154cdc9a3ba52774e4399fe0f5e93b082461"
EDGES = [103, 140, 177, 215, 252, 289, 327, 364, 401, 439]


class Published(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = dict(attrs).get("href") or ""
            match = re.fullmatch(r"(?:https://(?:www\.)?sukano-puzzles\.com)?/puzzles/solved/(\d{1,7})/?", href)
            if match:
                self.ids.append(int(match[1]))


def read(url):
    time.sleep(1.05)
    req = Request(url, headers={"User-Agent": "Sukano Pocket public solution verifier (non-commercial; github.com/jarierwannous/Family)"})
    with urlopen(req, timeout=15) as response:
        if response.geturl() != url:
            raise ValueError("Unexpected redirect")
        return response.read(1500000)


def published(page):
    parser = Published()
    parser.feed(read(SOURCE if page == 1 else f"{SOURCE}/page:{page}").decode("utf-8", "replace"))
    if not parser.ids:
        raise ValueError("No published solutions linked")
    return parser.ids


def symbols(pid):
    with Image.open(io.BytesIO(read(BASE + "drawsolution/" + str(pid)))) as source:
        if source.size != (445, 445):
            raise ValueError("Unexpected solution dimensions")
        image = source.convert("L").point(lambda x: 255 if x < 128 else 0)
    result = []
    for y, bottom in zip(EDGES, EDGES[1:]):
        for x, right in zip(EDGES, EDGES[1:]):
            tile = image.crop((x+4, y+4, right-4, bottom-4))
            box = tile.getbbox()
            if not box or not 12 <= box[3]-box[1] <= 28:
                raise ValueError("Missing or unreadable digit")
            result.append(tile.crop(box).resize((16, 24), Image.Resampling.NEAREST))
    return result


def digest(pid, tiles, templates):
    digits = []
    for tile in tiles:
        distances = sorted((ImageChops.difference(tile, ref).histogram()[255], digit)
                           for digit, ref in templates.items())
        if distances[0][0] > 28 or distances[1][0] - distances[0][0] < 14:
            raise ValueError("Uncertain digit")
        digits.append(distances[0][1])
    groups = [digits[i:i+9] for i in range(0, 81, 9)] + [digits[i::9] for i in range(9)]
    groups += [[digits[y*9+x] for y in range(r,r+3) for x in range(c,c+3)]
               for r in (0,3,6) for c in (0,3,6)]
    if len(digits) != 81 or any(set(g) != set("123456789") for g in groups):
        raise ValueError("Invalid solution grid")
    return hashlib.sha256((str(pid) + ":" + "".join(digits)).encode("ascii")).hexdigest()


def run():
    data = json.loads(TARGET.read_text()) if TARGET.exists() else {"checks": {}, "page": 1}
    checks = data["checks"]
    ref = symbols(REFERENCE)
    templates = dict(zip("458729361", ref[:9]))
    if digest(REFERENCE, ref, templates) != EXPECTED:
        raise ValueError("Reference check failed")
    checks[str(REFERENCE)] = EXPECTED
    # Always revisit the first page for newly released answers. Backfill at a
    # limited rate, overlapping one page to allow for changes in pagination.
    first = published(1)
    page = data.get("page") or 0
    count, errors = 0, 0
    page_limit = 3 if len(checks) == 1 else 6
    pages = [1] + (list(range(max(2, page), max(2, page) + page_limit - 1)) if page else [])
    for n in pages:
        ids = first if n == 1 else published(n)
        for pid in ids:
            if str(pid) in checks:
                continue
            try:
                checks[str(pid)] = digest(pid, symbols(pid), templates)
                count += 1
            except Exception as exc:
                print(f"Skipped #{pid}: {exc}")
                errors += 1
                if errors >= 3:
                    raise RuntimeError("Too many unavailable images, stopping this run") from exc
        if n > 1:
            if len(ids) < 20:
                data["page"] = 0
                break
            data["page"] = n
    print(f"Validated {count} new official answers, {len(checks)} total. Latest linked answer #{first[0]}.")
    TARGET.write_text(json.dumps(data, sort_keys=True, separators=(",", ":"))+"\n")


if __name__ == "__main__":
    run()
