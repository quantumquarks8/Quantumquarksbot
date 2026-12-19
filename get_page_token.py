"""Turn a short-lived Facebook user token into a long-lived PAGE token that does not expire.

Run:  python get_page_token.py
You paste three values (typing is hidden). Nothing is saved; copy the final token yourself.
"""
import getpass
import os
import sys

import requests
from dotenv import load_dotenv

G = "https://graph.facebook.com"
V = os.environ.get("IG_API_VERSION", "v27.0")


def get(path, **params):
    try:
        r = requests.get(f"{G}/{V}/{path}", params=params, timeout=60)
    except requests.RequestException as e:
        sys.exit(f"Network error ({type(e).__name__}).")  # never print the URL: it contains secrets
    data = r.json() if r.content else {}
    if r.status_code >= 400 or "error" in data:
        sys.exit(f"Facebook said no: {data.get('error', {}).get('message', r.status_code)}")
    return data


def main():
    load_dotenv()
    print("Find these in Meta dashboard (App settings > Basic) and Graph API Explorer.\n")
    app_id = input("App ID: ").strip()
    app_secret = getpass.getpass("App Secret (hidden): ").strip()
    short = getpass.getpass("Short-lived user token from Graph API Explorer (hidden): ").strip()

    print("\n1) Exchanging for a long-lived user token...")
    long_user = get("oauth/access_token", grant_type="fb_exchange_token", client_id=app_id,
                    client_secret=app_secret, fb_exchange_token=short)["access_token"]

    print("2) Looking up your Pages...")
    pages = get("me/accounts", access_token=long_user,
                fields="id,name,access_token,instagram_business_account").get("data", [])
    if not pages:
        sys.exit("No Pages found. The token needs pages_show_list and pages_read_engagement, and the "
                 "Facebook account must manage the Page linked to your Instagram.")

    want = os.environ.get("IG_USER_ID")
    chosen = None
    for p in pages:
        ig = (p.get("instagram_business_account") or {}).get("id")
        print(f"   - {p['name']}  (Page id {p['id']}, Instagram id {ig})")
        if ig and ig == want:
            chosen = p
    if not chosen:
        if len(pages) == 1:
            chosen = pages[0]
        else:
            idx = int(input("Which Page is linked to @quantumquarks8? Enter its number (1,2,...): ")) - 1
            chosen = pages[idx]
    page_token = chosen["access_token"]

    print("3) Checking the token...")
    info = get("debug_token", input_token=page_token, access_token=f"{app_id}|{app_secret}")["data"]
    exp = info.get("expires_at", None)
    print(f"   type: {info.get('type')}   valid: {info.get('is_valid')}")
    print(f"   expires_at: {'NEVER' if exp == 0 else exp}")
    print(f"   scopes: {', '.join(info.get('scopes', []))}")
    need = {"instagram_basic", "instagram_content_publish"}
    missing = need - set(info.get("scopes", []))
    if missing:
        print(f"   WARNING: missing permissions {sorted(missing)}. Regenerate the Explorer token with them ticked.")

    print("\n=== Your long-lived PAGE token (copy it; this is your new IG_ACCESS_TOKEN) ===")
    print(page_token)
    print("=== Put it in .env AND in the GitHub secret IG_ACCESS_TOKEN. Then clear this window. ===")


if __name__ == "__main__":
    main()
