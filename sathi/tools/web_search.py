"""Bounded read-only web search with DuckDuckGo and Bing RSS fallback."""
from html.parser import HTMLParser
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlencode, urlparse
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

SEARCH_ENDPOINT = "https://html.duckduckgo.com/html/"
BING_RSS_ENDPOINT = "https://www.bing.com/search"
MAX_RESPONSE_BYTES = 1_000_000
MAX_RESULTS = 5
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)


class SearchError(ValueError):
    """A safe web search could not be completed."""


class _ResultsParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []
        self.snippets = []
        self.anchor = None
        self.anchor_depth = 0
        self.snippet_depth = 0
        self.snippet_parts = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = attrs.get("class", "").split()
        if tag == "a" and "result__a" in classes:
            self.anchor = [attrs.get("href", ""), []]
            self.anchor_depth = 1
        elif self.anchor is not None and tag == "a":
            self.anchor_depth += 1
        if tag == "div" and "result__snippet" in classes:
            self.snippet_depth = 1
            self.snippet_parts = []
        elif self.snippet_depth and tag == "div":
            self.snippet_depth += 1

    def handle_endtag(self, tag):
        if self.anchor is not None and tag == "a":
            self.anchor_depth -= 1
            if self.anchor_depth == 0:
                self.links.append((self.anchor[0], " ".join("".join(self.anchor[1]).split())))
                self.anchor = None
        if self.snippet_depth and tag == "div":
            self.snippet_depth -= 1
            if self.snippet_depth == 0:
                self.snippets.append(" ".join("".join(self.snippet_parts).split()))

    def handle_data(self, data):
        if self.anchor is not None:
            self.anchor[1].append(data)
        if self.snippet_depth:
            self.snippet_parts.append(data)


def _safe_result_url(href):
    if not href:
        return None
    parsed = urlparse(href)
    if parsed.scheme in ("http", "https") and parsed.hostname and not parsed.username and not parsed.password:
        return href
    if parsed.hostname and parsed.hostname.endswith("duckduckgo.com"):
        target = parse_qs(parsed.query).get("uddg", [""])[0]
        target_parsed = urlparse(target)
        if target_parsed.scheme in ("http", "https") and target_parsed.hostname and not target_parsed.username and not target_parsed.password:
            return target
    if parsed.hostname and parsed.hostname.endswith("bing.com"):
        target = parse_qs(parsed.query).get("url", [""])[0]
        target_parsed = urlparse(target)
        if target_parsed.scheme in ("http", "https") and target_parsed.hostname and not target_parsed.username and not target_parsed.password:
            return target
    return None


def parse_search_results(document, limit=MAX_RESULTS):
    parser = _ResultsParser()
    parser.feed(document)
    results = []
    for index, (href, title) in enumerate(parser.links):
        url = _safe_result_url(href)
        if not title or not url:
            continue
        results.append({
            "title": title[:240],
            "url": url,
            "snippet": parser.snippets[index][:500] if index < len(parser.snippets) else "",
        })
        if len(results) >= min(max(int(limit), 1), MAX_RESULTS):
            break
    return results


def parse_bing_rss(document, limit=MAX_RESULTS):
    """Parse Bing's public RSS search feed; it is unofficial and may change."""
    try:
        root = ET.fromstring(document)
    except ET.ParseError:
        return []
    results = []
    for item in root.findall(".//item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        description = (item.findtext("description") or "").strip()
        url = _safe_result_url(link)
        if not title or not url:
            continue
        results.append({"title": title[:240], "url": url, "snippet": description[:500]})
        if len(results) >= min(max(int(limit), 1), MAX_RESULTS):
            break
    return results


def _read_url(request):
    with urlopen(request, timeout=10) as response:
        status = response.status
        document = response.read(MAX_RESPONSE_BYTES + 1)
    if status != 200:
        raise SearchError(f"Search provider returned HTTP {status}.")
    if len(document) > MAX_RESPONSE_BYTES:
        raise SearchError("Search response was too large.")
    return document


def _duckduckgo_search(query, limit):
    request = Request(
        SEARCH_ENDPOINT + "?" + urlencode({"q": query}),
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Referer": "https://duckduckgo.com/",
        },
    )
    document = _read_url(request)
    results = parse_search_results(document.decode("utf-8", errors="replace"), limit)
    if not results:
        raise SearchError("DuckDuckGo returned no parseable results.")
    return results


def _bing_rss_search(query, limit):
    request = Request(
        BING_RSS_ENDPOINT + "?" + urlencode({"q": query, "format": "rss", "mkt": "en-US"}),
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/rss+xml,application/xml,text/xml;q=0.9,*/*;q=0.8",
        },
    )
    document = _read_url(request)
    results = parse_bing_rss(document, limit)
    if not results:
        raise SearchError("Bing RSS returned no parseable results.")
    return results


def search_web(query, limit=MAX_RESULTS):
    """Search with DuckDuckGo first, then Bing RSS if DDG blocks the request."""
    if not isinstance(query, str):
        raise SearchError("Search query must be text.")
    query = query.strip()
    if not query or len(query) > 200:
        raise SearchError("Enter a search query between 1 and 200 characters.")
    errors = []
    for provider in (_duckduckgo_search, _bing_rss_search):
        try:
            return provider(query, limit)
        except HTTPError as exc:
            errors.append(f"{provider.__name__}: HTTP {exc.code}")
        except (SearchError, URLError, TimeoutError, OSError) as exc:
            errors.append(f"{provider.__name__}: {exc}")
    raise SearchError("All search providers failed. " + " | ".join(errors))
