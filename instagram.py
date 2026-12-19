"""Instagram publishing via the Graph API (works with Facebook-login and Instagram-login tokens)."""
import os
import time

import requests



def _base():
    """Tokens starting with EAA come from the Facebook-login route (graph.facebook.com);
    tokens starting with IG come from the Instagram-login route (graph.instagram.com).
    Override with IG_API_HOST in .env if ever needed."""
    host = os.environ.get("IG_API_HOST")
    if host:
        return host.rstrip("/")
    token = os.environ.get("IG_ACCESS_TOKEN", "")
    return "https://graph.facebook.com" if token.startswith("EAA") else "https://graph.instagram.com"


def _cfg():
    return (os.environ["IG_ACCESS_TOKEN"], os.environ["IG_USER_ID"],
            os.environ.get("IG_API_VERSION", "v27.0"))


def _call(method, path, **fields):
    """One API call. Errors never include the URL, so the token cannot leak into logs."""
    token, _, ver = _cfg()
    fields["access_token"] = token
    url = f"{_base()}/{ver}/{path}"
    try:
        if method == "GET":
            r = requests.get(url, params=fields, timeout=60)
        else:
            r = requests.post(url, data=fields, timeout=120)  # token goes in the body
    except requests.RequestException as e:
        raise RuntimeError(f"Network error talking to Instagram ({type(e).__name__})") from None
    try:
        data = r.json()
    except ValueError:
        data = {}
    if r.status_code >= 400 or "error" in data:
        err = data.get("error", {})
        raise RuntimeError(f"Instagram API error {r.status_code}: {err.get('message', r.text[:200])} "
                           f"(code {err.get('code')}, subcode {err.get('error_subcode')})")
    return data


def whoami():
    """Looks up the Instagram account that IG_USER_ID points to."""
    _, uid, _ = _cfg()
    return _call("GET", uid, fields="username")


def wait_ready(container_id, timeout=300, interval=10):
    start = time.time()
    while True:
        status = _call("GET", container_id, fields="status_code").get("status_code")
        if status == "FINISHED":
            return
        if status in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram container {container_id} ended with status {status}")
        if time.time() - start > timeout:
            raise RuntimeError(f"Timed out waiting for container {container_id} (last status {status})")
        time.sleep(interval)


def publish_single(image_url, caption, ai_generated=False):
    _, uid, _ = _cfg()
    fields = {"image_url": image_url, "caption": caption}
    if ai_generated:
        fields["is_ai_generated"] = "true"
    cid = _call("POST", f"{uid}/media", **fields)["id"]
    wait_ready(cid)
    return _call("POST", f"{uid}/media_publish", creation_id=cid)["id"]


def publish_carousel(image_urls, caption, ai_generated=False):
    """Children first (no AI flag on children - Meta rejects it), then the carousel container."""
    _, uid, _ = _cfg()
    children = []
    for i, url in enumerate(image_urls, start=1):
        cid = _call("POST", f"{uid}/media", image_url=url, is_carousel_item="true")["id"]
        wait_ready(cid)
        children.append(cid)
        print(f"    item {i}/{len(image_urls)} ready")
    fields = {"media_type": "CAROUSEL", "children": ",".join(children), "caption": caption}
    if ai_generated:
        fields["is_ai_generated"] = "true"  # carousel container only
    parent = _call("POST", f"{uid}/media", **fields)["id"]
    wait_ready(parent)
    return _call("POST", f"{uid}/media_publish", creation_id=parent)["id"]


def permalink(media_id):
    try:
        return _call("GET", media_id, fields="permalink").get("permalink")
    except Exception:
        return None
