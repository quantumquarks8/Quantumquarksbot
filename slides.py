"""Navy/neon template for @quantumquarks8 posts (1080x1350, 4:5). Zero cost: no AI images.

Cover : full-bleed drawn scene, big white title on top, CTA line at the bottom.
Slides: dark navy canvas, drawn scene fading in, "N. TITLE" on top,
        rounded dark caption box at the bottom, page dots underneath.
Rich text: **cyan words**  and  ==yellow words==  inside any title/body text.
Scenes come from scenes.py; the writer picks one per slide ("visual"), or a keyword match does.
"""
import os
import re
import zlib

from PIL import Image, ImageDraw, ImageFilter, ImageFont

import scenes

W, H = 1080, 1350
NAVY, NAVY_B = (6, 11, 28), (10, 24, 52)
CYAN, YELLOW, WHITE = (40, 225, 245), (255, 230, 50), (255, 255, 255)
MARGIN = 56

_HERE = os.path.dirname(os.path.abspath(__file__))
_FONTS = {"title": ["Title.ttf", "Poppins-ExtraBold.ttf"],
          "body": ["Body.ttf", "Anton-Regular.ttf"],
          "ui": ["UI.ttf", "Poppins-Medium.ttf"]}
_SYSTEM = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
           "C:/Windows/Fonts/arialbd.ttf",
           "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
           "/Library/Fonts/Arial Bold.ttf"]


def font(size, role="title"):
    for name in _FONTS[role]:
        p = os.path.join(_HERE, "fonts", name)
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    for p in _SYSTEM:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


