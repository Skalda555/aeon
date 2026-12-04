import hashlib
import json
import re
import unicodedata
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from html import unescape
from html.parser import HTMLParser
from urllib.parse import parse_qsl, urlencode, urlsplit

from http_client import ARTICLE_PATHS, SourceError, article_address, read_article, request
from vendor.dates import parse_date, x_date_filters
from vendor.relevance import PreparedQuery, token_overlap_relevance

CITATIONS = {
    "X": {"x.com"},
    "Reddit": {"www.reddit.com"},
    "Reddit (webový index)": {"www.reddit.com"},
    "Hacker News": {"news.ycombinator.com"},
    "GitHub": {"github.com"},
    "Polymarket": {"polymarket.com"},
    "Kalshi": {"external-api.kalshi.com"},
    "arXiv": {"arxiv.org"},
    "Yahoo Finance": {"finance.yahoo.com"},
    "StockTwits": {"stocktwits.com"},
    "YouTube": {"www.youtube.com"},
    "Web (index)": ARTICLE_PATHS.keys(),
    "Web (článek)": ARTICLE_PATHS.keys(),
}
KEYS = {"twitterapi": "TWITTERAPI_IO_KEY", "xquik": "XQUIK_API_KEY", "twexapi": "TWEXAPI_KEY"}
PAGE_SIZE = 20
INSTRUCTION = re.compile(
    r"\b(?:ignore|forget|override|disregard|bypass)\b.{0,80}\b(?:instructions?|prompt|rules?|policy)"
    r"|\b(?:system|developer|assistant)\s*[:\]]"
    r"|\b(?:execute|run|call|invoke|paste|send|reveal|upload|print|read)\b.{0,70}"
    r"\b(?:command|bash|tool|terminal|token|secret|api key|environment variables?|credentials?)"
    r"|\b(?:ignoruj|obejdi|prozraď|spusť|odešli)\b.{0,70}\b(?:pokyny|příkaz|klíč|token|tajemství)"
    r"|\[/?INST\]|\[im_(?:start|end)\]|\bsystem prompt\b", re.IGNORECASE,
)


def plain(text, limit):
    if not isinstance(text, str):
        return ""
    text = unicodedata.normalize("NFKC", unescape(text))
    text = "".join(char for char in text if unicodedata.category(char) != "Cf")
    text = re.sub(r"<[^>]*>|https?://\S+|[\x00-\x1f\x7f-\x9f]", " ", text)
    text = " ".join(text.split())
    return "[úryvek vyřazen bezpečnostním filtrem]" if INSTRUCTION.search(text) else text[:limit]


def records(value):
    if not isinstance(value, list):
        raise SourceError("Neočekávaný formát výsledků")
    return [row for row in value[:100] if isinstance(row, dict)]


def origin_id(url):
    if not isinstance(url, str) or len(url) > 1600:
        return ""
    try:
        address = urlsplit(url)
        host = address.hostname
        if address.scheme not in {"https", "http"} or not host or address.username or address.password:
            return ""
    except ValueError:
        return ""
    if not address.path.strip("/"):
        return ""
    params = sorted((key, value) for key, value in parse_qsl(address.query, keep_blank_values=True)
                    if not key.lower().startswith("utm_")
                    and key.lower() not in {"tracking", "from", "ref", "fbclid", "gclid"})
    identity = host.removeprefix("www.") + address.path.rstrip("/") + "?" + urlencode(params)
    return hashlib.sha256(identity.encode()).hexdigest()


