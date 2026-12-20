"""Quantum Quarks bot: topic -> research -> write -> fact-check -> drawn slides -> (post).
Posts are saved to ./output/<date>-<topic>-<format>/ for review (Instagram upload comes next).

Usage:
  python main.py --demo                      # no keys needed, shows the template
  python main.py                             # carousel, model picks a fresh topic
  python main.py --format single
  python main.py --topic "How does flash memory work?"
  python main.py --post                      # create, then ask approval and post to Instagram
  python main.py --auto                      # unattended: safety gates, then post (daily schedule)
  python main.py --dry-run                   # create everything, never post
"""
import argparse
import datetime
import json
import os
import re
import sys

from dotenv import load_dotenv

HISTORY_FILE = "history.json"
LAST_POST_FILE = "last_post.json"

DEMO_POST = {
    "topic": "Quantum tunneling in your phone",
    "hook": "Physics in your pocket",
    "short_answer": ("Particles act like waves, so they can **tunnel** through a thin barrier. "
                     "Your phone's memory relies on it."),
    "slides": [
        {"title": "Waves, not balls",
         "body": "At the nanoscale, particles behave like **waves** that spread out, "
                 "not like tiny solid balls.",
         "visual": "waves"},
        {"title": "Quantum **tunneling**",
         "body": "A wave doesn't stop dead at a thin barrier. There's a small chance the "
                 "particle shows up on the ==other side==!",
         "visual": "atom"},
        {"title": "Why **you care**",
         "body": "Without quantum tunneling, flash memory couldn't store data. Your phone "
                 "uses this ==quantum effect== to save every photo and text!",
         "visual": "phone"},
    ],
    "takeaway": "Your phone stores your **memories** thanks to a quantum effect called ==tunneling==.",
    "caption": ("Your phone is secretly a quantum machine. Every photo you save depends on "
                "particles tunneling through a thin barrier. Which everyday gadget should we "
                "explain next?"),
    "hashtags": ["#quantumphysics", "#physics", "#science", "#quantumtunneling", "#technology",
                 "#sciencefacts", "#quantumquarks", "#didyouknow"],
    "cover_visual": "atom",
}


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:50]


def load_history():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, encoding="utf-8") as f:
            return json.load(f)
    return []


def save_history(history):
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2, ensure_ascii=False)


def today_utc():
    return datetime.datetime.now(datetime.timezone.utc).date().isoformat()


def posted_today():
    if os.path.exists(LAST_POST_FILE):
        with open(LAST_POST_FILE, encoding="utf-8") as f:
            return json.load(f).get("date") == today_utc()
    return False


def gate_problems(post, facts, issues, confidence, args):
    """Automatic checks that replace the human approval step. Any problem = do NOT post."""
    problems = []
    if args.no_review:
        problems.append("the fact-check pass was disabled")
    if any(str(i).startswith("(review skipped") for i in issues):
        problems.append("the fact-check pass failed to run")
    if confidence != "high":
        problems.append(f"fact-checker confidence is '{confidence}' (needs 'high')")
    if not facts:
        problems.append("no Wikipedia source was found for this topic")
    tags = post.get("hashtags", [])
    caption = post.get("caption", "")
    if len(caption) + sum(len(t) + 2 for t in tags) > 2000:
        problems.append("caption is too long")
    if len(tags) > 30:
        problems.append("more than 30 hashtags")
    if args.format == "carousel" and len(post.get("slides", [])) < 3:
        problems.append("fewer than 3 slides")
    return problems


