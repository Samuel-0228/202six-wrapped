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
    "LifeAfterMovingOut", "Luna_moonmam", "KeO_coder", "BethorabyBeth",
    "nahomssandbox", "DSCAASTU", "CSEC_ASTU", "kewticomponents",
    "GDGAddis", "miheretabtrysstuff", "Fuadbuild", "natyiu0", "shegocodes",
    "eyuelzerostuff", "XcodeAndChill", "sambeecoding", "sifendev",
    "salimsirajofficial", "ethelglyphs", "aletcloud_official", "ScholarXIV",
]
TARGET_PUBLIC_CHANNELS = 360
MAX_PAGES = 5
WORKERS = 16
SKIP = {"telegram", "share", "joinchat", "addstickers", "proxy", "s", "iv", "bg"}


EMOJI_RE = re.compile(
    "["
    "\U0001F1E0-\U0001F1FF"  # flags
    "\U0001F300-\U0001F5FF"  # symbols & pictographs
    "\U0001F600-\U0001F64F"  # emoticons
    "\U0001F680-\U0001F6FF"  # transport & map
    "\U0001F700-\U0001F77F"
    "\U0001F780-\U0001F7FF"
    "\U0001F800-\U0001F8FF"
    "\U0001F900-\U0001F9FF"  # supplemental symbols
    "\U0001FA00-\U0001FAFF"  # chess, extended pictographs
    "\U00002600-\U000026FF"  # misc symbols
    "\U00002700-\U000027BF"  # dingbats
    "\U00002300-\U000023FF"  # misc technical
    "\U00002B00-\U00002BFF"  # misc symbols & arrows
    "\U000025A0-\U000025FF"  # geometric shapes
    "\U0000FE00-\U0000FE0F"  # variation selectors
    "\U0000200D"             # zero-width joiner
    "\U000020E3"             # combining enclosing keycap
    "\U000E0020-\U000E007F"  # tag characters
    "]+",
    flags=re.UNICODE,
)


def strip_emojis(text):
    """Remove all emoji characters, variation selectors, and ZWJ sequences."""
    return EMOJI_RE.sub(" ", text)


def normalize_post_text(text, max_len=200):
    """Strip emojis, normalize whitespace/punctuation, and cleanly rewrite snippets."""
    cleaned = strip_emojis(text)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    cleaned = re.sub(r"\s+([,.;:!?])", r"\1", cleaned)
    cleaned = re.sub(r"([.!?])\s*\|\s*", r"\1 ", cleaned)
    cleaned = re.sub(r"\s*\|\s*", ". ", cleaned)
    cleaned = cleaned.strip(" -–—•·|")
    if len(cleaned) > max_len:
        cut = cleaned[:max_len].rsplit(" ", 1)[0].rstrip(" ,;:-–—")
        if cut and cut[-1] not in ".!?":
            cut += "..."
        cleaned = cut
    return cleaned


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
                raw_title = html.unescape(re.sub(r"<[^>]+>", "", mt.group(1)))
                title = normalize_post_text(raw_title, max_len=120)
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
                    rewritten = normalize_post_text(txt, max_len=200)
                    if len(rewritten) > 40:
                        snippets.append(rewritten)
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
