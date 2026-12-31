#!/usr/bin/env python3
"""Concurrent BFS snowball crawler across public Telegram channels via t.me/s/."""

import html
import re
import urllib.request
from collections import Counter, deque
from concurrent.futures import ThreadPoolExecutor, as_completed

SEEDS = [
    "savvy_society", "Robi_makes_stuff", "Dagmawi_Babi", "kiduschronicless",
    "selfmadecoder", "birhan_nega", "N4tnael", "Day_Dreamers1",
    "LifeAfterMovingOut", "Luna_moonmam",
]
TARGET_PUBLIC_CHANNELS = 120
MAX_PAGES = 2
WORKERS = 12
SKIP = {"telegram", "share", "joinchat", "addstickers", "proxy", "s", "iv", "bg"}


def fetch(ch, before=None):
    url = f"https://t.me/s/{ch}" + (f"?before={before}" if before else "")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(req, timeout=8).read().decode("utf-8", "replace")


def crawl_one(ch):
    before = None
    seen_ids = set()
    title = ""
    dates = []
    out_links = Counter()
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
                m_href = re.search(r'href="https://t\.me/([^/"?]+)', m_fwd.group(1))
                if m_href:
                    target = m_href.group(1)
                    if not target.lower().endswith("bot") and target.lower() not in SKIP:
                        out_links[target] += 2

            m_txt = re.search(r"tgme_widget_message_text[^>]*>(.*?)</div>", blk, re.S)
            if m_txt:
                txt = html.unescape(re.sub(r"<[^>]+>", " ", m_txt.group(1)))
                txt = re.sub(r"\s+", " ", txt).strip()
                for u in re.findall(r"@([A-Za-z0-9_]{4,})|t\.me/([A-Za-z0-9_]{4,})", txt):
                    h = u[0] or u[1]
                    hl = h.lower()
                    if hl != ch.lower() and not hl.endswith("bot") and hl not in SKIP:
                        out_links[h] += 1
                if len(snippets) < 3 and len(txt) > 50:
                    snippets.append(txt[:200])
        if new == 0 or oldest is None:
            break
        before = oldest

    if not seen_ids:
        return ch, None
    dates.sort()
    return ch, {
        "title": title,
        "posts": len(seen_ids),
        "range": (dates[0][:10] if dates else "", dates[-1][:10] if dates else ""),
        "out_links": out_links,
        "snippets": snippets,
    }


def main():
    visited = set()
    queue = deque(SEEDS)
    results = {}
    in_degree = Counter()

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        while queue and len(results) < TARGET_PUBLIC_CHANNELS:
            batch = []
            while queue and len(batch) < WORKERS * 2:
                ch = queue.popleft()
                kl = ch.lower()
                if kl in visited or kl.endswith("bot") or kl in SKIP:
                    continue
                visited.add(kl)
                batch.append(ch)
            if not batch:
                break
            futures = [pool.submit(crawl_one, ch) for ch in batch]
            for fut in as_completed(futures):
                ch, info = fut.result()
                if not info:
                    continue
                results[ch] = info
                for target, weight in info["out_links"].most_common(15):
                    in_degree[target] += weight
                    if target.lower() not in visited:
                        queue.append(target)

    total_posts = sum(v["posts"] for v in results.values())
    print(f"Public channels crawled with posts: {len(results)} (attempted={len(visited)})")
    print(f"Total posts scanned: {total_posts}")
    print("\nTop 30 connected channels (weighted by forwards + mentions):")
    for ch, score in in_degree.most_common(30):
        t = results.get(ch, {}).get("title", "?")
        print(f"  @{ch} (score={score}) | title={t!r}")

    print("\nNew standout highlights (non-seed channels):")
    seed_l = {s.lower() for s in SEEDS}
    shown = 0
    for ch, score in in_degree.most_common(80):
        if ch.lower() in seed_l:
            continue
        info = results.get(ch)
        if info and info["snippets"]:
            print(f"  @{ch} ({info['title']}): {info['snippets'][0]}")
            shown += 1
            if shown >= 25:
                break


if __name__ == "__main__":
    main()
