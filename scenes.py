"""Procedural navy/neon illustrations for @quantumquarks8 slides. Zero cost, no API.

Every scene is drawn with Pillow from a seed, so the same post always renders the same way.
    draw(name, w, h, seed) -> RGB image
    pick(text, index)      -> a scene name for a slide (keyword match, else rotate)
"""
import math
import random

from PIL import Image, ImageDraw, ImageFilter, ImageOps

NAVY = (6, 11, 28)
CYAN = (40, 225, 245)
YELLOW = (255, 230, 50)
PALE = (200, 252, 255)

SCENES = ["atom", "waves", "circuit", "lattice", "prism", "ripples", "field", "chart", "phone", "helix"]

# words in a slide that suggest a scene (first match wins, checked in this order)
KEYWORDS = {
    "phone": ["phone", "screen", "touch", "display", "tap", "swipe", "finger", "pixel", "smartphone", "tablet"],
    "field": ["charge", "electric", "magnet", "field", "static", "capacit", "electrode", "current", "voltage", "spark"],
    "circuit": ["chip", "circuit", "transistor", "computer", "processor", "memory", "data", "code", "battery", "silicon"],
    "ripples": ["sound", "noise", "wifi", "wi-fi", "signal", "radio", "antenna", "echo", "vibrat", "bluetooth", "microwave"],
    "helix": ["dna", "gene", "cell", "protein", "body", "brain", "muscle", "blood", "virus", "bacteria", "enzyme"],
    "prism": ["light", "color", "colour", "rainbow", "laser", "lens", "glass", "photon", "sun", "mirror", "reflect", "refract"],
    "lattice": ["molecule", "crystal", "atom", "bond", "water", "ice", "salt", "carbon", "material", "chemical", "metal"],
    "waves": ["wave", "frequency", "ocean", "heat", "energy", "oscillat", "cancel", "interfer"],
    "chart": ["percent", "faster", "speed", "temperature", "measure", "rate", "graph", "more", "less"],
}


def pick(text, index=0, avoid=None):
    """Choose a scene for some slide text. Falls back to rotating through SCENES,
    skipping `avoid` (the previous slide's scene) so neighbours look different."""
    t = (text or "").lower()
    for name, words in KEYWORDS.items():
        if name != avoid and any(w in t for w in words):
            return name
    order = [s for s in SCENES if s != avoid]
    return order[index % len(order)]


def normalize(name):
    name = str(name or "").strip().lower()
    return name if name in SCENES else None


# ---------------- shared helpers ----------------
def _background(w, h, rnd, glow_center=(0.5, 0.5)):
    base = Image.new("RGB", (w, h), NAVY)
    glow = ImageOps.invert(Image.radial_gradient("L")).resize((w, h), Image.BICUBIC)
    gx, gy = int((glow_center[0] - 0.5) * w), int((glow_center[1] - 0.5) * h)
    glow = glow.transform((w, h), Image.AFFINE, (1, 0, -gx, 0, 1, -gy), fillcolor=0)
    glow = glow.point(lambda v: int(v * 0.55))
    base = Image.composite(Image.new("RGB", (w, h), (8, 64, 96)), base, glow)
    stars = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(stars)
    for _ in range(int(w * h / 11000)):
        x, y, r = rnd.randrange(w), rnd.randrange(h), rnd.choice((1, 2, 2, 3))
        d.ellipse([x - r, y - r, x + r, y + r], fill=CYAN + (rnd.randint(40, 150),))
    return Image.alpha_composite(base.convert("RGBA"), stars)


def _finish(bg, layer, blur=14):
    halo = layer.filter(ImageFilter.GaussianBlur(blur))
    out = Image.alpha_composite(bg, halo)
    out = Image.alpha_composite(out, halo)
    return Image.alpha_composite(out, layer).convert("RGB")


def _dot(d, x, y, r, color):
    d.ellipse([x - r, y - r, x + r, y + r], fill=color)


# ---------------- scenes ----------------
def _atom(w, h, rnd, s):
    bg, layer = _background(w, h, rnd), Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    cx, cy, R = w / 2, h / 2, min(w, h) * 0.36
    for ang in (rnd.choice((0, 15)), 60, 120):
        a = math.radians(ang)
        pts = []
        for t in range(0, 361, 3):
            th = math.radians(t)
            x, y = R * math.cos(th), R * 0.36 * math.sin(th)
            pts.append((cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a)))
        d.line(pts, fill=CYAN + (255,), width=max(2, int(4 * s)))
        th = math.radians(rnd.uniform(0, 360))
        x, y = R * math.cos(th), R * 0.36 * math.sin(th)
        _dot(d, cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a), 17 * s, PALE + (255,))
    _dot(d, cx, cy, 36 * s, PALE + (255,))
    return _finish(bg, layer)


