"""Downloads the free (SIL Open Font License) Google Fonts used by the template into ./fonts"""
import os
import requests

BASE = "https://raw.githubusercontent.com/google/fonts/main/ofl/"
FILES = {
    "Poppins-ExtraBold.ttf": "poppins/Poppins-ExtraBold.ttf",   # titles
    "Poppins-Medium.ttf": "poppins/Poppins-Medium.ttf",         # small text / CTA
    "Anton-Regular.ttf": "anton/Anton-Regular.ttf",             # condensed caption text
}
os.makedirs("fonts", exist_ok=True)
for name, path in FILES.items():
    dest = os.path.join("fonts", name)
    if os.path.exists(dest):
        print("have", name)
        continue
    r = requests.get(BASE + path, timeout=60)
    if r.status_code == 200:
        with open(dest, "wb") as f:
            f.write(r.content)
        print("downloaded", name)
    else:
        print("FAILED", name, r.status_code)