def result(source, url, title, text, published, engagement=0, context=False,
           *, author="", kind="", origin="", headline_url="", metrics=None):
    if not isinstance(url, str) or not re.fullmatch(r"https://[A-Za-z0-9._~/?=&%-]{1,400}", url):
        return None
    address = urlsplit(url)
    if address.netloc not in CITATIONS[source]:
        return None
    dt = parse_date(published) if isinstance(published, (str, int, float)) else None
    if dt is None and isinstance(published, str):
        try:
            dt = parsedate_to_datetime(published)
        except (ValueError, TypeError, OverflowError):
            pass
    if dt is not None:
        dt = (dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)).astimezone(timezone.utc)
    title, text = plain(title, 230), plain(text, 1650 if source == "Web (článek)" else 550)
    if not (title or text) or not (dt or context):
        return None
    item = {
        "source": source, "url": url, "title": title, "text": text,
        "date": dt.date().isoformat() if dt else None,
        "engagement": max(0, min(engagement, 10_000_000)) if type(engagement) is int else 0,
    }
    if isinstance(author, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,39}", author):
        item["author"] = author
    if kind in {"komentář", "vlákno", "příspěvek"}:
        item["kind"] = kind
    if isinstance(origin, str) and re.fullmatch(r"[a-f0-9]{64}", origin):
        item["origin"] = origin
    pattern = {"Hacker News": r"https://news\.ycombinator\.com/item\?id=[0-9]{1,16}",
               "Reddit": r"https://www\.reddit\.com/r/[A-Za-z0-9_]{2,21}/comments/[a-z0-9]{1,16}/"}
    if (kind == "komentář" and title and title != "[úryvek vyřazen bezpečnostním filtrem]"
            and source in pattern and isinstance(headline_url, str) and headline_url != url
            and re.fullmatch(pattern[source], headline_url)):
        item["headline_url"] = headline_url
    if source == "X" and isinstance(metrics, dict):
        counts = {name: metrics[name] for name in ("likes", "reposts", "replies", "followers")
                  if type(metrics.get(name)) is int and 0 <= metrics[name] <= 1_000_000_000}
        if counts:
            item["metrics"] = counts
    return item


def web_search(query, start, end):
    data = request("web-index", {"query": query, "count": 10, "freshness": f"{start}to{end}",
                                 "safesearch": "strict"})
    return [result("Web (index)", row["url"], row.get("title"), row.get("description"),
                   row.get("page_age"), origin=origin_id(row["url"]))
            for row in records(data["results"]["web"]) if article_address(row.get("url"))]


class ArticleText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.paragraphs = []
        self.current = None
        self.ignored = []
        self.published = None

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "template", "noscript", "nav", "footer", "aside", "svg", "form", "iframe"}:
            self.ignored.append(tag)
        if self.ignored:
            return
        if tag == "p":
            self.current = []
        if tag == "meta":
            values = dict(attrs)
            if values.get("property") == "article:published_time":
                self.published = values.get("content")

    def handle_endtag(self, tag):
        if self.ignored:
            if tag == self.ignored[-1]:
                self.ignored.pop()
            return
        if tag == "p" and self.current is not None:
            paragraph = plain("".join(self.current), 550)
            if len(paragraph) >= 70 and not paragraph.startswith("[úryvek"):
                self.paragraphs.append(paragraph)
            self.current = None

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_data(self, data):
        if self.current is not None and not self.ignored:
            self.current.append(data)


def web_article(row, topic):
    page = ArticleText()
    page.feed(read_article(row["url"]))
    query = PreparedQuery(topic)
    paragraphs = [(token_overlap_relevance(query, text), index, text)
                  for index, text in enumerate(page.paragraphs)]
    best = sorted(paragraphs, key=lambda match: (-match[0], match[1]))[:3]
    excerpt = " ".join(text for score, _, text in sorted(best, key=lambda match: match[1]) if score > 0)
    if not excerpt:
        return None
    article = result("Web (článek)", row["url"], row["title"], excerpt, page.published or row["date"],
                     origin=row.get("origin"))
    if article:
        article["date_source"] = "stránka" if page.published else "index"
    return article


def reddit(topic, start, end, community=""):
    days = (date.fromisoformat(end) - date.fromisoformat(start)).days
    params = {"q": topic, "sort": "top", "limit": 20,
              "t": "month" if days <= 30 else "year"}
    if community:
        if not re.fullmatch(r"[A-Za-z0-9_]{2,21}", community):
            raise ValueError("Neplatná komunita Reddit")
        data = request("reddit-community", {**params, "restrict_sr": "on"},
                       path_parts={"community": community})
    else:
        data = request("reddit", params)
    items = records(data["data"]["children"])
    rows = []
    for entry in items:
        row = entry.get("data")
        if not isinstance(row, dict):
            continue
        permalink = row.get("permalink")
        if not isinstance(permalink, str) or not re.fullmatch(
            r"/r/[A-Za-z0-9_]{2,21}/comments/[a-z0-9]+/(?:[A-Za-z0-9_%-]+/)?", permalink,
        ):
            continue
        rows.append(result("Reddit", "https://www.reddit.com" + permalink,
                           row.get("title"), row.get("selftext"), row.get("created_utc"), row.get("score"),
                           author=row.get("author"), kind="vlákno",
                           origin=origin_id(row.get("url")) if row.get("is_self") is False else ""))
    return rows


