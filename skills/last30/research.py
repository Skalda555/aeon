import argparse
import hashlib
import json
import math
import os
import re
import sys
import time
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

import budget
import sources
from http_client import COLLECTOR_KEYS, SourceError, redact
from vendor import cjk, dates, relevance

ROOT = Path(__file__).resolve().parents[2]
SETTINGS = Path(__file__).with_name("settings.json")
EVIDENCE = SETTINGS.with_name(".evidence.json")
PLATFORMS = {
    "Reddit": sources.reddit, "Hacker News": sources.hn, "GitHub": sources.github,
    "Polymarket": sources.polymarket, "arXiv": sources.arxiv, "Yahoo Finance": sources.yahoo,
    "StockTwits": sources.stocktwits,
}
POSITIVE = {"buy", "bullish", "growth", "improved", "upgrade", "success", "optimistic", "růst", "úspěch"}
NEGATIVE = {"sell", "bearish", "loss", "failure", "risk", "broken", "pessimistic", "pokles", "riziko"}
MAX_X_PAGES = 20
X_DEADLINE_SECONDS = 120
TWITTERAPI_WINDOWS = 5
TWITTERAPI_REQUEST_INTERVAL = 6
TWITTERAPI_MAX_RETRIES = 2


def parse_topic(value):
    match = re.fullmatch(r"(.+?)(\s+--[^\r\n]*)?", value.strip())
    if not match:
        raise ValueError("Zadejte veřejné téma pro Last30.")
    topic, flags = match.groups()
    topic = " ".join(topic.split())
    if (len(topic) > 160 or not re.fullmatch(r"[\w #$@+.,/&()'!?-]+", topic) or not re.search(r"[^\W_]", topic)
            or re.search(r"\b(?:sk|ghp|xai|xq)[_-][\w-]{12,}|\b[A-Fa-f0-9]{32,}\b", topic)):
        raise ValueError("Použijte krátké veřejné téma bez URL, klíčů nebo řídicích znaků.")
    days, quick, seen_days = 30, False, False
    for flag in (flags or "").split():
        if flag == "--quick" and not quick:
            quick = True
        elif not seen_days and re.fullmatch(r"--days=[0-9]{1,3}", flag):
            days = int(flag[7:])
            seen_days = True
        else:
            raise ValueError("Podporované volby jsou --quick a --days=1 až --days=90.")
    if not 1 <= days <= 90:
        raise ValueError("Délka okna musí být od 1 do 90 dnů.")
    slug = re.sub(r"[^a-z0-9]+", "-", topic.lower()).strip("-")
    if not slug:
        slug = hashlib.sha256(topic.encode()).hexdigest()[:16]
    return topic, slug, days, quick


def read_settings():
    settings = json.loads(SETTINGS.read_text(encoding="utf-8"))
    if (not isinstance(settings, dict) or set(settings) != {"provider", "maxPosts", "monthlyBudgetCents"}
            or settings["provider"] not in (*sources.KEYS, "web")
            or type(settings["maxPosts"]) is not int or not 1 <= settings["maxPosts"] <= 200
            or type(settings["monthlyBudgetCents"]) is not int or not 0 <= settings["monthlyBudgetCents"] <= 100_000):
        raise ValueError("Neplatné nastavení poskytovatele nebo limitů Last30.")
    return settings


def source_result(call):
    try:
        return "Dostupný", call()
    except SourceError as error:
        return str(error), []
    except (KeyError, TypeError, ValueError, ET.ParseError, OverflowError):
        return "Neočekávaný formát odpovědi", []


def twitterapi_windows(start, end, limit):
    first, last = date.fromisoformat(start), date.fromisoformat(end)
    days = (last - first).days + 1
    windows = min(TWITTERAPI_WINDOWS, days)
    width, extra_days = divmod(days, windows)
    quota, extra_posts = divmod(limit, windows)
    for index in range(windows):
        earliest = last - timedelta(days=width + (index < extra_days) - 1)
        posts = quota + (index < extra_posts)
        if posts:
            yield earliest.isoformat(), last.isoformat(), posts, "Top", "", {""}
        last = earliest - timedelta(days=1)


