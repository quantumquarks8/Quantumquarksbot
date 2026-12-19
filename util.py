import time
import requests

UA = "QuantumQuarksBot/0.1 (student project; educational Instagram page)"


def request_with_retry(method, url, retries=4, **kwargs):
    """HTTP call with exponential backoff for rate limits (429) and server errors."""
    kwargs.setdefault("timeout", 90)
    for attempt in range(retries):
        try:
            r = requests.request(method, url, **kwargs)
        except (requests.ConnectionError, requests.Timeout):
            if attempt == retries - 1:
                raise
            time.sleep(3 * 2 ** attempt)
            continue
        if r.status_code in (429, 500, 502, 503, 504):
            wait = 3 * 2 ** attempt
            print(f"  [{r.status_code}] {url.split('?')[0]} - retrying in {wait}s")
            time.sleep(wait)
            continue
        r.raise_for_status()
        return r
    raise RuntimeError(f"Gave up after {retries} tries: {url.split('?')[0]}")