def _waves(w, h, rnd, s):
    bg, layer = _background(w, h, rnd), Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    n = 7
    hl = rnd.randrange(n)
    for i in range(n):
        y0 = h * (0.25 + 0.5 * i / (n - 1))
        amp = h * rnd.uniform(0.03, 0.07)
        k = rnd.uniform(1.5, 3.2) * 2 * math.pi / w
        ph = rnd.uniform(0, 6.28)
        pts = [(x, y0 + amp * math.sin(k * x + ph) * math.sin(math.pi * x / w)) for x in range(0, w + 1, 6)]
        col = YELLOW if i == hl else CYAN
        d.line(pts, fill=col + (255 if i == hl else 170,), width=max(2, int((6 if i == hl else 3) * s)))
    return _finish(bg, layer)


def _circuit(w, h, rnd, s):
    bg, layer = _background(w, h, rnd), Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    cx, cy, cs = w / 2, h / 2, min(w, h) * 0.13
    step = int(40 * s) or 1
    lw = max(2, int(3 * s))
    for side in range(4):
        for j in range(-3, 4):
            off = j * cs * 0.28
            if side == 0:
                x, y, dx, dy = cx + off, cy - cs, 0, -1
            elif side == 1:
                x, y, dx, dy = cx + off, cy + cs, 0, 1
            elif side == 2:
                x, y, dx, dy = cx - cs, cy + off, -1, 0
            else:
                x, y, dx, dy = cx + cs, cy + off, 1, 0
            pts = [(x, y)]
            for _ in range(rnd.randint(3, 6)):
                length = step * rnd.randint(1, 4)
                x, y = x + dx * length, y + dy * length
                pts.append((x, y))
                if rnd.random() < 0.5:  # 45-degree jog, then continue outward
                    jog = step * rnd.choice((-1, 1))
                    if dx == 0:
                        x, y = x + jog, y + dy * step
                    else:
                        x, y = x + dx * step, y + jog
                    pts.append((x, y))
            col = YELLOW if rnd.random() < 0.12 else CYAN
            d.line(pts, fill=col + (220,), width=lw, joint="curve")
            _dot(d, x, y, 7 * s, PALE + (255,))
    d.rounded_rectangle([cx - cs, cy - cs, cx + cs, cy + cs], radius=int(14 * s),
                        fill=(10, 30, 60, 255), outline=CYAN + (255,), width=max(2, int(5 * s)))
    d.rounded_rectangle([cx - cs * 0.55, cy - cs * 0.55, cx + cs * 0.55, cy + cs * 0.55],
                        radius=int(8 * s), outline=CYAN + (200,), width=max(1, int(3 * s)))
    return _finish(bg, layer, blur=10)


def _lattice(w, h, rnd, s):
    bg, layer = _background(w, h, rnd), Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    a = 92 * s
    cx, cy, R = w / 2, h / 2, min(w, h) * 0.40
    nodes = []
    for row in range(-8, 9):
        for col in range(-8, 9):
            x = cx + col * a * math.sqrt(3) + (row % 2) * a * math.sqrt(3) / 2
            y = cy + row * a * 1.5
            if math.hypot(x - cx, y - cy) < R:
                nodes.append((x, y))
    hot = set(rnd.sample(range(len(nodes)), min(3, len(nodes))))
    for i, (x1, y1) in enumerate(nodes):
        for (x2, y2) in nodes[i + 1:]:
            if abs(math.hypot(x2 - x1, y2 - y1) - a * math.sqrt(3)) < 2 * s:
                fade = 1 - math.hypot((x1 + x2) / 2 - cx, (y1 + y2) / 2 - cy) / R
                d.line([(x1, y1), (x2, y2)], fill=CYAN + (int(90 + 150 * fade),), width=max(2, int(4 * s)))
    for i, (x, y) in enumerate(nodes):
        fade = 1 - math.hypot(x - cx, y - cy) / R
        if i in hot:
            _dot(d, x, y, 20 * s, YELLOW + (255,))
        else:
            _dot(d, x, y, 13 * s, PALE + (int(120 + 135 * fade),))
    return _finish(bg, layer)