def twitterapi_pages(key, topic, start, end, limit, reserve_page, deadline, usage):
    windows = deque(twitterapi_windows(start, end, limit))
    unique = {}
    next_request = time.monotonic()
    status = "Dostupný"
    while windows:
        window_start, window_end, remaining, query_type, cursor, seen_cursors = windows.popleft()
        page = None
        for retry in range(TWITTERAPI_MAX_RETRIES + 1):
            if usage["requests"] >= MAX_X_PAGES:
                return "Dosažen bezpečnostní limit stránek X", list(unique.values())
            now = time.monotonic()
            if max(now, next_request) >= deadline:
                return "Dosažen časový limit X", list(unique.values())
            if next_request > now:
                time.sleep(next_request - now)
            try:
                reserve_page()
            except SourceError as error:
                return str(error), list(unique.values())
            usage["requests"] += 1
            next_request = time.monotonic() + TWITTERAPI_REQUEST_INTERVAL
            try:
                page = sources.x_search(
                    "twitterapi", key, topic, window_start, window_end, sources.PAGE_SIZE, cursor,
                    query_type=query_type,
                )
                break
            except sources.TwitterAPIPageTooLarge as error:
                usage["postsFetched"] += error.count
                usage["estimatedMicroUsd"] += error.count * 150
                if query_type == "Top":
                    windows.appendleft((window_start, window_end, remaining, "Latest", "", {""}))
                else:
                    status = str(error)
                break
            except SourceError as error:
                if error.code == 429 and retry < TWITTERAPI_MAX_RETRIES:
                    next_request += retry * TWITTERAPI_REQUEST_INTERVAL
                    continue
                return str(error), list(unique.values())
            except (KeyError, TypeError, ValueError, ET.ParseError, OverflowError):
                return "Neočekávaný formát odpovědi", list(unique.values())
        if page is None:
            continue
        rows, fetched, next_cursor = page
        usage["pages"] += 1
        usage["postsFetched"] += fetched
        usage["estimatedMicroUsd"] += max(1, fetched) * 150
        for row in rows:
            if row and window_start <= row["date"] <= window_end and row["url"] not in unique:
                unique[row["url"]] = row
                remaining -= 1
                if not remaining:
                    break
        if remaining and next_cursor is not None:
            if next_cursor in seen_cursors:
                status = "Stránkování zastaveno kvůli neplatnému nebo opakovanému kurzoru"
            else:
                seen_cursors.add(next_cursor)
                windows.append((window_start, window_end, remaining, query_type, next_cursor, seen_cursors))
    return status, list(unique.values())


def x_result(settings, topic, start, end, env, cache):
    provider, limit = settings["provider"], settings["maxPosts"]
    cap = settings["monthlyBudgetCents"] * 10_000
    usage = {"provider": provider, "postLimit": limit, "requests": 0, "pages": 0, "postsFetched": 0,
             "reservedMicroUsd": 0, "estimatedMicroUsd": 0,
             "monthReservedMicroUsd": None, "monthlyLimitMicroUsd": cap, "cache": False}
    if provider == "web":
        return "Zvolen WebSearch", [], usage
    key = env.get(sources.KEYS[provider])
    cache_key = [provider, topic, start, end, limit]
    if provider == "twitterapi":
        cache_key.append("top-windows-v1")
    cache_id = hashlib.sha256(json.dumps(cache_key).encode()).hexdigest()
    if cache:
        try:
            age, rows = cache.get(cache_id, (0, []))
            if 0 <= time.time() - age <= 21600 and isinstance(rows, list) and len(rows) <= limit:
                usage["cache"] = True
                return "Dostupný z cache", rows, usage
        except (ValueError, TypeError):
            pass
    if not key:
        return "Chybí volitelný klíč vybraného poskytovatele", [], usage
    if cap == 0:
        return "Placené vyhledávání vypnuto rozpočtem", [], usage
    page_size = min(sources.PAGE_SIZE, limit) if provider == "xquik" else sources.PAGE_SIZE
    # Keep Xquik's limit fixed throughout its cursor chain. TwexAPI's credit packs
    # vary in price, so reserve 100 µUSD per row against its advertised 50 µUSD.
    cost = page_size * (100 if provider == "twexapi" else 150)
    deadline = time.monotonic() + X_DEADLINE_SECONDS

    def reserve_page():
        if time.monotonic() >= deadline:
            raise SourceError("Dosažen časový limit X")
        try:
            reserved, total = budget.reserve(env.get("GITHUB_REPOSITORY", ""), env.get("LAST30_LEDGER_TOKEN", ""),
                                             env.get("GITHUB_SHA", ""), provider, cost, cap)
        except SourceError as error:
            raise SourceError(f"Rozpočtová evidence blokuje volání ({error})") from None
        usage["monthReservedMicroUsd"] = total
        if reserved is None:
            raise SourceError("Měsíční rozpočet vyčerpán")
        usage["reservedMicroUsd"] += reserved
        if time.monotonic() >= deadline:
            raise SourceError("Dosažen časový limit X po rezervaci")

    if provider == "twitterapi":
        status, rows = twitterapi_pages(key, topic, start, end, limit, reserve_page, deadline, usage)
    else:
        status, rows = x_cursor_pages(provider, key, topic, start, end, limit, page_size, reserve_page, usage)
    rows = redact(rows, [env[name] for name in COLLECTOR_KEYS if env.get(name)])
    if status == "Dostupný":
        cache[cache_id] = (time.time(), rows)
    return status, rows, usage