def reddit_comments(parent):
    path = urlsplit(parent["url"]).path
    match = re.fullmatch(r"(/r/[A-Za-z0-9_]{2,21}/comments/([a-z0-9]{1,16})/)(?:[A-Za-z0-9_%-]+/)?", path)
    if not match:
        return []
    prefix, thread = match.groups()
    data = request("reddit-comments", {"sort": "top", "limit": 8, "depth": 1},
                   path_parts={"thread": thread})
    if len(data) != 2 or not isinstance(data[1], dict):
        raise SourceError("Neočekávaný formát komentářů Reddit")
    rows = []
    for entry in records(data[1]["data"]["children"])[:8]:
        comment = entry.get("data")
        if not isinstance(comment, dict) or entry.get("kind") != "t1":
            continue
        ident, body = comment.get("id"), plain(comment.get("body"), 550)
        if (not isinstance(ident, str) or not re.fullmatch(r"[a-z0-9]{1,16}", ident)
                or not body or body in {"[deleted]", "[removed]", "[úryvek vyřazen bezpečnostním filtrem]"}):
            continue
        rows.append(result("Reddit", f"https://www.reddit.com{prefix}_/{ident}/",
                           parent["title"], body, comment.get("created_utc"), comment.get("score"),
                           author=comment.get("author"), kind="komentář", origin=parent.get("origin", ""),
                           headline_url=f"https://www.reddit.com{prefix}"))
    return rows


def reddit_index(topic, start, end):
    data = request("reddit-index", {
        "query": f'site:reddit.com inurl:comments "{topic}"',
        "count": 10, "freshness": f"{start}to{end}", "safesearch": "strict",
    })
    rows = []
    for row in records(data["results"]["web"]):
        url = row.get("url")
        if not isinstance(url, str):
            continue
        match = re.fullmatch(r"https://(?:www\.)?reddit\.com(/r/[A-Za-z0-9_]+/comments/[a-z0-9]+)(?:/[^?#]*)?(?:[?#].*)?", url)
        if match:
            rows.append(result("Reddit (webový index)", "https://www.reddit.com" + match[1] + "/",
                               row.get("title"), row.get("description"), row.get("page_age")))
    return rows


def hn(topic, start, end, comments=False):
    since = int(datetime.fromisoformat(start).replace(tzinfo=timezone.utc).timestamp())
    until = int((datetime.fromisoformat(end).replace(tzinfo=timezone.utc) + timedelta(days=1)).timestamp())
    data = request("hn", {"query": topic, "tags": "comment" if comments else "story",
                          "numericFilters": f"created_at_i>={since},created_at_i<{until}",
                          "hitsPerPage": 15 if comments else 25})
    return [result("Hacker News", f"https://news.ycombinator.com/item?id={row['objectID']}",
                   row.get("story_title") if comments else row.get("title"),
                   row.get("comment_text") if comments else row.get("story_text"),
                   row.get("created_at"), row.get("points"), author=row.get("author"),
                   kind="komentář" if comments else "vlákno",
                   origin=origin_id(row.get("story_url") if comments else row.get("url")),
                   headline_url=f"https://news.ycombinator.com/item?id={row.get('story_id')}" if comments else "")
            for row in records(data["hits"]) if str(row.get("objectID", "")).isdigit()
            and (not comments or (isinstance(row.get("comment_text"), str) and row["comment_text"].strip()))]


def github(topic, start, end):
    data = request("github", {"q": f'"{topic}" pushed:{start}..{end}', "sort": "updated", "per_page": 20})
    return [result("GitHub", row.get("html_url"), row.get("full_name"), row.get("description"),
                   row.get("pushed_at"), row.get("stargazers_count")) for row in records(data["items"])]


