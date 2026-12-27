"""Bounded DuckDuckGo HTML search client; never fetches arbitrary URLs."""
from html.parser import HTMLParser
from urllib.error import URLError
from urllib.parse import parse_qs, urlencode, urlparse
from urllib.request import Request, urlopen

SEARCH_ENDPOINT = "https://html.duckduckgo.com/html/"
MAX_RESPONSE_BYTES = 1_000_000
MAX_RESULTS = 5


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


def search_web(query, limit=MAX_RESULTS):
    """Search a fixed provider endpoint with a bounded query and response."""
    if not isinstance(query, str):
        raise SearchError("Search query must be text.")
    query = query.strip()
    if not query or len(query) > 200:
        raise SearchError("Enter a search query between 1 and 200 characters.")
    request = Request(
        SEARCH_ENDPOINT + "?" + urlencode({"q": query}),
        headers={"User-Agent": "SATHI-Personal-AI/0.5"},
    )
    try:
        with urlopen(request, timeout=8) as response:
            if response.status != 200:
                raise SearchError("The search provider returned an error.")
            document = response.read(MAX_RESPONSE_BYTES + 1)
        if len(document) > MAX_RESPONSE_BYTES:
            raise SearchError("Search response was too large.")
        results = parse_search_results(document.decode("utf-8", errors="replace"), limit)
        if not results:
            raise SearchError("No results were found. Try different keywords.")
        return results
    except SearchError:
        raise
    except (URLError, TimeoutError, OSError) as exc:
        raise SearchError("Web search is unavailable. Check your internet connection and try again.") from exc