def x_cursor_pages(provider, key, topic, start, end, limit, page_size, reserve_page, usage):
    cursor, seen_cursors = "", {""}
    unique = {}
    status = "Dosažen bezpečnostní limit stránek X"
    for _ in range(MAX_X_PAGES):
        try:
            reserve_page()
        except SourceError as error:
            status = str(error)
            break
        usage["requests"] += 1
        status, payload = source_result(lambda: sources.x_search(provider, key, topic, start, end, page_size, cursor))
        if status != "Dostupný":
            break
        rows, fetched, next_cursor = payload
        usage["pages"] += 1
        usage["postsFetched"] += fetched
        usage["estimatedMicroUsd"] += fetched * (50 if provider == "twexapi" else 150)
        for row in rows:
            if row and start <= row["date"] <= end:
                unique.setdefault(row["url"], row)
        if len(unique) >= limit or next_cursor is None or (provider == "twexapi" and not fetched):
            break
        if next_cursor in seen_cursors:
            status = "Stránkování zastaveno kvůli neplatnému nebo opakovanému kurzoru"
            break
        seen_cursors.add(next_cursor)
        cursor = next_cursor
        status = "Dosažen bezpečnostní limit stránek X"
    return status, list(unique.values())[:limit]


def rank(topic, start, end, days, collected, limit, x_limit=0):
    query = relevance.PreparedQuery(topic)
    ranked = []
    for row in collected:
        if not isinstance(row, dict) or row.get("source") not in sources.CITATIONS:
            continue
        row = sources.result(row["source"], row.get("url"), row.get("title"), row.get("text"),
                             row.get("date"), row.get("engagement"), context=row["source"] == "Polymarket",
                             author=row.get("author"), kind=row.get("kind"), origin=row.get("origin"),
                             headline_url=row.get("headline_url"))
        if not row or (row["date"] and not start <= row["date"] <= end):
            continue
        text = f'{row["title"]} {row["text"]}'
        match = relevance.token_overlap_relevance(query, text)
        if match < relevance.RELEVANCE_FLOOR:
            continue
        tokens = set(cjk.segment(text))
        positive, negative = bool(tokens & POSITIVE), bool(tokens & NEGATIVE)
        row["sentiment"] = ("smíšený" if positive and negative else "kladný" if positive
                            else "záporný" if negative else "neurčený")
        row["relevance"] = round(
            0.8 * match + 0.15 * dates.recency_score(row["date"], days, end) / 100
            + 0.05 * min(1, math.log1p(row["engagement"]) / 10), 3)
        ranked.append(row)
    ranked.sort(key=lambda row: (-row["relevance"], row["url"]))
    seen_urls, seen_text = set(), set()
    unique = []
    for row in ranked:
        url = row["url"].rstrip("/")
        text = " ".join(cjk.segment(row["title"] + " " + row["text"]))
        if url in seen_urls or (len(text) >= 25 and text in seen_text):
            continue
        seen_urls.add(url)
        seen_text.add(text)
        unique.append(row)

    kept = []
    caps = {"X": x_limit, "Reddit (webový index)": 10, "ostatní": limit}
    counts = dict.fromkeys(caps, 0)
    for row in coverage_order(unique, start):
        source = row["source"] if row["source"] in caps else "ostatní"
        if counts[source] >= caps[source]:
            continue
        kept.append(row)
        counts[source] += 1
    kept.sort(key=lambda row: (-row["relevance"], row["url"]))

    groups = []
    origins = {}
    for index, row in enumerate(kept, 1):
        row["id"] = index
        words = relevance.tokenize(row["title"] + " " + row["text"]) - query.q_tokens - relevance.LOW_SIGNAL_QUERY_TOKENS
        origin = row.get("origin")
        group = origins.get(origin)
        if group is None:
            group = next((ids for anchor, ids in groups
                          if len(words & anchor) >= 2 and len(words & anchor) / len(words | anchor) >= 0.3), None)
            if group is None:
                group = []
                groups.append((words, group))
            if origin:
                origins[origin] = group
        group.append(index)

    def priority(ids):
        rows = [kept[index - 1] for index in ids]
        platforms = {platform_name(row) for row in rows}
        stances = defaultdict(set)
        for row in rows:
            if row["text"]:
                stances[row["sentiment"]].add(platform_name(row))
        disputed = any(left != right for left in stances["kladný"] for right in stances["záporný"])
        engagement = sum(math.log1p(row["engagement"]) for row in rows)
        return len(platforms), disputed, engagement, max(row["date"] or "" for row in rows)

    clustered = sorted((ids for _, ids in groups if len(ids) > 1), key=priority, reverse=True)
    return kept, clustered


