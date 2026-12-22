"""Afterglow's pictures: album covers drawn like record sleeves (a scene, a
title, film grain), the liked-songs cover and the genre tiles of Search.

make_art.py calls covers(); nothing is downloaded. The covers use Inter when
ApkPy has fetched it into ~/.apkpy, and the system's fonts otherwise.
"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = "art"
GRAIN = None        # make_art's random generator, set by covers()

SIZE = 800          # what the app gets
WORK = 1600         # drawn at twice that, then scaled down

INTER = os.path.expanduser("~/.apkpy/fonts/inter/Inter[opsz,wght].ttf")
SANS = (INTER, "C:/Windows/Fonts/segoeuib.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
SERIF = ("C:/Windows/Fonts/georgiai.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf")
SERIF_UPRIGHT = ("C:/Windows/Fonts/georgia.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf")


def hexrgb(value):
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def font(names, size, weight=None):
    for name in names:
        try:
            f = ImageFont.truetype(name, size)
        except OSError:
            continue
        if weight is not None:
            try:
                f.set_variation_by_axes([32, weight])
            except Exception:
                pass
        return f
    return ImageFont.load_default(size)


def vertical(stops, n=WORK):
    """A top-to-bottom gradient: stops = [(t, "#hex"), ...]."""
    t = np.linspace(0, 1, n, dtype=np.float32)
    col = np.stack([np.interp(t, [s[0] for s in stops], [hexrgb(s[1])[c] for s in stops]) for c in range(3)], -1)
    return np.repeat(col[:, None, :], n, axis=1).astype(np.float32)


def radial(cx, cy, r, inner, outer, n=WORK, power=1.0):
    ys, xs = np.mgrid[0:n, 0:n].astype(np.float32) / n
    t = np.clip(np.sqrt((xs - cx) ** 2 + (ys - cy) ** 2) / r, 0, 1) ** power
    a, b = np.array(hexrgb(inner), np.float32), np.array(hexrgb(outer), np.float32)
    return a * (1 - t[..., None]) + b * t[..., None]


def light(arr, cx, cy, r, colour, strength=1.0, n=WORK):
    """Add light (screen-like): a soft round glow."""
    ys, xs = np.mgrid[0:n, 0:n].astype(np.float32) / n
    k = np.exp(-((xs - cx) ** 2 + (ys - cy) ** 2) / (r * r)) * strength
    col = np.array(hexrgb(colour), np.float32)
    return arr + (255 - arr) * (col / 255) * k[..., None]


def img(arr):
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").convert("RGBA")


def layer():
    return Image.new("RGBA", (WORK, WORK), (0, 0, 0, 0))


def glow(lay, radius, strength=1.0):
    """The layer with a blurred copy of itself under it."""
    soft = lay.filter(ImageFilter.GaussianBlur(radius))
    if strength != 1.0:
        a = np.asarray(soft, np.float32)
        a[..., 3] *= strength
        soft = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
    out = layer()
    out.alpha_composite(soft)
    out.alpha_composite(lay)
    return out


def spaced(d, xy, text, f, fill, spacing, anchor="la"):
    """Text with letter spacing (PIL has none)."""
    x, y = xy
    widths = [f.getlength(ch) for ch in text]
    total = sum(widths) + spacing * (len(text) - 1)
    if anchor[0] == "m":
        x -= total / 2
    elif anchor[0] == "r":
        x -= total
    for ch, w in zip(text, widths):
        d.text((x, y), ch, font=f, fill=fill, anchor="l" + anchor[1])
        x += w + spacing


def finish(im, name, grain=5.0, seed=0):
    im = im.convert("RGB").resize((SIZE, SIZE), Image.LANCZOS)
    arr = np.asarray(im, np.float32)
    # The covers take their grain from make_art's generator, 480 px as before,
    # so every picture make_art draws after them comes out the same.
    rng = GRAIN if GRAIN is not None else np.random.default_rng(seed)
    noise = rng.normal(0, grain, (480, 480)).astype(np.float32)
    noise = np.asarray(Image.fromarray(noise, "F").resize((SIZE, SIZE), Image.BILINEAR))
    arr = arr + noise[..., None]
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(os.path.join(OUT, name + ".jpg"), quality=88, optimize=True, progressive=True)


N = WORK


# ---------------------------------------------------------------- Neon Tides
def neon_tides():
    horizon = 0.64
    sky = vertical([(0, "#0E0624"), (0.38, "#3A1260"), (0.6, "#B8306F"), (horizon, "#FF5C8A"),
                    (horizon + 0.001, "#120A2C"), (1, "#05030F")])
    base = img(sky)
    # the sun, cut by stripes in its lower half
    sun = layer()
    cx, cy, r = 0.5 * N, 0.5 * N, 0.25 * N
    grad = vertical([(0, "#FFE58A"), (0.45, "#FFB062"), (0.62, "#FF5C8A"), (1, "#FF5C8A")])
    mask = Image.new("L", (N, N), 0)
    md = ImageDraw.Draw(mask)
    md.ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
    y = cy + 0.02 * N
    gap = 0.006 * N
    while y < cy + r:
        md.rectangle((0, y, N, y + gap), fill=0)
        y += gap + 0.034 * N - (y - cy) * 0.035
        gap *= 1.32
    md.rectangle((0, horizon * N, N, N), fill=0)
    sun = img(grad)
    sun.putalpha(mask)
    base.alpha_composite(glow(sun, 60, 0.9))
    # the sea: the sun's light broken on the water
    sea = layer()
    d = ImageDraw.Draw(sea)
    rng = random.Random("neon")
    y = horizon * N + 0.012 * N
    k = 0
    while y < N:
        w = (0.30 - k * 0.012) * N
        for _ in range(3):
            x = cx + rng.uniform(-0.5, 0.5) * w
            ln = rng.uniform(0.04, 0.16) * N
            col = rng.choice([(255, 92, 138), (255, 176, 98), (124, 230, 255)])
            d.rounded_rectangle((x - ln / 2, y, x + ln / 2, y + 0.006 * N), radius=0.003 * N,
                                fill=col + (int(220 - k * 9),))
        y += 0.018 * N + k * 0.002 * N
        k += 1
    base.alpha_composite(glow(sea, 14, 1.0))
    t = ImageDraw.Draw(base)
    spaced(t, (N / 2, 0.11 * N), "NEON TIDES", font(SANS, int(0.058 * N), 700), (255, 255, 255, 240), 0.012 * N, "ms")
    spaced(t, (N / 2, 0.93 * N), "MARA VALE", font(SANS, int(0.03 * N), 500), (255, 255, 255, 170), 0.012 * N, "ms")
    finish(base, "cover_neon_tides", seed=1)


# ---------------------------------------------------------------- Low Orbit
def low_orbit():
    arr = radial(0.3, 0.25, 1.2, "#0B2744", "#02060F")
    base = img(arr)
    stars = layer()
    d = ImageDraw.Draw(stars)
    rng = random.Random("orbit")
    for _ in range(260):
        x, y = rng.uniform(0, N), rng.uniform(0, N)
        s = rng.choice([1.2, 1.6, 2.2, 2.2, 3.4])
        d.ellipse((x - s, y - s, x + s, y + s), fill=(220, 240, 255, rng.randint(90, 230)))
    base.alpha_composite(glow(stars, 3, 0.8))
    # the planet, lit from the upper left
    pcx, pcy, pr = 0.74 * N, 0.86 * N, 0.5 * N
    ys, xs = np.mgrid[0:N, 0:N].astype(np.float32)
    dx, dy = (xs - pcx) / pr, (ys - pcy) / pr
    rr = dx * dx + dy * dy
    inside = rr <= 1
    dz = np.sqrt(np.clip(1 - rr, 0, 1))
    lx, ly, lz = -0.62, -0.62, 0.48
    lit = np.clip(dx * lx + dy * ly + dz * lz, 0, 1) ** 1.8
    dark, bright = np.array(hexrgb("#041A2C"), np.float32), np.array(hexrgb("#3DE0D0"), np.float32)
    col = dark + (bright - dark) * lit[..., None]
    # bands, like a gas giant seen close
    bands = 0.5 + 0.5 * np.sin((dy * 9 + dx * 2.2) + 0.8 * np.sin(dx * 5))
    col = col * (0.86 + 0.14 * bands[..., None])
    planet = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    a = (np.clip((1 - rr) * pr / 2.0, 0, 1) * 255).astype(np.uint8)
    planet.putalpha(Image.fromarray(a))
    rim = layer()
    ImageDraw.Draw(rim).ellipse((pcx - pr, pcy - pr, pcx + pr, pcy + pr), outline=(140, 255, 240, 200), width=int(0.006 * N))
    rim = rim.filter(ImageFilter.GaussianBlur(10))
    orbit_pts = orbit_points(pcx, pcy)
    back = layer()
    ImageDraw.Draw(back).line(orbit_pts[:361], fill=(255, 255, 255, 60), width=int(0.004 * N))
    base.alpha_composite(back)
    base.alpha_composite(rim)
    base.alpha_composite(planet)
    # an orbit and a small moon on it
    orbit = layer()
    pts = orbit_pts
    ImageDraw.Draw(orbit).line(pts[360:] + [pts[0]], fill=(255, 255, 255, 140), width=int(0.004 * N))
    base.alpha_composite(orbit)
    mx, my = pts[400]
    moon = layer()
    ImageDraw.Draw(moon).ellipse((mx - 0.022 * N, my - 0.022 * N, mx + 0.022 * N, my + 0.022 * N), fill=(255, 250, 235, 255))
    base.alpha_composite(glow(moon, 18, 1.0))
    t = ImageDraw.Draw(base)
    t.text((0.09 * N, 0.12 * N), "Low Orbit", font=font(SANS, int(0.105 * N), 750), fill=(255, 255, 255, 245), anchor="ls")
    spaced(t, (0.092 * N, 0.17 * N), "RADIO  ·  24 H", font(SANS, int(0.03 * N), 500), (190, 235, 255, 190), 0.01 * N, "ls")
    finish(base, "cover_low_orbit", seed=2)


def orbit_points(pcx, pcy):
    pts = []
    c, s = math.cos(math.radians(-16)), math.sin(math.radians(-16))
    for i in range(721):
        t = i / 720 * 2 * math.pi
        x, y = 0.66 * N * math.cos(t), 0.15 * N * math.sin(t)
        pts.append((pcx + x * c - y * s, pcy - 0.08 * N + x * s + y * c))
    return pts


# ---------------------------------------------------------------- Velvet Hour
def velvet_hour():
    ys, xs = np.mgrid[0:N, 0:N].astype(np.float32) / N
    folds = np.sin(xs * 15 + 1.6 * np.sin(ys * 3.2 + xs * 2.0)) * 0.5 + 0.5
    folds = folds ** 1.6
    base_col = vertical([(0, "#1A0420"), (0.55, "#4E0F4F"), (1, "#2A0730")])
    hi = np.array(hexrgb("#C24FA8"), np.float32)
    arr = base_col + (hi - base_col) * (folds * 0.55 * (1 - ys * 0.4))[..., None]
    arr = light(arr, 0.5, -0.05, 0.55, "#FFB8D9", 0.35)
    shade = np.clip(1 - ((xs - 0.5) ** 2 + (ys - 0.45) ** 2) * 1.2, 0.35, 1)
    arr *= shade[..., None]
    base = img(arr)
    t = ImageDraw.Draw(base)
    t.text((N / 2, 0.70 * N), "Velvet", font=font(SERIF, int(0.17 * N)), fill=(250, 232, 214, 250), anchor="ms")
    t.text((N / 2, 0.84 * N), "Hour", font=font(SERIF, int(0.17 * N)), fill=(250, 232, 214, 250), anchor="ms")
    spaced(t, (N / 2, 0.11 * N), "SLOW SONGS  ·  LOW LIGHT", font(SANS, int(0.026 * N), 500), (250, 232, 214, 160), 0.012 * N, "ms")
    finish(base, "cover_velvet_hour", seed=3)


# ---------------------------------------------------------------- After Rain
def after_rain():
    arr = vertical([(0, "#081422"), (1, "#18304A")])
    base = img(arr)
    rng = random.Random("rain")
    bokeh = layer()
    d = ImageDraw.Draw(bokeh)
    for depth, count, rmin, rmax, blur, amin, amax in ((0, 14, 0.07, 0.13, 26, 30, 70),
                                                       (1, 22, 0.03, 0.07, 9, 50, 110),
                                                       (2, 18, 0.008, 0.02, 2, 140, 230)):
        lay = layer()
        d = ImageDraw.Draw(lay)
        for _ in range(count):
            x, y = rng.uniform(-0.05, 1.05) * N, rng.uniform(0.05, 0.72) * N
            r = rng.uniform(rmin, rmax) * N
            col = hexrgb(rng.choice(["#7FD3FF", "#B8A9FF", "#FFD6A5", "#E0F7FF", "#FF9EB5", "#FFD6A5"]))
            d.ellipse((x - r, y - r, x + r, y + r), fill=col + (rng.randint(amin, amax),))
        base.alpha_composite(lay.filter(ImageFilter.GaussianBlur(blur)))
    rain = layer()
    d = ImageDraw.Draw(rain)
    for _ in range(420):
        x, y = rng.uniform(0, N), rng.uniform(0, N)
        ln = rng.uniform(0.025, 0.07) * N
        d.line((x, y, x - ln * 0.18, y + ln), fill=(220, 240, 255, rng.randint(25, 70)), width=2)
    base.alpha_composite(rain)
    drops = layer()
    d = ImageDraw.Draw(drops)
    for _ in range(14):
        x, y = rng.uniform(0, N), rng.uniform(0, N)
        r = rng.uniform(0.006, 0.014) * N
        d.ellipse((x - r, y - r, x + r, y + r), fill=(200, 230, 255, 60), outline=(235, 248, 255, 150), width=2)
        d.ellipse((x - r * 0.45, y - r * 0.55, x - r * 0.1, y - r * 0.2), fill=(255, 255, 255, 200))
    base.alpha_composite(drops)
    shadow = layer()
    sd = ImageDraw.Draw(shadow)
    sd.rectangle((0, 0.72 * N, N, N), fill=(4, 10, 18, 150))
    base.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(80)))
    t = ImageDraw.Draw(base)
    t.text((0.08 * N, 0.86 * N), "After Rain", font=font(SANS, int(0.1 * N), 650), fill=(255, 255, 255, 245), anchor="ls")
    spaced(t, (0.083 * N, 0.92 * N), "MARA VALE", font(SANS, int(0.03 * N), 500), (200, 230, 255, 180), 0.012 * N, "ls")
    finish(base, "cover_after_rain", seed=4)


# ---------------------------------------------------------------- City Lights (Late Night Drive)
def city_lights():
    horizon = 0.56
    arr = vertical([(0, "#03050E"), (horizon - 0.02, "#2A2558"), (horizon, "#5A3A6E"), (horizon + 0.001, "#07070D"), (1, "#0C0C16")])
    base = img(arr)
    rng = random.Random("city")
    city = layer()
    d = ImageDraw.Draw(city)
    x = 0
    while x < N:
        w = rng.uniform(0.03, 0.08) * N
        h = rng.uniform(0.04, 0.2) * N
        d.rectangle((x, horizon * N - h, x + w, horizon * N), fill=(10, 10, 24, 255))
        for wy in np.arange(horizon * N - h + 10, horizon * N - 8, 0.014 * N):
            for wx in np.arange(x + 8, x + w - 8, 0.012 * N):
                if rng.random() < 0.28:
                    d.rectangle((wx, wy, wx + 0.004 * N, wy + 0.005 * N), fill=(255, 214, 140, rng.randint(120, 230)))
        x += w + rng.uniform(0, 0.01) * N
    base.alpha_composite(city)
    vx, vy = 0.5 * N, horizon * N
    road = layer()
    d = ImageDraw.Draw(road)
    d.polygon([(vx - 0.004 * N, vy), (vx + 0.004 * N, vy), (1.25 * N, N), (-0.25 * N, N)], fill=(14, 14, 22, 255))
    for i in range(12):
        t0, t1 = (i / 12) ** 2, ((i + 0.45) / 12) ** 2
        y0, y1 = vy + (N - vy) * t0, vy + (N - vy) * t1
        w0, w1 = 0.002 * N + 0.01 * N * t0, 0.002 * N + 0.01 * N * t1
        d.polygon([(vx - w0, y0), (vx + w0, y0), (vx + w1, y1), (vx - w1, y1)], fill=(230, 230, 240, 150))
    base.alpha_composite(road)
    trails = layer()
    d = ImageDraw.Draw(trails)
    for side, cols in ((-1, [(255, 59, 92), (255, 90, 70)]), (1, [(255, 214, 138), (255, 245, 220)])):
        for k in range(5):
            spread = (0.16 + k * 0.07) * side
            col = cols[k % 2]
            pts = []
            for i in range(80):
                t = (i / 79) ** 1.7
                pts.append((vx + spread * N * t * 1.6 + side * 0.01 * N, vy + (N - vy) * t + 2))
            for i in range(len(pts) - 1):
                w = 1 + (i / 79) ** 2 * 0.022 * N
                d.line((pts[i], pts[i + 1]), fill=col + (230,), width=int(w))
    base.alpha_composite(glow(trails, 22, 1.0))
    base.alpha_composite(light_layer(0.5, horizon, 0.18, "#FF7AA8", 0.4))
    t = ImageDraw.Draw(base)
    f = font(SANS, int(0.13 * N), 850)
    t.text((0.075 * N, 0.17 * N), "LATE NIGHT", font=f, fill=(255, 255, 255, 250), anchor="ls")
    t.text((0.075 * N, 0.30 * N), "DRIVE", font=f, fill=(255, 92, 138, 250), anchor="ls")
    finish(base, "cover_city_lights", seed=5)


def light_layer(cx, cy, r, colour, strength):
    ys, xs = np.mgrid[0:N, 0:N].astype(np.float32) / N
    k = np.exp(-((xs - cx) ** 2 + (ys - cy) ** 2) / (r * r)) * strength
    out = np.zeros((N, N, 4), np.float32)
    out[..., :3] = hexrgb(colour)
    out[..., 3] = k * 255
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")


# ---------------------------------------------------------------- Glass Garden (light)
def glass_garden():
    arr = vertical([(0, "#E6F7EE"), (1, "#BEE6D3")])
    base = img(arr)
    rng = random.Random("garden")
    cx, cy = 0.5 * N, 0.46 * N
    petals = 9
    for ring, (length, width, cols) in enumerate([(0.36, 0.13, ["#1E8F63", "#00A88E", "#2EBD7A"]),
                                                   (0.24, 0.1, ["#4BE38B", "#8FE36B", "#00C2A8"]),
                                                   (0.12, 0.07, ["#B6FF6E", "#6EF0B0"])]):
        for i in range(petals):
            ang = (i / petals) * 2 * math.pi + ring * 0.35
            leaf = layer()
            ld = ImageDraw.Draw(leaf)
            L, Wd = length * N, width * N
            # a lens: two arcs between the base and the tip
            poly = []
            for s in range(41):
                u = s / 40
                poly.append((u * L, math.sin(u * math.pi) * Wd / 2))
            for s in range(41):
                u = 1 - s / 40
                poly.append((u * L, -math.sin(u * math.pi) * Wd / 2))
            c, sn = math.cos(ang), math.sin(ang)
            poly = [(cx + x * c - y * sn, cy + x * sn + y * c) for x, y in poly]
            col = hexrgb(cols[i % len(cols)])
            ld.polygon(poly, fill=col + (150,), outline=(255, 255, 255, 170))
            base.alpha_composite(leaf)
    core = layer()
    ImageDraw.Draw(core).ellipse((cx - 0.035 * N, cy - 0.035 * N, cx + 0.035 * N, cy + 0.035 * N), fill=(255, 255, 255, 230))
    base.alpha_composite(glow(core, 20, 0.8))
    t = ImageDraw.Draw(base)
    t.text((0.08 * N, 0.88 * N), "glass garden", font=font(SANS, int(0.085 * N), 600), fill=(14, 59, 42, 255), anchor="ls")
    spaced(t, (0.083 * N, 0.935 * N), "PAPER MOON", font(SANS, int(0.028 * N), 600), (14, 59, 42, 170), 0.012 * N, "ls")
    finish(base, "cover_glass_garden", grain=4, seed=6)


# ---------------------------------------------------------------- Paper Moon (light, warm)
def paper_moon():
    arr = vertical([(0, "#F2C35B"), (1, "#E0892F")])
    ys, xs = np.mgrid[0:N, 0:N].astype(np.float32) / N
    rng = np.random.default_rng(7)
    fib = rng.normal(0, 1, (N // 8, N // 8)).astype(np.float32)
    fib = np.asarray(Image.fromarray(fib, "F").resize((N, N), Image.BICUBIC))
    arr = arr * (1 + 0.025 * fib[..., None])
    base = img(arr)

    def cut(shape_fn, colour, shadow=(80, 36, 0, 120), off=(10, 16), blur=18):
        sh = layer()
        shape_fn(ImageDraw.Draw(sh), shadow, off)
        base.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur)))
        top = layer()
        shape_fn(ImageDraw.Draw(top), colour, (0, 0))
        base.alpha_composite(top)

    mcx, mcy, mr = 0.56 * N, 0.46 * N, 0.27 * N

    def moon(d, col, off):
        m = Image.new("L", (N, N), 0)
        md = ImageDraw.Draw(m)
        md.ellipse((mcx - mr, mcy - mr, mcx + mr, mcy + mr), fill=255)
        md.ellipse((mcx - mr + 0.13 * N, mcy - mr - 0.05 * N, mcx + mr + 0.13 * N, mcy + mr - 0.05 * N), fill=0)
        m = Image.fromarray(np.roll(np.roll(np.asarray(m), int(off[1]), 0), int(off[0]), 1))
        d.bitmap((0, 0), m, fill=col)

    cut(moon, (255, 246, 226, 255))

    srng = random.Random("paper")
    for _ in range(6):
        sx, sy = srng.uniform(0.12, 0.9) * N, srng.uniform(0.12, 0.62) * N
        if math.hypot(sx - mcx, sy - mcy) < mr * 1.15:
            continue
        s = srng.uniform(0.018, 0.035) * N

        def star(d, col, off, sx=sx, sy=sy, s=s):
            x, y = sx + off[0] * 0.5, sy + off[1] * 0.5
            pts = []
            for i in range(8):
                rr = s if i % 2 == 0 else s * 0.32
                a = i / 8 * 2 * math.pi - math.pi / 2
                pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
            d.polygon(pts, fill=col)

        cut(star, (255, 246, 226, 255), off=(5, 8), blur=8)
    t = ImageDraw.Draw(base)
    t.text((0.08 * N, 0.86 * N), "Paper Moon", font=font(SERIF_UPRIGHT, int(0.115 * N)), fill=(74, 38, 6, 255), anchor="ls")
    spaced(t, (0.083 * N, 0.925 * N), "IRIS HALE", font(SANS, int(0.03 * N), 600), (74, 38, 6, 190), 0.012 * N, "ls")
    finish(base, "cover_paper_moon", grain=5, seed=7)


# ---------------------------------------------------------------- Soft Static
def soft_static():
    arr = vertical([(0, "#FF6B4E"), (1, "#FF2D6F")])
    arr = light(arr, 0.75, 0.2, 0.45, "#FFD166", 0.55)
    base = img(arr)
    words = layer()
    d = ImageDraw.Draw(words)
    f = font(SANS, int(0.235 * N), 900)
    d.text((N / 2, 0.47 * N), "SOFT", font=f, fill=(42, 6, 20, 255), anchor="ms")
    d.text((N / 2, 0.71 * N), "STATIC", font=f, fill=(42, 6, 20, 255), anchor="ms")
    # bands of the picture slip sideways, like a weak signal
    a = np.asarray(words).copy()
    rng = random.Random("static")
    y = 0
    while y < N:
        h = rng.randint(6, 40)
        if rng.random() < 0.22:
            a[y:y + h] = np.roll(a[y:y + h], rng.randint(-26, 26), axis=1)
        y += h
    words = Image.fromarray(a, "RGBA")
    base.alpha_composite(words)
    lines = layer()
    d = ImageDraw.Draw(lines)
    for yy in range(0, N, 8):
        d.line((0, yy, N, yy), fill=(255, 255, 255, 16), width=2)
    base.alpha_composite(lines)
    t = ImageDraw.Draw(base)
    spaced(t, (N / 2, 0.9 * N), "STATIC BLOOM  ·  SINGLE", font(SANS, int(0.028 * N), 600), (42, 6, 20, 200), 0.012 * N, "ms")
    finish(base, "cover_soft_static", grain=9, seed=8)


# ---------------------------------------------------------------- Liked songs
def heart_points(cx, cy, size, steps=200):
    pts = []
    for i in range(steps):
        t = i / steps * 2 * math.pi
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x * size / 32, cy - y * size / 32))
    return pts


def liked():
    ys, xs = np.mgrid[0:N, 0:N].astype(np.float32) / N
    t = np.clip((xs + ys) / 2, 0, 1)[..., None]
    a, b = np.array(hexrgb("#FF3D6E"), np.float32), np.array(hexrgb("#FFA36B"), np.float32)
    arr = a * (1 - t) + b * t
    arr = light(arr, 0.75, 0.2, 0.4, "#FFE0A8", 0.4)
    base = img(arr)
    h = layer()
    ImageDraw.Draw(h).polygon(heart_points(N / 2, N * 0.5, N * 0.46), fill=(255, 255, 255, 255))
    base.alpha_composite(glow(h, 40, 0.5))
    finish(base, "cover_liked", grain=4, seed=9)


# ---------------------------------------------------------------- Genre tiles
GW, GH = 1200, 720     # drawn at twice 600x360


def diagonal(c1, c2):
    ys, xs = np.mgrid[0:GH, 0:GW].astype(np.float32)
    t = np.clip((xs / GW * 0.7 + ys / GH * 0.3), 0, 1)[..., None]
    a, b = np.array(hexrgb(c1), np.float32), np.array(hexrgb(c2), np.float32)
    return a * (1 - t) + b * t


def tile_finish(im, name, seed):
    im = im.convert("RGB").resize((GW // 2, GH // 2), Image.LANCZOS)
    arr = np.asarray(im, np.float32)
    arr = arr + np.random.default_rng(seed).normal(0, 4, arr.shape[:2])[..., None]
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(os.path.join(OUT, name + ".jpg"), quality=88, optimize=True, progressive=True)


def tile_layer():
    return Image.new("RGBA", (GW, GH), (0, 0, 0, 0))


def genre(name, c1, c2, pattern, seed):
    base = Image.fromarray(np.clip(diagonal(c1, c2), 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    lay = tile_layer()
    pattern(ImageDraw.Draw(lay))
    base.alpha_composite(lay)
    tile_finish(base, "genre_" + name, seed)


def waves_pattern(d):
    for k in range(7):
        pts = [(x, GH * 0.42 + k * 52 + 34 * math.sin(x / 120 + k * 0.7)) for x in range(GW // 2 - 60, GW + 10, 6)]
        d.line(pts, fill=(255, 255, 255, 70 + k * 12), width=9)


def rings_pattern(d):
    cx, cy = GW * 0.86, GH * 0.86
    for k in range(9):
        r = 60 + k * 58
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(255, 255, 255, 150 - k * 13), width=8)


def dots_pattern(d):
    for gx in range(14):
        for gy in range(9):
            x, y = GW * 0.45 + gx * 52, 30 + gy * 80
            r = max(0, (gx / 13) * (gy / 8)) * 30
            if r > 2:
                d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, 120))


def stripes_pattern(d):
    for k in range(10):
        x = GW * 0.42 + k * 92
        d.polygon([(x, GH), (x + 44, GH), (x + 44 + 380, 0), (x + 380, 0)], fill=(255, 255, 255, 34 + k * 5))


def vinyl_pattern(d):
    cx, cy, r = GW * 0.9, GH * 0.95, GH * 0.72
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(18, 14, 26, 235))
    for k in range(1, 14):
        rr = r * (0.36 + k * 0.047)
        d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=(255, 255, 255, 22), width=3)
    lr = r * 0.3
    d.ellipse((cx - lr, cy - lr, cx + lr, cy + lr), fill=(255, 196, 92, 255))
    d.ellipse((cx - 14, cy - 14, cx + 14, cy + 14), fill=(18, 14, 26, 255))


def bars_pattern(d):
    rng = random.Random("bars")
    for k in range(9):
        x = GW * 0.67 + k * 44
        h = rng.uniform(0.15, 0.8) * GH
        d.rounded_rectangle((x, GH * 0.86 - h, x + 24, GH * 0.86), radius=12, fill=(255, 255, 255, 140))


def genres():
    genre("chill", "#0E9EA6", "#2F6BFF", waves_pattern, 11)
    genre("focus", "#3A2BD6", "#9A5CFF", rings_pattern, 12)
    genre("indie", "#FF4F8B", "#FF8F5C", dots_pattern, 13)
    genre("workout", "#FF8A1A", "#FF2D55", stripes_pattern, 14)
    genre("jazz", "#1D2B6E", "#6B2BA8", vinyl_pattern, 15)
    genre("podcasts", "#8A2BE2", "#E8408A", bars_pattern, 16)



def covers(out, grain):
    """Draw everything into `out`. The eight covers go in make_art's old order."""
    global OUT, GRAIN
    OUT, GRAIN = out, grain
    for draw in (neon_tides, soft_static, low_orbit, paper_moon, glass_garden, velvet_hour,
                 city_lights, after_rain):
        draw()
    GRAIN = None
    liked()
    genres()
