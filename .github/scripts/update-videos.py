#!/usr/bin/env python3
"""Update the latest videos sections in index.html from the channel rss feed.

No api key, no tracking, no stats. Titles, links and dates only.
Long-form is a /watch link, shorts is a /shorts link. Newest four of each.
"""

import html
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

CHANNEL_ID = "UC1q0DCUD19oQChl6smERqIw"
FEED_URL = f"https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL_ID}"
INDEX_PATH = Path(__file__).resolve().parent.parent.parent / "index.html"
COUNT = 4

NS = {"atom": "http://www.w3.org/2005/Atom"}


def fetch_entries():
    req = urllib.request.Request(FEED_URL, headers={"User-Agent": "ssj-video-updater"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        tree = ET.parse(resp)
    entries = []
    for entry in tree.getroot().findall("atom:entry", NS):
        title = (entry.findtext("atom:title", "", NS) or "").strip()
        link_el = entry.find("atom:link", NS)
        link = link_el.get("href", "") if link_el is not None else ""
        published = entry.findtext("atom:published", "", NS) or ""
        if not title or not link or not published:
            continue
        try:
            date = datetime.fromisoformat(published.replace("Z", "+00:00"))
        except ValueError:
            continue
        entries.append({"title": title, "link": link, "date": date})
    entries.sort(key=lambda e: e["date"], reverse=True)
    return entries


def clean_title(title):
    title = title.replace("\u2014", "-").replace("\u2013", "-").replace("\u2012", "-")
    title = re.sub(r"\s+", " ", title)
    return title.lower().strip()


def format_date(date):
    return f"{date.strftime('%B')} {date.day}, {date.year}".lower()


def render_block(videos):
    lines = ['    <div class="vids">']
    for i, video in enumerate(videos, 1):
        title = html.escape(clean_title(video["title"])).replace("&#x27;", "&rsquo;")
        link = html.escape(video["link"], quote=True)
        date = format_date(video["date"])
        lines.append(f'      <a class="vid" href="{link}" target="_blank" rel="noopener">')
        lines.append(f'        <span class="vid-rank">no. {i}<span class="dot"></span></span>')
        lines.append("        <span>")
        lines.append(f'          <span class="vid-title">{title}</span>')
        lines.append(f'          <span class="vid-meta" style="display:block">{date}</span>')
        lines.append("        </span>")
        lines.append("      </a>")
    lines.append("    </div>")
    return "\n".join(lines)


def replace_section(text, kind, block):
    start = f"<!-- VIDEOS:{kind}:START -->"
    end = f"<!-- VIDEOS:{kind}:END -->"
    pattern = re.compile(
        re.escape(start) + r".*?" + re.escape(end), re.DOTALL
    )
    if start not in text or end not in text:
        raise SystemExit(f"marker missing for {kind}")
    return pattern.sub(f"{start}\n{block}\n    {end}", text, count=1)


def main():
    entries = fetch_entries()
    longform = [e for e in entries if "/shorts/" not in e["link"]][:COUNT]
    shorts = [e for e in entries if "/shorts/" in e["link"]][:COUNT]

    text = INDEX_PATH.read_text(encoding="utf-8")
    new_text = replace_section(text, "LONGFORM", render_block(longform))
    new_text = replace_section(new_text, "SHORTS", render_block(shorts))

    if new_text == text:
        print(f"no change: {len(longform)} long-form, {len(shorts)} shorts")
        return 0

    INDEX_PATH.write_text(new_text, encoding="utf-8")
    print(f"updated: {len(longform)} long-form, {len(shorts)} shorts")
    return 0


if __name__ == "__main__":
    sys.exit(main())
