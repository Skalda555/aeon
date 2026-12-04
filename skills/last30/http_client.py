import http.client
import json
import os
import re
import time
from urllib.parse import urlencode, urlsplit

ROUTES = {
    "reddit": ("www.reddit.com", "GET", "/search.json"),
    "reddit-community": ("www.reddit.com", "GET", "/r/{community}/search.json"),
    "reddit-comments": ("www.reddit.com", "GET", "/comments/{thread}.json"),
    "reddit-index": ("api.you.com", "GET", "/v1/agents/search"),
    "web-index": ("api.you.com", "GET", "/v1/agents/search"),
    "hn": ("hn.algolia.com", "GET", "/api/v1/search_by_date"),
    "github": ("api.github.com", "GET", "/search/repositories"),
    "polymarket": ("gamma-api.polymarket.com", "GET", "/public-search"),
    "kalshi": ("external-api.kalshi.com", "GET", "/trade-api/v2/events"),
    "arxiv": ("export.arxiv.org", "GET", "/api/query"),
    "yahoo": ("query1.finance.yahoo.com", "GET", "/v1/finance/search"),
    "stocktwits": ("api.stocktwits.com", "GET", "/api/2/streams/symbol/{symbol}.json"),
    "youtube": ("www.googleapis.com", "GET", "/youtube/v3/search"),
    "twitterapi": ("api.twitterapi.io", "GET", "/twitter/tweet/advanced_search"),
    "xquik": ("xquik.com", "GET", "/api/v1/x/tweets/search"),
    "twexapi": ("api.twexapi.io", "POST", "/twitter/advanced_search/page"),
    "ledger-read": ("api.github.com", "GET", "/repos/{repo}/contents/usage.json"),
    "ledger-write": ("api.github.com", "PUT", "/repos/{repo}/contents/usage.json"),
    "ledger-init": ("api.github.com", "POST", "/repos/{repo}/git/refs"),
}
ARTICLE_PATHS = {
    "openai.com": r"/index/[a-z0-9-]+/?",
    "www.anthropic.com": r"/(?:news|research)/[a-z0-9-]+/?",
    "solana.com": r"/(?:news|developers/guides)/[a-z0-9/-]+/?",
    "www.anza.xyz": r"/blog/[a-z0-9-]+/?",
    "www.bis.org": r"/publ/[a-z0-9_-]+\.htm",
    "blog.cloudflare.com": r"/[a-z0-9-]+/?",
    "www.coinbase.com": r"/institutional/research-insights/research/[a-z0-9/-]+/?",
}
COLLECTOR_KEYS = ("TWITTERAPI_IO_KEY", "TWITTER_API_KEY", "XQUIK_API_KEY", "TWEXAPI_KEY",
                  "YOUTUBE_API_KEY", "LAST30_LEDGER_TOKEN")


class SourceError(Exception):
    def __init__(self, status, code=None):
        super().__init__(status)
        self.code = code


def redact(value, secrets):
    if isinstance(value, str):
        for secret in secrets:
            value = value.replace(secret, "[skryto]")
        return value
    if isinstance(value, list):
        return [redact(item, secrets) for item in value]
    if isinstance(value, dict):
        return {key: redact(item, secrets) for key, item in value.items()}
    return value


def request(route, params=None, *, header=None, body=None, path_parts=None, xml=False):
    host, method, path = ROUTES[route]
    path = path.format(**(path_parts or {}))
    if params:
        path += "?" + urlencode(params)
    headers = {"User-Agent": "Aeon-Last30/1.0", "Accept": "application/json"}
    if route in {"reddit-index", "web-index"}:
        headers["User-Agent"] = "youdotcom-integration/aeonfun-aeon"
    if header:
        headers[header[0]] = header[1]
    if body is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(body).encode()
    raw = response_bytes(host, method, path, headers, body=body)
    if route.startswith("ledger-"):
        secrets = []
    else:
        secrets = [os.environ[key] for key in COLLECTOR_KEYS if os.environ.get(key)]
    if xml:
        for secret in secrets:
            raw = raw.replace(secret.encode(), b"[skryto]")
        return raw
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError):
        raise SourceError("Připojení nebo odpověď selhaly") from None
    if not isinstance(data, list if route == "reddit-comments" else dict):
        raise SourceError("Neočekávaný formát odpovědi")
    return redact(data, secrets)


def article_address(url):
    if not isinstance(url, str) or len(url) > 400:
        return None
    try:
        address = urlsplit(url)
    except ValueError:
        return None
    pattern = ARTICLE_PATHS.get(address.netloc)
    if (url == f"https://{address.netloc}{address.path}" and pattern
            and "//" not in address.path and re.fullmatch(pattern, address.path)):
        return address.netloc, address.path
    return None


def read_article(url):
    address = article_address(url)
    if not address:
        raise SourceError("URL není v povolených veřejných publikačních cestách")
    host, path = address
    raw = response_bytes(host, "GET", path, {"User-Agent": "Aeon-Last30/1.0", "Accept": "text/html"},
                         max_bytes=700_000, html=True)
    return redact(raw.decode("utf-8", errors="replace"),
                  [os.environ[key] for key in COLLECTOR_KEYS if os.environ.get(key)])


def response_bytes(host, method, path, headers, *, body=None, max_bytes=2_000_000, html=False):
    # Direct TLS to a fixed host. HTTPSConnection never follows redirects or uses env proxies.
    conn = http.client.HTTPSConnection(host, timeout=8)
    deadline = time.monotonic() + 15
    try:
        conn.request(method, path, body=body, headers=headers)
        response = conn.getresponse()
        if not 200 <= response.status < 300:
            raise SourceError(f"HTTP {response.status}", response.status)
        if html and response.getheader("Content-Type", "").partition(";")[0].strip().lower() != "text/html":
            raise SourceError("Veřejná stránka neposkytla HTML")
        chunks = bytearray()
        while chunk := response.read1(65536):
            chunks.extend(chunk)
            if len(chunks) > max_bytes or time.monotonic() > deadline:
                raise SourceError("Překročen limit odpovědi")
        return bytes(chunks)
    except (OSError, http.client.HTTPException, ValueError, RecursionError):
        raise SourceError("Připojení nebo odpověď selhaly") from None
    finally:
        conn.close()
