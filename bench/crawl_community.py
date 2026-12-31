#!/usr/bin/env python3
"""BFS snowball crawler across public Telegram channels via t.me/s/ forwards."""

import html
import re
import urllib.request
from collections import Counter, defaultdict, deque

SEEDS = ["savvy_society", "Robi_makes_stuff", "Dagmawi_Babi", "kiduschronicless"]
MAX_CHANNELS = 45
MAX_PAGES = 3  # ~60 recent posts per channel


def fetch(ch, before=None):
    url = f"https://t.me/s/{ch}" + (f"?before={before}" if before else "")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(req, timeout=10).read().decode("utf-8", "replace")


def main():
    visited = set()
    queue = deque([(c, 0) for c in SEEDS])
    channels_info = {}
    edges = defaultdict(Counter)
    in_degree = Counter()
    total_posts = 0

    while queue and len(visited) < MAX_CHANNELS:
        ch, depth = queue.popleft()
        key = ch.lower()
        if key in visited or key.endswith("bot"):
            continue
        visited.add(key)

        before = None
        seen_ids = set()
        title = ""
        dates = []
        snippets = []
        for p in range(MAX_PAGES):
            try:
                body = fetch(ch, before)
            except Exception:
                break
            if p == 0:
                mt = re.search(
                    r'tgme_channel_info_header_title"><span[^>]*>(.*?)</span>',
                    body,
                    re.S,
                )
                if mt:
                    title = html.unescape(re.sub(r"<[^>]+>", "", mt.group(1))).strip()
            blocks = body.split("tgme_widget_message_wrap")[1:]
            if not blocks:
                break
            oldest = None
            new = 0
            for blk in blocks:
                m_id = re.search(r'data-post="[^"]+/(\d+)"', blk)
                if not m_id:
                    continue
                pid = int(m_id.group(1))
                if oldest is None or pid < oldest:
                    oldest = pid
                if pid in seen_ids:
                    continue
                seen_ids.add(pid)
                new += 1

                m_dt = re.search(r'<time datetime="([^"]+)"', blk)
                if m_dt:
                    dates.append(m_dt.group(1))

                m_fwd = re.search(
                    r'tgme_widget_message_forwarded_from_name"([^>]*)>', blk, re.S
                )
                if m_fwd:
                    m_href = re.search(r'href="https://t\.me/([^/"]+)', m_fwd.group(1))
                    if m_href:
                        target = m_href.group(1)
                        tkey = target.lower()
                        if tkey != key and not tkey.endswith("bot"):
                            edges[ch][target] += 1
                            in_degree[target] += 1
                            if tkey not in visited and len(visited) + len(queue) < MAX_CHANNELS * 3:
                                queue.append((target, depth + 1))

                if len(snippets) < 4:
                    m_txt = re.search(
                        r"tgme_widget_message_text[^>]*>(.*?)</div>", blk, re.S
                    )
                    if m_txt:
                        txt = html.unescape(re.sub(r"<[^>]+>", " ", m_txt.group(1)))
                        txt = re.sub(r"\s+", " ", txt).strip()
                        if len(txt) > 35:
                            snippets.append(txt[:180])
            if new == 0 or oldest is None:
                break
            before = oldest

        if seen_ids:
            total_posts += len(seen_ids)
            dates.sort()
            channels_info[ch] = {
                "depth": depth,
                "title": title,
                "posts": len(seen_ids),
                "range": (dates[0][:10] if dates else "", dates[-1][:10] if dates else ""),
                "snippets": snippets[:2],
            }

    print(f"Crawled public channels with posts: {len(channels_info)} (visited={len(visited)})")
    print(f"Total posts scanned: {total_posts}")
    print("Top forwarded-into channels (in-degree):")
    for ch, cnt in in_degree.most_common(25):
        info = channels_info.get(ch, {})
        t = info.get("title", "not yet crawled")
        d = info.get("depth", "?")
        print(f"  @{ch} ({cnt}x) | title={t!r} | depth={d}")

    print("\nCrawled channels list:")
    for ch, info in channels_info.items():
        s = info["snippets"][0] if info["snippets"] else ""
        print(f"  [d={info['depth']}] @{ch} ({info['title']}) [{info['posts']} posts, {info['range'][0]}..{info['range'][1]}]: {s}")


if __name__ == "__main__":
    main()
