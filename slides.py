"""Neon template for @quantumquarks8 posts (1080x1350, 4:5).

Cover : full-bleed artwork, big white title on top, CTA line at the bottom.
Slides: dark navy canvas, artwork fading in from the top, "N. TITLE" on top,
        rounded dark caption box at the bottom.
Rich text: **cyan words**  and  ==yellow words==  inside any title/body text.
If an artwork file is missing, a built-in glowing atom scene is drawn instead.
"""
import math
import os
import random
import re
import zlib

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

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
def crop_fill(im, w, h):
    im = im.convert("RGB")
    s = max(w / im.width, h / im.height)
    im = im.resize((int(im.width * s) + 1, int(im.height * s) + 1), Image.LANCZOS)
    left, top = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((left, top, left + w, top + h))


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


def neon_scene(w, h, seed=0):
    """Built-in glowing atom artwork, used when no AI image is available."""
    rnd = random.Random(seed)
    base = Image.new("RGB", (w, h), NAVY)
    glow = ImageOps.invert(Image.radial_gradient("L")).resize((w, h), Image.BICUBIC)
    glow = glow.point(lambda v: int(v * 0.6))
    base = Image.composite(Image.new("RGB", (w, h), (8, 72, 98)), base, glow)

    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    cx, cy, R = w // 2, int(h * 0.5), min(w, h) * 0.36
    for ang in (rnd.choice((0, 15)), 60, 120):
        a = math.radians(ang)
        pts = []
        for t in range(0, 361, 3):
            th = math.radians(t)
            x, y = R * math.cos(th), R * 0.36 * math.sin(th)
            pts.append((cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a)))
        d.line(pts, fill=CYAN + (255,), width=4)
        th = math.radians(rnd.uniform(0, 360))
        x, y = R * math.cos(th), R * 0.36 * math.sin(th)
        ex, ey = cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a)
        d.ellipse([ex - 17, ey - 17, ex + 17, ey + 17], fill=(200, 252, 255, 255))
    d.ellipse([cx - 36, cy - 36, cx + 36, cy + 36], fill=(210, 253, 255, 255))
    for _ in range(110):
        x, y, r = rnd.randrange(w), rnd.randrange(h), rnd.choice((2, 3, 4))
        d.ellipse([x - r, y - r, x + r, y + r], fill=CYAN + (rnd.randint(70, 190),))
    halo = layer.filter(ImageFilter.GaussianBlur(14))
    out = Image.alpha_composite(base.convert("RGBA"), halo)
    out = Image.alpha_composite(out, halo)
    return Image.alpha_composite(out, layer).convert("RGB")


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
def _content_canvas(art, seed):
    bg = vertical_gradient(W, W + 270, NAVY, NAVY_B).crop((0, 0, W, H))
    sq = crop_fill(art if art else neon_scene(W, W, seed), W, W)
    bg.paste(sq, (0, 160), fade_mask(W, W, 220, 300))
    return bg


def render_cover(post, brand, art, seed):
    img = crop_fill(art if art else neon_scene(W, H, seed), W, H)
    img = scrim(img, 520, 215, 420, 225)
    d = ImageDraw.Draw(img)
    f, lines, lh = fit_rich(d, post["hook"], "title", W - 2 * MARGIN, 380, 116, 60, 1.12, upper=True)
    draw_lines(d, W / 2, 62, lines, f, lh, stroke=3)
    cf, clines, clh = fit_rich(d, cta_text(brand), "ui", W - 2 * MARGIN - 40, 170, 44, 30, 1.3)
    draw_lines(d, W / 2, H - 70 - len(clines) * clh, clines, cf, clh, stroke=2)
    return img


def render_content(n, title, body, art, seed):
    img = _content_canvas(art, seed)
    img = caption_box(img, body)
    draw_title(img, f"{n}. {title}" if n else title)
    return img


def render_outro(post, brand, art, seed):
    base = crop_fill(art if art else neon_scene(W, H, seed), W, H).filter(ImageFilter.GaussianBlur(16))
    img = scrim(base, 300, 150, 300, 150)
    img = caption_box(img, post["takeaway"], bottom=H - 360, max_h=420)
    draw_title(img, "REMEMBER **THIS**")
    d = ImageDraw.Draw(img)
    cf, clines, clh = fit_rich(d, cta_text(brand), "ui", W - 2 * MARGIN - 40, 190, 44, 30, 1.3)
    draw_lines(d, W / 2, H - 300, clines, cf, clh, stroke=2)
    return img


# ---------------- public entry point ----------------
def _open(p):
    try:
        return Image.open(p) if p else None
    except Exception:
        return None


def render_post(post, fmt, out_dir, brand, arts=None):
    """arts = [cover_art, slide1_art, slide2_art, ...] (paths or None). Returns JPEG paths.
    Instagram's publishing API accepts JPEG only, so everything is saved as .jpg."""
    os.makedirs(out_dir, exist_ok=True)
    seed = zlib.crc32(post["topic"].encode())
    arts = list(arts or [])
    need = 1 + (len(post["slides"]) if fmt == "carousel" else 0)
    arts += [None] * (need - len(arts))

    if fmt == "single":
        images = [render_content(0, post["hook"], post["short_answer"], _open(arts[0]), seed)]
    else:
        cover_art = _open(arts[0])
        images = [render_cover(post, brand, cover_art, seed)]
        for i, s in enumerate(post["slides"], start=1):
            images.append(render_content(i, s["title"], s["body"], _open(arts[i]), seed + i))
        images.append(render_outro(post, brand, cover_art, seed))

    paths = []
    for i, im in enumerate(images, start=1):
        p = os.path.join(out_dir, f"slide_{i:02d}.jpg")
        im.save(p, "JPEG", quality=95)
        paths.append(p)
    return paths