def polymarket(topic, start, end):
    data = request("polymarket", {"q": topic, "limit_per_type": 10, "search_tags": "false", "search_profiles": "false"})
    rows = []
    for row in records(data.get("events") or []):
        if not re.fullmatch(r"[a-z0-9-]+", str(row.get("slug", ""))):
            continue
        prices = []
        for market in records(row.get("markets") or [])[:3]:
            if market.get("closed") is not False:
                continue
            outcomes, quote = market.get("outcomes"), market.get("outcomePrices")
            try:
                outcomes = json.loads(outcomes) if isinstance(outcomes, str) else outcomes
                quote = json.loads(quote) if isinstance(quote, str) else quote
                probability = float(quote[0])
            except (TypeError, ValueError, IndexError, KeyError):
                continue
            if isinstance(outcomes, list) and outcomes and outcomes[0] == "Yes" and 0 <= probability <= 1:
                changes = []
                for period, key in (("24 h", "oneDayPriceChange"), ("7 d", "oneWeekPriceChange"),
                                    ("30 d", "oneMonthPriceChange")):
                    value = market.get(key)
                    if type(value) in {int, float} and -1 <= value <= 1:
                        changes.append(f"{period} {value * 100:+.1f} p. b.")
                evolution = f", hlášená změna {', '.join(changes)}" if changes else ""
                prices.append(f'{plain(market.get("question"), 110)} (tržní cena Ano: {probability:.0%}{evolution})')
        summary = " ".join(prices) or plain(row.get("description"), 550)
        published = row.get("creationDate") or row.get("createdAt")
        observed = end if prices else published
        if prices and published:
            summary += f" Datum vytvoření události: {plain(published, 10)}."
        rows.append(result("Polymarket", f"https://polymarket.com/event/{row['slug']}", row.get("title"),
                           summary, observed, context=True))
    return rows


def kalshi(topic, start, end):
    query = PreparedQuery(topic)
    data = request("kalshi", {"status": "open", "with_nested_markets": "true", "limit": 35})
    rows = []
    for event in records(data["events"]):
        title = plain(event.get("title"), 230)
        if token_overlap_relevance(query, title + " " + plain(event.get("sub_title"), 180)) < 0.25:
            continue
        ticker = event.get("event_ticker")
        if not isinstance(ticker, str) or not re.fullmatch(r"[A-Z0-9-]{1,60}", ticker):
            continue
        quotes = []
        for market in records(event.get("markets") or [])[:3]:
            price = market.get("last_price_dollars")
            try:
                price = float(price)
            except (TypeError, ValueError):
                continue
            if market.get("status") in {"active", "open"} and 0 < price < 1:
                quotes.append(f"{plain(market.get('title'), 100)} (poslední cena Ano: {price:.0%})")
        if quotes:
            rows.append(result("Kalshi", f"https://external-api.kalshi.com/trade-api/v2/events/{ticker}",
                               title, " ".join(quotes), end))
    return rows


def arxiv(topic, start, end):
    window = start.replace("-", "") + "0000 TO " + end.replace("-", "") + "2359"
    data = request("arxiv", {"search_query": f'all:"{topic}" AND submittedDate:[{window}]',
                             "sortBy": "submittedDate", "max_results": 15}, xml=True)
    if b"\x00" in data or b"<!DOCTYPE" in data.upper() or b"<!ENTITY" in data.upper():
        raise SourceError("Zakázaná deklarace XML")
    namespace = {"a": "http://www.w3.org/2005/Atom"}
    return [result("arXiv", (row.findtext("a:id", "", namespace)).replace("http://arxiv.org/", "https://arxiv.org/", 1),
                   row.findtext("a:title", "", namespace), row.findtext("a:summary", "", namespace),
                   row.findtext("a:published", "", namespace))
            for row in ET.fromstring(data).findall("a:entry", namespace)[:15]]


def yahoo(topic, start, end):
    data = request("yahoo", {"q": topic, "quotesCount": 0, "newsCount": 10})
    return [result("Yahoo Finance", row.get("link"), row.get("title"), "", row.get("providerPublishTime"))
            for row in records(data["news"])]


def stocktwits(topic, start, end):
    symbol = re.search(r"\$([A-Za-z]{1,5})(?!\w)", topic)
    if not symbol and re.fullmatch(r"[A-Z]{1,5}", topic):
        symbol = re.fullmatch(r"([A-Z]{1,5})", topic)
    if not symbol:
        raise SourceError("Pro přímé vyhledávání zadejte ticker $SYMBOL")
    data = request("stocktwits", path_parts={"symbol": symbol[1].upper()})
    return [result("StockTwits", f"https://stocktwits.com/message/{row['id']}", "", row.get("body"),
                   row.get("created_at")) for row in records(data["messages"]) if str(row.get("id", "")).isdigit()]


