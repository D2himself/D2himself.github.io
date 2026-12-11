"""Write the newest Medium posts into the Writing section of index.html.

Runs daily from .github/workflows/writing.yml. Standard library only.
If Medium cannot be reached, the page is left as it is.
"""

import html
import http.client
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path

FEED = "https://medium.com/feed/@omokemiayodimeji"
PAGE = Path(__file__).resolve().parent.parent / "index.html"
MAX_POSTS = 6
CONTENT = "{http://purl.org/rss/1.0/modules/content/}encoded"


def summary(body: str) -> str:
    """First full paragraph of the post, cut to about 160 characters."""
    paragraphs = (html.unescape(re.sub(r"<[^>]+>", "", p)).strip() for p in re.findall(r"<p[^>]*>(.*?)</p>", body, re.DOTALL))
    text = next((p for p in paragraphs if len(p) >= 60), "")
    return text if len(text) <= 160 else text[:160].rsplit(" ", 1)[0] + "…"


req = urllib.request.Request(FEED, headers={"User-Agent": "Mozilla/5.0 (portfolio feed updater)"})
try:
    root = ET.fromstring(urllib.request.urlopen(req, timeout=30).read())
except (OSError, http.client.HTTPException, ET.ParseError) as e:  # network or parse failure: keep the current list
    print(f"Feed not updated: {e}")
    sys.exit(0)

rows = []
for item in list(root.iter("item"))[:MAX_POSTS]:
    title = item.findtext("title", "").strip()
    link = item.findtext("link", "").split("?")[0]
    date = parsedate_to_datetime(item.findtext("pubDate"))
    blurb = summary(item.findtext(CONTENT, ""))
    rows.append(
        f'      <a class="writing-row" href="{html.escape(link)}">\n'
        f'        <span class="writing-title">{html.escape(title)}</span>\n'
        f'        <time datetime="{date:%Y-%m-%d}">{date.day} {date:%b %Y}</time>\n'
        + (f'        <span class="writing-summary">{html.escape(blurb)}</span>\n' if blurb else "")
        + "      </a>"
    )

if not rows:
    print("Feed had no posts; page left as it is.")
    sys.exit(0)

page = PAGE.read_text()
block = "<!-- writing:start -->\n" + "\n".join(rows) + "\n      <!-- writing:end -->"
new, n = re.subn(r"<!-- writing:start -->.*?<!-- writing:end -->", lambda _: block, page, flags=re.DOTALL)
if n != 1:
    sys.exit("index.html is missing the writing markers")
if new != page:
    PAGE.write_text(new)
    print(f"Updated Writing with {len(rows)} posts.")
else:
    print("Writing already up to date.")
