import json
import os
import re

from scenes import SCENES
from util import request_with_retry

SYSTEM = (
    "You write Instagram posts for @quantumquarks8, a page that explains the science "
    "behind everyday things and everyday technology. Audience: curious general public, "
    "including teenagers. Tone: punchy, friendly, a little wonder ('brain melts'), never "
    "condescending. Accuracy matters more than flair: use only facts supported by the "
    "SOURCE TEXT or by well-established textbook science. Never invent numbers, studies "
    "or quotes. Keep the punchy tone but avoid popular-science myths and misleading "
    "shortcuts (for example, quantum tunneling is NOT teleportation). When you simplify, "
    "keep it correct rather than cute."
)


def _parse_json(text):
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    return json.loads(text)


def _call(prompt, temperature=0.7):
    key = os.environ["GEMINI_API_KEY"]
    model = os.environ["GEMINI_MODEL"]  # set in .env; free model IDs change often
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = {
        "systemInstruction": {"parts": [{"text": SYSTEM}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": temperature,
                             "responseMimeType": "application/json"},
    }
    r = request_with_retry("POST", url, json=body, headers={
        "x-goog-api-key": key, "Content-Type": "application/json"})
    parts = r.json()["candidates"][0]["content"]["parts"]
    text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
    return _parse_json(text)


# ---------- Step 1: choose a topic ----------
def pick_topic(history):
    avoid = "; ".join(history[-60:]) or "none yet"
    prompt = f"""Suggest ONE topic for the page: either an everyday phenomenon people notice
but rarely understand, or an everyday technology (phone, wifi, microwave, screen, battery...)
whose hidden science is surprising. It needs a clear physics, chemistry or biology
explanation that fits in 4 short slides.
Do NOT repeat these already-covered topics: {avoid}

Return JSON only:
{{"topic": "<catchy plain-language title>",
  "wiki_query": "<title of the Wikipedia article that explains the underlying science>"}}"""
    return _call(prompt, temperature=1.0)


# ---------- Step 2: write the post ----------
def _check_post(p, fmt):
    # "visual" / "cover_visual" are optional: slides.py picks a scene by keyword if missing
    need = ["topic", "hook", "short_answer", "slides", "takeaway", "caption", "hashtags"]
    missing = [k for k in need if k not in p]
    if missing:
        raise ValueError(f"missing keys: {missing}")
    if fmt == "carousel":
        if not 3 <= len(p["slides"]) <= 5:
            raise ValueError("carousel needs 3-5 slides")
        for s in p["slides"]:
            if not all(k in s for k in ("title", "body")):
                raise ValueError("slide missing title/body")
    return p


def write_post(topic, facts, fmt):
    if facts:
        source = f"SOURCE TEXT (Wikipedia: {facts['title']}):\n{facts['text']}"
    else:
        source = "SOURCE TEXT: none found. Use only well-established textbook science."
    n = 4 if fmt == "carousel" else 0
    visuals = " | ".join(SCENES)
    prompt = f"""Topic: {topic}
Format: {fmt}

{source}

Write the post as JSON with exactly these keys:
{{
 "topic": "short plain-language topic",
 "hook": "punchy cover title, max 6 words (bold statement or question)",
 "short_answer": "the answer in 2 short sentences, max 35 words; may highlight 1-2 phrases",
 "slides": [{{
    "title": "max 4 words, no numbering (numbers are added automatically)",
    "body": "max 30 words, simple words, highlight 1-2 key phrases",
    "visual": "the drawn illustration that best fits THIS slide, exactly one of: {visuals}"}}],
 "takeaway": "one memorable sentence, max 20 words",
 "caption": "friendly Instagram caption, max 110 words, ends with a question to the reader",
 "hashtags": ["8 to 12 relevant hashtags without spaces"],
 "cover_visual": "illustration for the cover, exactly one of: {visuals}"
}}
Highlight markup (use sparingly, it is rendered as colored words): **double asterisks** = cyan,
==double equals== = yellow. Titles may highlight one short phrase in cyan.
"slides" must have exactly {n} items (empty list if 0). Flow: what you see -> why it
happens -> the key idea -> why it matters to the reader. Do not state a number unless it
appears in the SOURCE TEXT. Give neighbouring slides different visuals.
Visual meanings: atom=atoms/quantum, waves=waves/energy, circuit=chips/electronics,
lattice=molecules/materials, prism=light/colour, ripples=sound/radio/wifi,
field=electric or magnetic fields, chart=measurements/comparisons, phone=screens/devices,
helix=biology/DNA."""
    last = None
    for _ in range(2):
        try:
            return _check_post(_call(prompt), fmt)
        except (ValueError, KeyError, json.JSONDecodeError) as e:
            last = e
    raise RuntimeError(f"Model returned an invalid post twice: {last}")


# ---------- Step 3: fact-check pass (the 'agentic' loop) ----------
def review_post(post, facts, fmt):
    source = facts["text"] if facts else "(no source text; use textbook science)"
    prompt = f"""You are a careful science fact-checker. Check this draft Instagram post
against the SOURCE TEXT and well-established science. Find statements that are wrong,
misleading, oversimplified into a myth, or unsupported (especially numbers and words like
'teleport', 'infinite', 'always'). Fix them while keeping the punchy tone, the same length
limits and the **cyan** / ==yellow== highlight markers.

SOURCE TEXT:
{source}

DRAFT (JSON):
{json.dumps(post, ensure_ascii=False)}

Return JSON only: {{"issues": ["short description of each problem found, or empty list"],
"confidence": "high | medium | low",
"post": <the full corrected post using the same keys>}}
Use confidence "high" ONLY if every factual claim in your corrected post is supported by the
SOURCE TEXT or is standard textbook science you are certain of. If any claim is uncertain,
disputed, or you could not verify it, use "medium" or "low"."""
    try:
        out = _call(prompt, temperature=0.2)
        conf = str(out.get("confidence", "low")).strip().lower()
        return _check_post(out["post"], fmt), out.get("issues", []), conf
    except Exception as e:  # keep the draft if review fails
        return post, [f"(review skipped: {e})"], "low"