def platform_name(row):
    return "Reddit" if row["source"] == "Reddit (webový index)" else row["source"]


def coverage_order(rows, start):
    start = date.fromisoformat(start)
    platforms = defaultdict(list)
    week_slots = Counter()
    for row in rows:
        platform = platform_name(row)
        week = (date.fromisoformat(row["date"]) - start).days // 7 if row["date"] else None
        discussion = row.get("kind") == "komentář"
        bucket = (platform, week, discussion)
        platforms[platform].append((week_slots[bucket], row))
        week_slots[bucket] += 1
    interleaved = [(slot, row) for batch in platforms.values()
                   for slot, (_, row) in enumerate(sorted(batch, key=lambda item: (
                       item[0], not item[1]["text"], -item[1]["relevance"],
                   )))]
    return [row for _, row in sorted(interleaved, key=lambda item: (item[0], -item[1]["relevance"]))]


def reddit_discussions(pool, topic, start, end, posts):
    rows = [row for row in posts if row and start <= row["date"] <= end]
    query = relevance.PreparedQuery(topic)
    rows = [row for row in rows if relevance.token_overlap_relevance(
        query, row["title"] + " " + row["text"]) >= relevance.RELEVANCE_FLOOR]
    rows.sort(key=lambda row: row["engagement"], reverse=True)
    communities = list(dict.fromkeys(row["url"].split("/")[4] for row in rows))[:2]
    calls = [pool.submit(source_result, lambda name=name: sources.reddit(topic, start, end, name))
             for name in communities]
    calls.extend(pool.submit(source_result, lambda row=row: sources.reddit_comments(row)) for row in rows[:2])
    return [call.result() for call in calls]


