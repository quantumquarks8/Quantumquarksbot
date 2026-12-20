"""Publish a generated post folder to Instagram (with a yes/no approval step).

  python publish.py --check                      # test your tokens, nothing is posted
  python publish.py output/<folder>              # asks for approval, then posts
  python publish.py output/<folder> --yes        # skip the question (for automation)
"""
import argparse
import glob
import json
import os
import sys

from dotenv import load_dotenv


def check():
    import hosting
    import instagram
    ok = True
    try:
        me = instagram.whoami()
        print(f"Instagram OK: @{me.get('username')} (id {me.get('id')}) via {instagram._base()}")
    except Exception as e:
        print(f"Instagram FAILED: {e}")
        ok = False
    try:
        good, msg = hosting.check_repo()
        print(("GitHub OK: " if good else "GitHub FAILED: ") + msg)
        ok = ok and good
    except KeyError as e:
        print(f"GitHub FAILED: missing {e} in .env")
        ok = False
    except Exception as e:
        print(f"GitHub FAILED: {e}")
        ok = False
    return ok


def validate_images(paths, fmt):
    """Problems Instagram would reject (or silently mangle) - checked before anything is uploaded."""
    from PIL import Image
    problems = []
    if fmt == "carousel" and not 2 <= len(paths) <= 10:
        problems.append(f"a carousel needs 2-10 images, found {len(paths)}")
    for p in paths:
        name = os.path.basename(p)
        if os.path.getsize(p) > 8 * 1024 * 1024:
            problems.append(f"{name} is larger than 8 MB")
        try:
            with Image.open(p) as im:
                im.verify()
            with Image.open(p) as im:
                if im.format != "JPEG":
                    problems.append(f"{name} is {im.format}, Instagram needs JPEG")
                if im.size != (1080, 1350):
                    problems.append(f"{name} is {im.size[0]}x{im.size[1]}, expected 1080x1350")
                if im.mode != "RGB":
                    problems.append(f"{name} is {im.mode}, expected RGB")
        except Exception as e:
            problems.append(f"{name} cannot be read ({e})")
    return problems


def publish_folder(folder, auto_yes=False):
    import hosting
    import instagram
    folder = folder.rstrip("/\\")
    posted_marker = os.path.join(folder, "posted.json")
    if os.path.exists(posted_marker):
        print(f"Already posted ({posted_marker}). Delete that file if you really want to post again.")
        return None

    with open(os.path.join(folder, "post.json"), encoding="utf-8") as f:
        meta = json.load(f)
    with open(os.path.join(folder, "caption.txt"), encoding="utf-8") as f:
        caption = f.read().strip()
    paths = sorted(glob.glob(os.path.join(folder, "slide_*.jpg")))
    if not paths:
        print("No slide_XX.jpg files found in that folder.")
        return None
    if len(caption) > 2200:
        print(f"Caption is {len(caption)} characters; Instagram's limit is 2,200. Shorten caption.txt first.")
        return None

    fmt = meta.get("format", "carousel")
    problems = validate_images(paths, fmt)
    if problems:
        print("Not posting - image problems:\n  - " + "\n  - ".join(problems))
        return None
    print(f"\nPost: {meta['post']['topic']}  [{fmt}, {len(paths)} image(s)]")
    print("-" * 60)
    print(caption)
    print("-" * 60)
    issues = meta.get("fact_check_issues") or []
    if issues:
        print("Fact-check notes from the writer:")
        for i in issues:
            print(f"  - {i}")

    if not auto_yes:
        if input("\nPost this to Instagram now? (y/N) ").strip().lower() != "y":
            print("Cancelled. Nothing was posted.")
            return None

    good, msg = hosting.check_repo()
    if not good:
        print(f"Not posting - {msg}")
        return None
    print("Uploading images to GitHub...")
    urls = hosting.upload_images(paths, os.path.basename(folder))
    hosting.wait_until_live(urls, paths)  # every slide must be public BEFORE Instagram is called

    print("Publishing to Instagram...")
    if fmt == "single" or len(urls) == 1:
        media_id = instagram.publish_single(urls[0], caption)
    else:
        media_id = instagram.publish_carousel(urls, caption)

    link = instagram.permalink(media_id)
    with open(posted_marker, "w", encoding="utf-8") as f:
        json.dump({"media_id": media_id, "permalink": link}, f)
    print(f"\nPosted! {link or 'media id ' + media_id}")
    return media_id


if __name__ == "__main__":
    load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", nargs="?")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--yes", action="store_true", help="skip the approval question")
    a = ap.parse_args()
    if a.check:
        sys.exit(0 if check() else 1)
    if not a.folder:
        ap.error("give an output folder, or use --check")
    publish_folder(a.folder, auto_yes=a.yes)