def _prism(w, h, rnd, s):
    bg, layer = _background(w, h, rnd, (0.45, 0.5)), Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    cx, cy, R = w * 0.45, h * 0.52, min(w, h) * 0.2
    tri = [(cx, cy - R), (cx - R * 0.95, cy + R * 0.6), (cx + R * 0.95, cy + R * 0.6)]
    entry = ((tri[0][0] + tri[1][0]) / 2, (tri[0][1] + tri[1][1]) / 2)
    exitp = ((tri[0][0] + tri[2][0]) / 2, (tri[0][1] + tri[2][1]) / 2)
    d.line([(0, cy + R * 0.25), entry], fill=(255, 255, 255, 255), width=max(3, int(8 * s)))
    d.line([entry, exitp], fill=(255, 255, 255, 140), width=max(2, int(5 * s)))
    spectrum = [(255, 70, 90), (255, 150, 40), YELLOW, (90, 240, 120), CYAN, (80, 120, 255), (170, 90, 255)]
    for i, col in enumerate(spectrum):
        ang = math.radians(-2 + i * 5)
        ex, ey = w, exitp[1] + (w - exitp[0]) * math.tan(ang)
        d.line([exitp, (ex, ey)], fill=col + (235,), width=max(3, int(9 * s)))
    d.polygon(tri, fill=(30, 80, 120, 110))
    d.line(tri + [tri[0]], fill=PALE + (255,), width=max(2, int(5 * s)), joint="curve")
    return _finish(bg, layer, blur=12)


def _ripples(w, h, rnd, s):
    bg, layer = _background(w, h, rnd), Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    srcs = [(w * 0.36, h * 0.5), (w * 0.64, h * 0.5)] if rnd.random() < 0.6 else [(w * 0.5, h * 0.5)]
    for k, (sx, sy) in enumerate(srcs):
        for i in range(1, 11):
            r = i * 42 * s
            alpha = int(230 * (1 - i / 11))
            col = YELLOW if (k == 0 and i == 4) else CYAN
            d.ellipse([sx - r, sy - r, sx + r, sy + r], outline=col + (alpha,), width=max(2, int(4 * s)))
        _dot(d, sx, sy, 16 * s, PALE + (255,))
    return _finish(bg, layer)


def _field(w, h, rnd, s):
    bg, layer = _background(w, h, rnd), Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    p, m = (w * 0.32, h * 0.5), (w * 0.68, h * 0.5)
    rr = 34 * s
    n = 16
    for i in range(n):
        th = 2 * math.pi * (i + 0.5) / n
        x, y = p[0] + rr * 1.2 * math.cos(th), p[1] + rr * 1.2 * math.sin(th)
        pts = [(x, y)]
        for _ in range(900):
            ex = ey = 0.0
            for (qx, qy), q in ((p, 1), (m, -1)):
                dx, dy = x - qx, y - qy
                r3 = (dx * dx + dy * dy) ** 1.5 or 1e-9
                ex, ey = ex + q * dx / r3, ey + q * dy / r3
            norm = math.hypot(ex, ey) or 1e-9
            x, y = x + 4 * s * ex / norm, y + 4 * s * ey / norm
            pts.append((x, y))
            if math.hypot(x - m[0], y - m[1]) < rr or not (-50 < x < w + 50 and -50 < y < h + 50):
                break
        d.line(pts, fill=CYAN + (190,), width=max(2, int(3 * s)))
    for (qx, qy), col, sign in ((p, YELLOW, "+"), (m, CYAN, "-")):
        _dot(d, qx, qy, rr, col + (255,))
        L = rr * 0.5
        d.line([(qx - L, qy), (qx + L, qy)], fill=NAVY + (255,), width=max(3, int(7 * s)))
        if sign == "+":
            d.line([(qx, qy - L), (qx, qy + L)], fill=NAVY + (255,), width=max(3, int(7 * s)))
    return _finish(bg, layer, blur=10)


