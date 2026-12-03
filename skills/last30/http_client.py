import http.client
import json
import time
from urllib.parse import urlencode

ROUTES = {
    "reddit": ("www.reddit.com", "GET", "/search.json"),
    "hn": ("hn.algolia.com", "GET", "/api/v1/search"),
    "github": ("api.github.com", "GET", "/search/repositories"),
    "polymarket": ("gamma-api.polymarket.com", "GET", "/public-search"),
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


class SourceError(Exception):
    def __init__(self, status, code=None):
        super().__init__(status)
        self.code = code


def request(route, params=None, *, header=None, body=None, path_parts=None, xml=False):
    host, method, path = ROUTES[route]
    path = path.format(**(path_parts or {}))
    if params:
        path += "?" + urlencode(params)
    headers = {"User-Agent": "Aeon-Last30/1.0", "Accept": "application/json"}
    if header:
        headers[header[0]] = header[1]
    if body is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(body).encode()
    # Direct TLS to a fixed host. HTTPSConnection never follows redirects or uses env proxies.
    conn = http.client.HTTPSConnection(host, timeout=8)
    deadline = time.monotonic() + 15
    try:
        conn.request(method, path, body=body, headers=headers)
        response = conn.getresponse()
        if not 200 <= response.status < 300:
            raise SourceError(f"HTTP {response.status}", response.status)
        chunks = bytearray()
        while chunk := response.read1(65536):
            chunks.extend(chunk)
            if len(chunks) > 2_000_000 or time.monotonic() > deadline:
                raise SourceError("Překročen limit odpovědi")
        if xml:
            return bytes(chunks)
        data = json.loads(chunks)
        if not isinstance(data, dict):
            raise SourceError("Neočekávaný formát odpovědi")
        return data
    except (OSError, http.client.HTTPException, ValueError, RecursionError):
        raise SourceError("Připojení nebo odpověď selhaly") from None
    finally:
        conn.close()