# ---------------- images ----------------
def vertical_gradient(w, h, top, bottom):
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / (h - 1)
        d.line([(0, y), (w, y)], fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    return img


def fade_mask(w, h, top_fade, bottom_fade):
    m = Image.new("L", (w, h), 255)
    d = ImageDraw.Draw(m)
    for y in range(h):
        a = 255
        if y < top_fade:
            a = int(255 * y / top_fade)
        if y > h - bottom_fade:
            a = min(a, int(255 * (h - y) / bottom_fade))
        d.line([(0, y), (w, y)], fill=a)
    return m


def scrim(img, top_h, top_a, bot_h, bot_a):
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for y in range(top_h):
        d.line([(0, y), (img.width, y)], fill=(4, 8, 22, int(top_a * (1 - y / top_h))))
    for y in range(bot_h):
        yy = img.height - 1 - y
        d.line([(0, yy), (img.width, yy)], fill=(4, 8, 22, int(bot_a * (1 - y / bot_h))))
    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")




# ---------------- rich text ----------------
_TOKEN = re.compile(r"(\*\*.+?\*\*|==.+?==)")


def parse_rich(text, base=WHITE):
    words = []
    for part in _TOKEN.split(text):
        if not part:
            continue
        color = base
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            color, part = CYAN, part[2:-2]
        elif part.startswith("==") and part.endswith("==") and len(part) > 4:
            color, part = YELLOW, part[2:-2]
        tokens = [w.replace("**", "").replace("==", "") for w in part.split()]
        tokens = [w for w in tokens if w]
        # punctuation glued right after a highlighted word ("==tunneling==.") stays attached
        if tokens and words and color == base and not part[0].isspace():
            words[-1] = (words[-1][0] + tokens[0], words[-1][1])
            tokens = tokens[1:]
        for w in tokens:
            words.append((w, color))
    return words


def wrap_rich(d, words, f, max_w):
    space = d.textlength(" ", font=f)
    lines, cur, cur_w = [], [], 0.0
    for w, c in words:
        ww = d.textlength(w, font=f)
        add = ww if not cur else space + ww
        if cur and cur_w + add > max_w:
            lines.append(cur)
            cur, cur_w = [(w, c)], ww
        else:
            cur.append((w, c))
            cur_w += add
    if cur:
        lines.append(cur)
    return lines


def fit_rich(d, text, role, max_w, max_h, start, minimum, spacing, base=WHITE, upper=False):
    words = parse_rich(text.upper() if upper else text, base)
    size = start
    while True:
        f = font(size, role)
        lines = wrap_rich(d, words, f, max_w)
        lh = int(size * spacing)
        if len(lines) * lh <= max_h or size <= minimum:
            return f, lines, lh
        size -= 2


def draw_lines(d, cx, y, lines, f, lh, stroke=0):
    space = d.textlength(" ", font=f)
    for line in lines:
        lw = sum(d.textlength(w, font=f) for w, _ in line) + space * (len(line) - 1)
        x = cx - lw / 2
        for w, c in line:
            d.text((x, y), w, font=f, fill=c, stroke_width=stroke, stroke_fill=(0, 0, 0))
            x += d.textlength(w, font=f) + space
        y += lh
    return y


def draw_title(img, text, start=66, max_h=170, y=58):
    d = ImageDraw.Draw(img)
    f, lines, lh = fit_rich(d, text, "title", W - 2 * MARGIN, max_h, start, 38, 1.18, upper=True)
    return draw_lines(d, W / 2, y, lines, f, lh, stroke=2)


def caption_box(img, text, bottom=H - 62, max_h=340):
    """Rounded dark box with centered condensed text. Returns a new image."""
    probe = ImageDraw.Draw(img)
    inner = W - 2 * MARGIN - 2 * 38
    f, lines, lh = fit_rich(probe, text, "body", inner, max_h, 72, 34, 1.2)
    box_h = len(lines) * lh + 2 * 30
    y1, y0 = bottom, bottom - box_h
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(ov).rounded_rectangle([MARGIN, y0, W - MARGIN, y1], radius=34, fill=(5, 9, 22, 218))
    img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
    draw_lines(ImageDraw.Draw(img), W / 2, y0 + 30, lines, f, lh)
    return img


def cta_text(brand):
    return os.environ.get("CTA_TEXT") or f"Save this post & follow **{brand}** for daily brain melts!"


# ---------------- slide types ----------------
def page_dots(img, n, total, y=H - 31):
    """Small progress dots (current one is a cyan pill) under the caption box."""
    if total < 2:
        return
    d = ImageDraw.Draw(img)
    r, gap = 6, 22
    widths = [34 if i == n else 2 * r for i in range(total)]
    x = (W - (sum(widths) + (gap - 2 * r) * (total - 1))) / 2
    for i, wd in enumerate(widths):
        fill = CYAN if i == n else (70, 95, 130)
        d.rounded_rectangle([x, y - r, x + wd, y + r], radius=r, fill=fill)
        x += wd + gap - 2 * r


def _content_canvas(visual, seed):
    bg = vertical_gradient(W, W + 270, NAVY, NAVY_B).crop((0, 0, W, H))
    bg.paste(scenes.draw(visual, W, W, seed), (0, 160), fade_mask(W, W, 220, 300))
    return bg


def render_cover(post, brand, visual, seed):
    img = scrim(scenes.draw(visual, W, H, seed), 520, 215, 420, 225)
    d = ImageDraw.Draw(img)
    f, lines, lh = fit_rich(d, post["hook"], "title", W - 2 * MARGIN, 380, 116, 60, 1.12, upper=True)
    draw_lines(d, W / 2, 62, lines, f, lh, stroke=3)
    cf, clines, clh = fit_rich(d, cta_text(brand), "ui", W - 2 * MARGIN - 40, 170, 44, 30, 1.3)
    draw_lines(d, W / 2, H - 70 - len(clines) * clh, clines, cf, clh, stroke=2)
    return img


def render_content(n, title, body, visual, seed):
    img = _content_canvas(visual, seed)
    img = caption_box(img, body)
    draw_title(img, f"{n}. {title}" if n else title)
    return img


def render_outro(post, brand, visual, seed):
    base = scenes.draw(visual, W, H, seed).filter(ImageFilter.GaussianBlur(16))
    img = scrim(base, 300, 150, 300, 150)
    img = caption_box(img, post["takeaway"], bottom=H - 360, max_h=420)
    draw_title(img, "REMEMBER **THIS**")
    d = ImageDraw.Draw(img)
    cf, clines, clh = fit_rich(d, cta_text(brand), "ui", W - 2 * MARGIN - 40, 190, 44, 30, 1.3)
    draw_lines(d, W / 2, H - 300, clines, cf, clh, stroke=2)
    return img


# ---------------- public entry point ----------------
def choose_visuals(post, fmt):
    """[cover_visual, slide1_visual, ...]: the writer's choice if valid, else a keyword pick.
    Neighbouring slides never share a scene."""
    cover = scenes.normalize(post.get("cover_visual")) or scenes.pick(
        f"{post.get('topic', '')} {post.get('hook', '')}", 0)
    out, prev = [cover], cover
    if fmt == "carousel":
        for i, s in enumerate(post["slides"]):
            v = scenes.normalize(s.get("visual"))
            if not v or v == prev:
                v = scenes.pick(f"{s.get('title', '')} {s.get('body', '')}", i + 1, avoid=prev)
            out.append(v)
            prev = v
    return out


def render_post(post, fmt, out_dir, brand):
    """Draws every slide and saves them as 1080x1350 JPEGs (Instagram's publishing API
    accepts JPEG only). Returns the paths in order."""
    os.makedirs(out_dir, exist_ok=True)
    seed = zlib.crc32(post["topic"].encode())
    visuals = choose_visuals(post, fmt)

    if fmt == "single":
        images = [render_content(0, post["hook"], post["short_answer"], visuals[0], seed)]
    else:
        images = [render_cover(post, brand, visuals[0], seed)]
        for i, s in enumerate(post["slides"], start=1):
            images.append(render_content(i, s["title"], s["body"], visuals[i], seed + i))
        images.append(render_outro(post, brand, visuals[0], seed))
        for i, im in enumerate(images[1:-1], start=1):
            page_dots(im, i, len(images))

    paths = []
    for i, im in enumerate(images, start=1):
        p = os.path.join(out_dir, f"slide_{i:02d}.jpg")
        im.convert("RGB").save(p, "JPEG", quality=92, optimize=True, progressive=False)
        paths.append(p)
    return paths