def _chart(w, h, rnd, s):
    bg, layer = _background(w, h, rnd), Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    n = 9
    left, right, base, top = w * 0.18, w * 0.82, h * 0.72, h * 0.28
    bw = (right - left) / n
    vals = [rnd.uniform(0.2, 1.0) for _ in range(n)]
    hl = max(range(n), key=lambda i: vals[i])
    for i, v in enumerate(vals):
        x0 = left + i * bw + bw * 0.18
        col = YELLOW if i == hl else CYAN
        d.rounded_rectangle([x0, base - (base - top) * v, x0 + bw * 0.64, base], radius=int(8 * s),
                            fill=col + (230 if i == hl else 170,))
    d.line([(left - 10 * s, base + 8 * s), (right + 10 * s, base + 8 * s)], fill=PALE + (200,), width=max(2, int(4 * s)))
    pts = [(left + (i + 0.5) * bw, base - (base - top) * vals[i] - 24 * s) for i in range(n)]
    d.line(pts, fill=(255, 255, 255, 220), width=max(2, int(4 * s)), joint="curve")
    for x, y in pts:
        _dot(d, x, y, 7 * s, (255, 255, 255, 255))
    return _finish(bg, layer, blur=10)


def _phone(w, h, rnd, s):
    bg, layer = _background(w, h, rnd), Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    ph = min(w, h) * 0.66
    pw = ph * 0.5
    cx, cy = w / 2, h / 2
    x0, y0, x1, y1 = cx - pw / 2, cy - ph / 2, cx + pw / 2, cy + ph / 2
    d.rounded_rectangle([x0, y0, x1, y1], radius=int(46 * s), fill=(8, 22, 46, 255),
                        outline=PALE + (255,), width=max(3, int(6 * s)))
    pad = 26 * s
    gx0, gy0, gx1, gy1 = x0 + pad, y0 + pad * 2, x1 - pad, y1 - pad * 2
    for i in range(1, 8):
        x = gx0 + (gx1 - gx0) * i / 8
        d.line([(x, gy0), (x, gy1)], fill=CYAN + (90,), width=max(1, int(2 * s)))
    for i in range(1, 14):
        y = gy0 + (gy1 - gy0) * i / 14
        d.line([(gx0, y), (gx1, y)], fill=CYAN + (90,), width=max(1, int(2 * s)))
    tx, ty = gx0 + (gx1 - gx0) * rnd.uniform(0.35, 0.65), gy0 + (gy1 - gy0) * rnd.uniform(0.4, 0.6)
    for i in range(1, 5):
        r = i * 26 * s
        d.ellipse([tx - r, ty - r, tx + r, ty + r], outline=YELLOW + (int(255 * (1 - i / 5)),), width=max(2, int(4 * s)))
    _dot(d, tx, ty, 14 * s, YELLOW + (255,))
    d.rounded_rectangle([cx - pw * 0.15, y0 + pad * 0.7, cx + pw * 0.15, y0 + pad * 1.2],
                        radius=int(8 * s), fill=PALE + (200,))
    return _finish(bg, layer, blur=12)


def _helix(w, h, rnd, s):
    bg, layer = _background(w, h, rnd), Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    cx, amp = w / 2, min(w, h) * 0.17
    top, bot = h * 0.12, h * 0.88
    turns = 2.3
    ph = rnd.uniform(0, 6.28)
    a_pts, b_pts = [], []
    steps = 160
    for i in range(steps + 1):
        y = top + (bot - top) * i / steps
        t = 2 * math.pi * turns * i / steps + ph
        a_pts.append((cx + amp * math.sin(t), y))
        b_pts.append((cx + amp * math.sin(t + math.pi), y))
    for i in range(4, steps, 8):
        col = YELLOW if (i // 8) % 5 == 2 else CYAN
        d.line([a_pts[i], b_pts[i]], fill=col + (180,), width=max(2, int(5 * s)))
    d.line(a_pts, fill=PALE + (255,), width=max(3, int(7 * s)), joint="curve")
    d.line(b_pts, fill=CYAN + (255,), width=max(3, int(7 * s)), joint="curve")
    return _finish(bg, layer)


_DRAW = {"atom": _atom, "waves": _waves, "circuit": _circuit, "lattice": _lattice, "prism": _prism,
         "ripples": _ripples, "field": _field, "chart": _chart, "phone": _phone, "helix": _helix}


def draw(name, w, h, seed=0):
    """Render scene `name` (unknown names fall back to 'atom') at w x h."""
    fn = _DRAW.get(normalize(name) or "atom")
    return fn(w, h, random.Random(seed), min(w, h) / 1080)
