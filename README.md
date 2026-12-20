# Quantum Quarks bot (stage 1)

Pipeline: pick topic -> Wikipedia research -> Gemini writes post -> Gemini fact-checks it
-> Pillow draws every slide (navy/neon, 1080x1350, no AI images, zero cost) -> output folder.
Output: `output/<date>-<topic>-<format>/` with slide_XX.jpg, caption.txt, post.json.
Images are JPEG because Instagram's publishing API only accepts JPEG.

## Setup
    python -m venv .venv
    # Windows: .venv\Scripts\activate     Mac/Linux: source .venv/bin/activate
    pip install -r requirements.txt
    python get_fonts.py                       # free Google Fonts (Poppins, Anton) for the template
    copy .env.example .env                    # Mac/Linux: cp .env.example .env   then fill it in

## Try the template with no keys
    python main.py --demo
    python main.py --demo --format single

## Real runs
    python main.py                            # carousel, fresh topic
    python main.py --format single
    python main.py --topic "How does flash memory work?"

## Template notes
- Cover: full-bleed drawn scene, big title, CTA line. Slides: "N. TITLE" on top, scene fading in,
  dark caption box, page dots.
- Scenes (scenes.py): atom, waves, circuit, lattice, prism, ripples, field, chart, phone, helix.
  The writer picks one per slide ("visual"); if it doesn't, a keyword match picks one, and
  neighbouring slides never repeat. Preview them all: `python scenes_preview.py`.
- Highlights: the writer marks **cyan words** and ==yellow words==, rendered automatically.
- CTA text: set CTA_TEXT in .env to change it. BRAND_HANDLE sets the @handle.
- Emoji in titles are not drawn (Pillow needs a colour-emoji font); use them in captions.
- Swap fonts by putting Title.ttf / Body.ttf / UI.ttf into ./fonts.

## Safety
- GEMINI_MODEL: copy a free model ID from Google AI Studio.
- Always read post.json -> fact_check_issues and the caption before posting.
- Never commit .env.

## Stage 2: posting to Instagram
Extra .env values: IG_ACCESS_TOKEN, IG_USER_ID, GH_TOKEN, GH_REPO (see .env.example).

    python publish.py --check                 # tests Instagram + GitHub access, posts nothing
    python main.py --post                     # make a post, show it, ask y/N, then publish
    python publish.py output/<folder>         # publish an already-made post (asks y/N)

- Before anything is uploaded, every slide is checked (JPEG, RGB, 1080x1350, under 8 MB, 2-10 slides)
  and the repo is checked to be public.
- Images are committed to posts/<folder>/ in your PUBLIC GitHub repo. The raw URLs are pinned to the
  upload commit SHA, and each one is fetched (no auth) and must return the exact bytes as image/jpeg
  before the Graph API is called; Instagram downloads them from there.
- Carousels: one container per slide, then the carousel container, then publish.
- posted.json is written after publishing; the bot refuses to post the same folder twice.
- The long-lived Instagram token lasts 60 days; refresh logic comes in stage 3.

## Stage 3: fully automatic daily posting
- `python get_page_token.py` -> turns a short-lived Facebook token into a non-expiring Page token.
- `.github/workflows/daily-post.yml` runs `python main.py --auto` every day (default 19:00 IST).
- `--auto` safety gates (a post is only published if ALL pass; otherwise it is saved as a draft,
  BLOCKED.txt explains why, and the run is marked failed so GitHub emails you):
  fact-check ran, confidence is "high", a Wikipedia source was found, caption/hashtag limits ok,
  at least 3 slides, nothing posted yet today, Instagram token valid (checked before any quota is used).
- Kill switch: repo Settings > Secrets and variables > Actions > Variables > PAUSE_POSTING = true.
- Drafts and posts are kept as a workflow artifact for 14 days (Actions tab > the run > Artifacts).
- Test without posting: Actions tab > Daily post > Run workflow > tick "dry run".