def research(value, env, cache):
    secrets = [env[name] for name in COLLECTOR_KEYS if env.get(name)]
    if any(secret in value for secret in secrets):
        raise ValueError("Téma obsahuje tajnou hodnotu.")
    topic, slug, days, quick = parse_topic(value)
    start, end = dates.get_date_range(days)
    settings = read_settings()
    status, gathered = {}, []
    with ThreadPoolExecutor(max_workers=8) as pool:
        tasks = {name: pool.submit(source_result, lambda search=search: search(topic, start, end))
                 for name, search in PLATFORMS.items()}
        tasks["YouTube"] = pool.submit(source_result, lambda: sources.youtube(topic, start, end, env.get("YOUTUBE_API_KEY")))
        hn_comments = []
        if not quick:
            first, last = date.fromisoformat(start), date.fromisoformat(end)
            middle = first + (last - first) // 2
            windows = [(start, middle.isoformat())]
            if middle < last:
                windows.append(((middle + timedelta(days=1)).isoformat(), end))
            hn_comments = [pool.submit(source_result, lambda a=a, b=b: sources.hn(topic, a, b, comments=True))
                           for a, b in windows]
        x_task = pool.submit(x_result, settings, topic, start, end, env, cache)
        for name, future in tasks.items():
            state, rows = future.result()
            status[name] = {"stav": state, "normalizované": sum(row is not None for row in rows)}
            gathered.extend(rows)
        if hn_comments:
            batches = [task.result() for task in hn_comments]
            state = ", ".join(sorted({state for state, _ in batches}))
            rows = [row for _, batch in batches for row in batch]
            status["Hacker News (komentáře)"] = {"stav": state, "normalizované": sum(row is not None for row in rows)}
            gathered.extend(rows)
        if status.get("Reddit", {}).get("stav") == "HTTP 403":
            state, rows = source_result(lambda: sources.reddit_index(topic, start, end))
            status["Reddit (webový index)"] = {"stav": state, "normalizované": sum(row is not None for row in rows)}
            gathered.extend(rows)
        elif not quick and "Reddit" in tasks:
            _, posts = tasks["Reddit"].result()
            additions = reddit_discussions(pool, topic, start, end, posts)
            if additions:
                reports = Counter(state for state, _ in additions)
                rows = [row for _, batch in additions for row in batch]
                status["Reddit (cílený sběr)"] = {
                    "stav": ", ".join(f"{state} ×{count}" for state, count in sorted(reports.items())),
                    "normalizované": sum(row is not None for row in rows),
                }
                gathered.extend(rows)
        state, rows, usage = x_task.result()
        status["X"] = {"stav": state, "normalizované": len(rows)}
        gathered.extend(rows)
    items, groups = rank(topic, start, end, days, redact(gathered, secrets),
                         15 if quick else 40, settings["maxPosts"])
    for name in status:
        if name == "Reddit (cílený sběr)":
            continue
        if name == "Hacker News (komentáře)":
            status[name]["vybrané"] = sum(row["source"] == "Hacker News" and row.get("kind") == "komentář" for row in items)
        else:
            status[name]["vybrané"] = sum(row["source"] == name and
                                           (name != "Hacker News" or row.get("kind") != "komentář") for row in items)
    return {"topic": topic, "slug": slug, "start": start, "end": end, "quick": quick,
            "youtubeRequests": int(bool(env.get("YOUTUBE_API_KEY"))),
            "redditIndexRequests": int("Reddit (webový index)" in status),
            "sources": status, "api": usage, "evidence": items, "clusters": groups}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("topic", nargs="?")
    parser.add_argument("--ci", action="store_true")
    args = parser.parse_args()
    cache = {}
    env = {}
    if args.ci:
        env = os.environ
        cache_path = Path(env["RUNNER_TEMP"]) / "aeon-last30-cache.json"
        if cache_path.is_file() and not cache_path.is_symlink() and cache_path.stat().st_size <= 500_000:
            try:
                candidate = json.loads(cache_path.read_bytes())
                if isinstance(candidate, dict):
                    cache = candidate
            except (ValueError, RecursionError):
                print("::warning::Cache Last30 nelze načíst.", file=sys.stderr)
    try:
        data = research(env.get("SKILL_VAR", "") if args.ci else (args.topic or ""), env, cache)
    except (ValueError, OSError) as error:
        message = str(error) if isinstance(error, ValueError) and type(error) is ValueError else "Nastavení Last30 nelze načíst."
        data = {"error": message}
    content = json.dumps(data, ensure_ascii=False, indent=2)
    if args.ci:
        EVIDENCE.parent.mkdir(exist_ok=True)
        with EVIDENCE.open("x", encoding="utf-8") as output:
            output.write(content)
        if cache:
            fresh = {key: value for key, value in cache.items() if isinstance(value, (tuple, list)) and len(value) == 2
                     and isinstance(value[0], (float, int)) and 0 <= time.time() - value[0] <= 21600}
            if fresh:
                target = cache_path.with_suffix(".tmp")
                entries = sorted(fresh.items(), key=lambda entry: entry[1][0], reverse=True)[:40]
                chosen = {}
                remaining = 495_000
                for key, entry in entries:
                    remaining -= len(json.dumps({key: entry}))
                    if remaining <= 0:
                        break
                    chosen[key] = entry
                with target.open("x", encoding="utf-8") as output:
                    json.dump(chosen, output)
                target.replace(cache_path)
                with Path(env["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as output:
                    output.write("cache_ready=true\n")
        print("Last30: podklady připraveny.")
        if data.get("api", {}).get("requests") and data["sources"]["X"]["stav"] != "Dostupný":
            print(f'::warning::Last30 X: {data["sources"]["X"]["stav"]}')
    else:
        sys.stdout.buffer.write((content + "\n").encode("utf-8"))


if __name__ == "__main__":
    main()
