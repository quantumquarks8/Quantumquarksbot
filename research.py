from urllib.parse import quote
from util import request_with_retry, UA

WIKI_API = "https://en.wikipedia.org/w/api.php"


def wiki_facts(query, max_chars=4500):
    """Find the best-matching Wikipedia article and return its plain text (trimmed)."""
    headers = {"User-Agent": UA}
    r = request_with_retry("GET", WIKI_API, headers=headers, params={
        "action": "query", "list": "search", "srsearch": query,
        "srlimit": 1, "format": "json"})
    hits = r.json().get("query", {}).get("search", [])
    if not hits:
        return None
    title = hits[0]["title"]
    r = request_with_retry("GET", WIKI_API, headers=headers, params={
        "action": "query", "prop": "extracts", "explaintext": 1,
        "exsectionformat": "plain", "titles": title, "format": "json"})
    pages = r.json()["query"]["pages"]
    text = next(iter(pages.values())).get("extract", "")
    if not text:
        return None
    return {
        "title": title,
        "url": "https://en.wikipedia.org/wiki/" + quote(title.replace(" ", "_")),
        "text": text[:max_chars],
    }