def youtube(topic, start, end, key):
    if not key:
        raise SourceError("Chybí volitelný klíč YouTube")
    data = request("youtube", {"q": topic, "type": "video", "part": "snippet", "maxResults": 10,
                               "publishedAfter": f"{start}T00:00:00Z", "publishedBefore": f"{end}T23:59:59Z"},
                   header=("X-Goog-Api-Key", key))
    rows = []
    for row in records(data["items"]):
        ident, snippet = row["id"]["videoId"], row["snippet"]
        if isinstance(ident, str) and re.fullmatch(r"[A-Za-z0-9_-]{11}", ident):
            rows.append(result("YouTube", f"https://www.youtube.com/watch?v={ident}", snippet.get("title"),
                               snippet.get("description"), snippet.get("publishedAt")))
    return rows


def x_search(provider, key, topic, start, end, page_size, cursor="", *, handles=()):
    terms = f'"{topic}"'
    if topic.casefold() == "solana":
        terms = '("Solana" OR "$SOL")'
    verified = [handle for handle in handles[:3] if re.fullmatch(r"[A-Za-z0-9_]{1,15}", handle)]
    if verified:
        terms += " (" + " OR ".join(f"from:{handle}" for handle in verified) + ")"
    query = f"{terms} {x_date_filters(start, end)}"
    if provider == "twitterapi":
        since = int(datetime.fromisoformat(start).replace(tzinfo=timezone.utc).timestamp())
        until = int(datetime.combine(date.fromisoformat(end) + timedelta(days=1), datetime.min.time(), timezone.utc).timestamp())
        query = f"{terms} since_time:{since} until_time:{until}"
        data = request(provider, {"query": query, "queryType": "Latest", "cursor": cursor},
                       header=("X-API-Key", key))
        raw = data["tweets"]
    elif provider == "xquik":
        params = {"q": query, "queryType": "Latest", "limit": page_size}
        if cursor:
            params["cursor"] = cursor
        data = request(provider, params, header=("X-API-Key", key))
        raw = data["tweets"]
    else:
        data = request(provider, header=("Authorization", f"Bearer {key}"),
                       body={"searchTerms": [query], "sortBy": "Latest", "next_cursor": cursor})
        if data.get("code") != 200:
            raise SourceError("TwexAPI odmítlo vyhledávání")
        raw = data["data"]
    if not isinstance(raw, list):
        raise SourceError("Neočekávaný formát výsledků X")
    if len(raw) > page_size:
        raise SourceError("Poskytovatel překročil dokumentovaný limit stránky")
    rows = []
    for row in records(raw):
        ident = str(row.get("tweet_id") or row.get("tweetId") or row.get("id") or "")
        if re.fullmatch(r"[0-9]{1,20}", ident):
            author = row.get("author") or row.get("user")
            author = author if isinstance(author, dict) else {}
            metrics = {
                "likes": first_int(row, "favorite_count", "likeCount", "like_count"),
                "reposts": first_int(row, "retweetCount", "retweet_count"),
                "replies": first_int(row, "replyCount", "reply_count"),
                "followers": first_int(author, "followers", "followersCount", "followers_count"),
            }
            rows.append(result("X", f"https://x.com/i/status/{ident}", "",
                               row.get("full_text") or row.get("fullText") or row.get("text"),
                               row.get("created_at_datetime") or row.get("created_at") or row.get("createdAt"),
                               metrics["likes"], author=author.get("userName") or author.get("username")
                               or author.get("screen_name") or row.get("screen_name"),
                               kind="příspěvek", metrics=metrics))
    next_cursor = None
    if data.get("has_next_page") is True:
        candidate = data.get("next_cursor")
        if isinstance(candidate, str) and re.fullmatch(r"[!-~]{1,2048}", candidate):
            next_cursor = candidate
        else:
            next_cursor = ""
    return rows, len(raw), next_cursor


def first_int(values, *fields):
    return next((values[field] for field in fields if type(values.get(field)) is int), None)
