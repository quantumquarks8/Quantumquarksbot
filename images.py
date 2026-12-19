import base64
import os

from util import request_with_retry

# Matches the look of the existing @quantumquarks8 posts
STYLE = ("premium 3D digital illustration, dark navy background, glowing cyan neon light, "
         "glass and circuit details, soft bloom, high contrast, centered subject, "
         "no text, no letters, no watermark")


def generate(prompt, out_path):
    """Generate one image with Cloudflare Workers AI (free daily allowance).
    Returns the saved path, or None if no Cloudflare keys are set.
    Raises on errors (for example when the daily allowance is used up)."""
    account = os.environ.get("CF_ACCOUNT_ID")
    token = os.environ.get("CF_API_TOKEN")
    if not account or not token:
        return None
    model = os.environ.get("CF_IMAGE_MODEL", "@cf/black-forest-labs/flux-1-schnell")
    url = f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/run/{model}"
    r = request_with_retry("POST", url, headers={"Authorization": f"Bearer {token}"},
                           json={"prompt": f"{prompt}. {STYLE}", "steps": 6})
    data = r.json()
    if not data.get("success", True):
        raise RuntimeError(f"Cloudflare error: {data.get('errors')}")
    with open(out_path, "wb") as f:
        f.write(base64.b64decode(data["result"]["image"]))
    return out_path
