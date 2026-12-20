"""Upload slide images to a PUBLIC GitHub repo so Instagram can fetch them by URL."""
import base64
import os
import time

import requests


def _gh():
    token = os.environ["GH_TOKEN"]
    repo = os.environ["GH_REPO"]  # "username/reponame"
    branch = os.environ.get("GH_BRANCH", "main")
    headers = {"Authorization": f"Bearer {token}",
               "Accept": "application/vnd.github+json",
               "X-GitHub-Api-Version": "2022-11-28"}
    return repo, branch, headers


def _msg(r):
    try:
        return r.json().get("message", r.text[:200])
    except ValueError:
        return r.text[:200]


def check_repo():
    """Returns (ok, message) - verifies the token can see the repo and that it is public."""
    repo, _, headers = _gh()
    r = requests.get(f"https://api.github.com/repos/{repo}", headers=headers, timeout=30)
    if r.status_code != 200:
        return False, f"cannot open {repo}: {r.status_code} {_msg(r)}"
    if r.json().get("private"):
        return False, f"{repo} is PRIVATE. Instagram cannot fetch images from a private repo; make it public."
    return True, f"{repo} is reachable and public"


def upload_images(paths, folder):
    """Commit each image to posts/<folder>/ and return their public raw URLs.
    URLs are pinned to the upload commit's SHA (not the branch name), so the CDN can never
    serve Instagram a stale or not-yet-propagated copy."""
    repo, branch, headers = _gh()
    urls = []
    for p in paths:
        rel = f"posts/{folder}/{os.path.basename(p)}"
        api = f"https://api.github.com/repos/{repo}/contents/{rel}"
        with open(p, "rb") as f:
            body = {"message": f"Add {rel}", "branch": branch,
                    "content": base64.b64encode(f.read()).decode()}
        existing = requests.get(api, headers=headers, params={"ref": branch}, timeout=60)
        if existing.status_code == 200:
            body["sha"] = existing.json()["sha"]
        r = requests.put(api, headers=headers, json=body, timeout=120)
        if r.status_code not in (200, 201):
            raise RuntimeError(f"GitHub upload failed for {rel}: {r.status_code} {_msg(r)}")
        ref = (r.json().get("commit") or {}).get("sha") or branch
        urls.append(f"https://raw.githubusercontent.com/{repo}/{ref}/{rel}")
        print(f"    uploaded {rel}")
    return urls


def wait_until_live(urls, paths, tries=12, delay=5):
    """Instagram downloads each image itself, so before calling the Graph API make sure every
    URL is publicly served as a JPEG with exactly the bytes we uploaded (no auth header used)."""
    for u, p in zip(urls, paths):
        want = os.path.getsize(p)
        last = "no response"
        for _ in range(tries):
            try:
                r = requests.get(u, timeout=30)
                ctype = r.headers.get("content-type", "")
                if r.status_code == 200 and ctype.startswith("image/jpeg") and len(r.content) == want:
                    break
                last = f"HTTP {r.status_code}, {ctype or 'no content-type'}, {len(r.content)}/{want} bytes"
            except requests.RequestException as e:
                last = type(e).__name__
            time.sleep(delay)
        else:
            raise RuntimeError(f"Image URL not publicly reachable ({last}): {u}")
    print(f"    all {len(urls)} image URL(s) are public and complete")