def main():
    load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("--format", choices=["carousel", "single"], default="carousel")
    ap.add_argument("--topic", help="skip topic picking and use this topic")
    ap.add_argument("--no-review", action="store_true", help="skip the fact-check pass")
    ap.add_argument("--demo", action="store_true", help="offline sample post, no API keys")
    ap.add_argument("--post", action="store_true", help="after creating, ask for approval and post to Instagram")
    ap.add_argument("--yes", action="store_true", help="with --post: skip the approval question")
    ap.add_argument("--auto", action="store_true",
                    help="unattended mode: safety gates, then post without asking (for the daily schedule)")
    ap.add_argument("--dry-run", action="store_true", help="create everything but never post")
    args = ap.parse_args()
    if args.auto:
        args.post = args.yes = True
        if args.demo:
            sys.exit("--auto cannot be combined with --demo")
        if posted_today():
            print("Already posted today (UTC). Nothing to do.")
            return
        import instagram  # fail early, before spending any Gemini quota
        try:
            me = instagram.whoami()
            print(f"Instagram token OK: @{me.get('username')}")
        except Exception as e:
            sys.exit(f"STOP: Instagram token/ID problem, nothing was created. {e}")

    import slides  # imported here so --demo works with only Pillow installed
    brand = os.environ.get("BRAND_HANDLE", "@quantumquarks8")

    facts, issues, confidence = None, [], "n/a"
    if args.demo:
        post = DEMO_POST
        print("Demo mode: using the built-in sample post.")
    else:
        import llm
        import research
        history = load_history()

        if args.topic:
            info = {"topic": args.topic, "wiki_query": args.topic}
        else:
            print("1/4 Picking a fresh topic...")
            info = llm.pick_topic(history)
        print(f"    Topic: {info['topic']}")

        print("2/4 Researching on Wikipedia...")
        facts = research.wiki_facts(info["wiki_query"])
        print(f"    Source: {facts['title']}" if facts else "    No page found, using textbook science only.")

        print("3/4 Writing the post...")
        post = llm.write_post(info["topic"], facts, args.format)

        if not args.no_review:
            print("4/4 Fact-checking the draft...")
            post, issues, confidence = llm.review_post(post, facts, args.format)
            for i in issues:
                print(f"    - {i}")
            print(f"    Fact-checker confidence: {confidence}")

    out_dir = os.path.join("output",
                           f"{datetime.date.today()}-{slugify(post['topic'])}-{args.format}")
    os.makedirs(out_dir, exist_ok=True)

    print("Drawing the slides...")
    paths = slides.render_post(post, args.format, out_dir, brand)

    tags = " ".join(t if t.startswith("#") else "#" + t for t in post["hashtags"])
    with open(os.path.join(out_dir, "caption.txt"), "w", encoding="utf-8") as f:
        f.write(f"{post['caption']}\n\n{tags}\n")
    with open(os.path.join(out_dir, "post.json"), "w", encoding="utf-8") as f:
        json.dump({"post": post, "format": args.format, "source": facts,
                   "fact_check_issues": issues}, f, indent=2, ensure_ascii=False)

    if not args.demo:
        history = load_history()
        history.append(post["topic"])
        save_history(history)

    print(f"\nDone. {len(paths)} image(s) saved in: {out_dir}")

    if args.dry_run:
        print("Dry run: nothing was posted.")
        return

    if args.post:
        if args.demo:
            print("Demo posts are never published.")
            return
        if args.auto:
            problems = gate_problems(post, facts, issues, confidence, args)
            if problems:
                with open(os.path.join(out_dir, "BLOCKED.txt"), "w", encoding="utf-8") as f:
                    f.write("Not posted automatically:\n- " + "\n- ".join(problems) + "\n")
                print("\nBLOCKED - this post was NOT published. Reasons:")
                for p_ in problems:
                    print(f"  - {p_}")
                print(f"The draft is saved in {out_dir} for you to review.")
                sys.exit(2)
        import publish
        media_id = publish.publish_folder(out_dir, auto_yes=args.yes)
        if media_id:
            with open(LAST_POST_FILE, "w", encoding="utf-8") as f:
                json.dump({"date": today_utc(), "media_id": media_id, "topic": post["topic"]}, f)
        elif args.auto:
            sys.exit("Publishing did not complete.")

if __name__ == "__main__":
    main()
