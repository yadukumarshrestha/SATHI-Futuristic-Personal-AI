from sathi.tools.registry import run_command
from sathi.tools.web_search import SearchError, parse_search_results, search_web


def test_parse_search_results_extracts_title_url_and_snippet():
    html = """
    <div class="result">
      <a class="result__a" href="https://example.com/page">Example <b>Page</b></a>
      <div class="result__snippet">A useful <b>summary</b> here.</div>
    </div>
    """
    assert parse_search_results(html) == [{
        "title": "Example Page",
        "url": "https://example.com/page",
        "snippet": "A useful summary here.",
    }]


def test_parse_search_results_unwraps_duckduckgo_redirect():
    html = """
    <a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.com%2Fnews">News</a>
    <div class="result__snippet">News summary</div>
    """
    assert parse_search_results(html)[0]["url"] == "https://example.com/news"


def test_parse_search_results_rejects_javascript_url():
    html = """
    <a class="result__a" href="javascript:alert(1)">Bad link</a>
    <div class="result__snippet">Ignore</div>
    """
    assert parse_search_results(html) == []


def test_search_rejects_empty_and_oversized_queries_without_network():
    for query in ("", " ", "x" * 201):
        try:
            search_web(query)
        except SearchError:
            pass
        else:
            raise AssertionError("Expected invalid query to be rejected")


def test_search_command_uses_injected_provider():
    def fake_search(query):
        assert query == "Nepal"
        return [{"title": "Example", "url": "https://example.com", "snippet": "Summary"}]

    result = run_command("/search Nepal", web_searcher=fake_search)
    assert "Example" in result
    assert "https://example.com" in result
    assert "Summary" in result


def test_search_command_requires_query():
    assert "ढाँचा" in run_command("/search")
