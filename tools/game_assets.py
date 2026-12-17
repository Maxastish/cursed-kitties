"""Build game-ready texture assets for the cat mod.

Requires Playwright with Chromium, NumPy, SciPy and Pillow. The planchette and the 3D item
colour fields are derived from the original game textures, so run `catmod.py scan` first:
the exported PNG files are read from the `scan` folder. Output is written to `textures`.
"""
import json, math, random, re, shutil, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
from art import *
import backs

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "textures"
SCAN = ROOT / "scan"
SV = json.load(open(Path(__file__).resolve().parent / "artwork.json", encoding="utf-8"))
CARDS = {"0": "00_fool", "2": "02_high_priestess", "9": "09_hermit", "10": "10_wheel_of_fortune", "12": "12_hanged_man",
         "13": "13_death", "15": "15_devil", "16": "16_tower", "18": "18_moon", "19": "19_sun"}
CARD_BG = {"A": "#cfae80", "B": "#e7dbe6", "C": "#fbfbf7", "D": "#19171b"}
BOARD_BG = {"A": "#cfae80", "B": "#f4eaf0", "C": "#fbfbf7", "D": "#19171b"}
SEASONS = ("regular", "newyear")

def orig(name):
    return Image.open(next(SCAN.glob(name + "__*.png"))).convert("RGBA")

class Renderer:
    def __enter__(self):
        self.p = sync_playwright().start(); self.b = self.p.chromium.launch(); self.pg = self.b.new_page(viewport={"width": 2100, "height": 2100})
        return self
    def __exit__(self, *a):
        self.b.close(); self.p.stop()
    def render(self, svg, w, h, path, bg=None, stretch=False):
        svg = re.sub(r"<svg ", f'<svg width="{w}" height="{h}" ' + ('preserveAspectRatio="none" ' if stretch else ""), svg, count=1)
        self.pg.set_content(f'<html><head><meta charset="utf-8"></head><body style="margin:0;background:transparent">'
                            f'<div id="c" style="width:{w}px;height:{h}px;background:{bg or "transparent"};line-height:0">{svg}</div></body></html>')
        path.parent.mkdir(parents=True, exist_ok=True)
        self.pg.locator("#c").screenshot(path=str(path), omit_background=bg is None)

def transparent_circle(svg):
    floor = re.search(r'<rect width="400" height="400" rx="16" fill="([^"]+)"/>', svg).group(1)
    svg = svg.replace(f'<rect width="400" height="400" rx="16" fill="{floor}"/>', "", 1)
    svg = re.sub(r'<circle cx="200" cy="200" r="190" fill="[^"]+" opacity="\.06"/>', "", svg)
    return svg.replace(f'fill="{floor}"', 'fill="none"')

# ------------------------------------------------------------------ planchette
PL_BOX = (600, 1340, 1050, 500)        # x, y, w, h in the Ouija texture
PL_CENTER = (934.5, 1579.5)
PL_OUTLINE = ""
PL_COL = {"A": dict(base=INK, line=GOLD, ear="#82261f", det=GOLD),
          "B": dict(base="#f4eaf0", line="#b79ac0", ear="#c97767", det="#4a3b63"),
          "C": dict(base=W, line=K, ear=K, det=K),
          "D": dict(base=DBG, line=ORN, ear="#d69aa8", det=ORN)}

def planchette_masks():
    im = np.asarray(orig("Ouija Board_Ouija Board_AlbedoTransparency").convert("RGB")).astype(float)
    X, Y, Wd, Ht = PL_BOX
    L = im[Y:Y + Ht, X:X + Wd].mean(2)
    dark = ndimage.binary_closing(L < 75, iterations=4)
    lab, _ = ndimage.label(dark)
    body = ndimage.binary_fill_holes(lab == lab[int(PL_CENTER[1]) - Y, int(PL_CENTER[0]) - X])
    body = ndimage.binary_dilation(body, iterations=3)
    yy, xx = np.mgrid[0:Ht, 0:Wd]
    cx0, cy0 = PL_CENTER[0] - X, PL_CENTER[1] - Y
    dist = np.hypot(xx - cx0, yy - cy0)
    zone = ndimage.binary_erosion(body, iterations=4) & (xx < 1206 - X) & (dist > 122)
    tan = (L > 95) & zone
    radii = []
    for deg in range(360):
        t = np.radians(deg)
        rs = np.arange(122, 300)
        px = np.clip((cx0 + rs * np.cos(t)).astype(int), 0, Wd - 1); py = np.clip((cy0 + rs * np.sin(t)).astype(int), 0, Ht - 1)
        hit = rs[tan[py, px]]
        radii.append(hit.max() if len(hit) else np.nan)
    radii = np.array(radii, float)
    idx = np.arange(360); good = ~np.isnan(radii)
    radii = np.interp(idx, idx[good], radii[good], period=360)
    radii = ndimage.median_filter(radii, size=9, mode="wrap")
    radii = ndimage.gaussian_filter1d(radii, 1.5, mode="wrap") - 4
    pts = [(cx0 + r * np.cos(np.radians(d)), cy0 + r * np.sin(np.radians(d))) for d, r in zip(idx, radii)]
    global PL_OUTLINE
    PL_OUTLINE = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + " Z"
    outline = np.zeros_like(body, bool)
    soft = lambda m, r: np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(float) / 255
    return soft(body, 1.2), np.clip(soft(outline, 1.5) * 1.6, 0, 1)

def planchette_deco(st, ny):
    c = PL_COL[st]; s = STYLE[st]
    X, Y, Wd, Ht = PL_BOX
    cx, cy = PL_CENTER[0] - X, PL_CENTER[1] - Y
    g = ""
    g += f'<circle r="108" fill="none" stroke="{c["line"]}" stroke-width="10"/>'
    g += f'<circle r="124" fill="none" stroke="{c["line"]}" stroke-width="2" stroke-dasharray="4 7"/>'
    g += f'<path d="M-158 -132 L-132 -232 L-70 -180 Z M158 -132 L132 -232 L70 -180 Z" fill="{c["ear"]}" stroke="{c["line"]}" stroke-width="6" stroke-linejoin="round"/>'
    g += f'<path d="M-126 -12 L-182 -26 M-126 10 L-184 14 M126 -12 L182 -26 M126 10 L184 14" stroke="{c["det"]}" stroke-width="5" stroke-linecap="round"/>'
    g += f'<path d="M-11 132 L11 132 L0 145 Z" fill="{c["ear"]}" stroke="{c["line"]}" stroke-width="3" stroke-linejoin="round"/>'
    g += f'<path d="M0 145 q-8 12 -19 6 M0 145 q8 12 19 6" fill="none" stroke="{c["det"]}" stroke-width="4" stroke-linecap="round"/>'
    g += pawprint(-62, 186, 2.0, c["det"], -18) + pawprint(62, 186, 2.0, c["det"], 18)
    g += "".join(star6(x, y, k, c["det"]) for x, y, k in [(-46, -146, 1.4), (0, -160, 1.8), (46, -146, 1.4)])
    if ny:
        g += santa(0, -190, 2.4, rot=-6, ink=c["line"], red=s["red"] if st != "C" else K)
        g += holly(0, 210, 1.7, s["green"], s["red"], c["line"], leaf_fill=W if st == "C" else None)
        g += "".join(snowflake(x, y, 1.6, c["det"]) for x, y in [(-150, 60), (150, 60), (-110, -110), (110, -110)])
    line = f'<path d="{PL_OUTLINE}" fill="none" stroke="{c["line"]}" stroke-width="11" stroke-linejoin="round"/>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {Wd} {Ht}"><g transform="translate({cx} {cy}) rotate(90)">{g}</g>{line}</svg>')

# ------------------------------------------------------------------ 3D items
def soft_noise(shape, seed, sigma):
    rnd = np.random.default_rng(seed)
    n = ndimage.gaussian_filter(rnd.standard_normal(shape), sigma)
    return (n - n.mean()) / (n.std() + 1e-9)

def calico(shape, seed, cols, white_share=.5):
    a = soft_noise(shape, seed, 26); b = soft_noise(shape, seed + 1, 22)
    base = np.array(Image.new("RGB", (1, 1), cols[0]).getpixel((0, 0)), float)
    f = np.zeros(shape + (3,)) + base
    m1 = a > np.quantile(a, white_share)
    m2 = (b > np.quantile(b, .72)) & m1
    f[m1] = Image.new("RGB", (1, 1), cols[1]).getpixel((0, 0))
    f[m2] = Image.new("RGB", (1, 1), cols[2]).getpixel((0, 0))
    return f

def hexrgb(h):
    return np.array(Image.new("RGB", (1, 1), h).getpixel((0, 0)), float)

def save_field(rgb, alpha, path, size=1024):
    arr = np.dstack([np.clip(rgb, 0, 255), np.clip(alpha, 0, 255)]).astype(np.uint8)
    im = Image.fromarray(arr, "RGBA").resize((size, size), Image.Resampling.BILINEAR)
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path, optimize=True)

def small(name, size=1024):
    return np.asarray(orig(name).convert("RGB").resize((size, size), Image.Resampling.BILINEAR)).astype(float)

def sat_lum(a):
    mx, mn = a.max(2), a.min(2)
    return (mx - mn) / (mx + 1e-6), a.mean(2)

CALICO = {"A": ("#efe1bb", "#c98a4b", "#2a2430"), "B": ("#fbf6f1", "#f3c6a5", "#b9a6d6"),
          "C": ("#f4f4f0", "#9a9a9a", "#262626"), "D": ("#ece6dc", "#a9bccf", "#4a4450")}

MIRROR = dict(c=(1344, 898), back=(566, 743), ring=(671, 848))
def fields_mirror(st):
    frame = {"A": "#6b4c33", "B": "#cdb8dc", "C": "#e6e6e6", "D": "#4a4450"}[st]
    back = {"A": "#cfae80", "B": "#f6e7c8", "C": "#fbfbf7", "D": "#2a262e"}[st]
    n = 1024; yy, xx = np.mgrid[0:n, 0:n] * (2048 / n)
    (cx, cy), (rx, ry) = MIRROR["c"], MIRROR["back"]
    inside = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 < 1
    f1 = np.zeros((n, n, 3)) + hexrgb(frame); a1 = np.full((n, n), 235.0)
    f2 = np.zeros((n, n, 3)) + hexrgb(back); a2 = np.where(inside, 245.0, 0)
    return [(f1, a1, 1.0), (f2, a2, 0.5)]

def fields_voodoo(st):
    a = small("Tortured Voodoo Doll_Tortured Voodoo Doll_AlbedoTransparency")
    sat, lum = sat_lum(a)
    keep = (sat > .38) | ((a[..., 2] > a[..., 0] + 15) & (lum > 140))
    keep = ndimage.binary_dilation(keep, iterations=2)
    f = calico(lum.shape, 3, CALICO[st], .45)
    return [(f, np.where(keep, 0, 235.0), 1.0)]

PAW_TAG = (1185, 1270, 760, 690)
def fields_paw(st):
    a = small("Monkeys paw_Monkeys paw_AlbedoTransparency")
    sat, lum = sat_lum(a)
    n = 1024; yy, xx = np.mgrid[0:n, 0:n] * (2048 / n)
    x, y, w, h = PAW_TAG
    tag = (xx > x) & (xx < x + w) & (yy > y) & (yy < y + h)
    rope = (lum > 140) & (sat < .2)
    keep = ndimage.binary_dilation(tag | rope, iterations=2)
    f = calico(lum.shape, 7, CALICO[st], .35)
    return [(f, np.where(keep, 0, 240.0), 1.0)]

MB_LID = (1150, 960, 230); MB_BOTTOM = (1345, 1740, 270)
def fields_music(st):
    a = small("Music Box_Music Box_AlbedoTransparency")
    sat, lum = sat_lum(a)
    wood = {"A": "#7a4a2b", "B": "#c7aedb", "C": "#d0d0d0", "D": "#4a4450"}[st]
    panel = {"A": "#e6cf9c", "B": "#fbf4ec", "C": "#fbfbf7", "D": "#2a262e"}[st]
    paper = (lum > 165) & (sat < .12)
    magenta = (a[..., 0] > 150) & (a[..., 2] > 150) & (a[..., 1] < 120)
    beige = (lum > 100) & (a[..., 0] > a[..., 2] + 15) & ~paper
    beige = ndimage.median_filter(beige.astype(np.uint8), size=7).astype(bool)
    beige = ndimage.binary_closing(beige, iterations=6)
    beige = ndimage.binary_opening(ndimage.binary_fill_holes(beige), iterations=4)
    lab, n = ndimage.label(beige)
    sizes = ndimage.sum(beige, lab, range(1, n + 1))
    beige = np.isin(lab, [i + 1 for i, v in enumerate(sizes) if v > 2500])
    skip = ndimage.binary_dilation(paper | magenta, iterations=2)
    f1 = np.zeros(lum.shape + (3,)) + hexrgb(wood); a1 = np.where(skip | beige, 0, 230.0)
    f2 = np.zeros(lum.shape + (3,)) + hexrgb(panel); a2 = np.where(beige & ~skip, 225.0, 0)
    return [(f1, a1, 1.1), (f2, a2, 0.6)]

def overlay_mirror(st, ny):
    s = STYLE[st]; (cx, cy) = MIRROR["c"]
    col = {"A": GOLD, "B": "#8e6aa8", "C": K, "D": ORN}[st]
    o = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 2048 2048">'
    rx, ry = 618, 796; N = 28
    for i in range(N):
        t = 2 * math.pi * i / N
        x, y = cx + rx * math.cos(t), cy + ry * math.sin(t)
        ang = math.degrees(math.atan2(ry * math.cos(t), -rx * math.sin(t)))
        if i % 2 == 0: o += pawprint(x, y, 4.2, col, ang + 90)
        elif ny: o += snowflake(x, y, 4.0, col)
        else: o += f'<path transform="translate({R(x)} {R(y)}) rotate({R(ang)}) scale(4)" d="M-6 0 Q0 -5 6 0 Q0 5 -6 0Z M6 0 L10 -3.5 L10 3.5Z" fill="{s["acc2"] if st!="C" else K}"/>'
    for x0, x1, step, kind in [(84, 162, 120, "small"), (306, 534, 170, "paw"), (564, 645, 120, "small")]:
        mx, wdt = (x0 + x1) / 2, x1 - x0
        for j, y in enumerate(range(70, 2000, step)):
            if kind == "paw":
                o += pawprint(mx, y, wdt * 0.42 / 12, col, 0 if j % 2 else 180)
            elif ny and j % 2:
                o += snowflake(mx, y, wdt * 0.5 / 16, col)
            elif j % 2:
                o += f'<path transform="translate({R(mx)} {R(y)}) scale({R(wdt*0.5/16)})" d="M0 4 C-8 -2 -6 -9 0 -5 C6 -9 8 -2 0 4Z" fill="{s["acc2"] if st!="C" else K}"/>'
            else:
                o += star6(mx, y, wdt * 0.5 / 12, col)
    br, bry = MIRROR["back"]
    o += f'<ellipse cx="{cx}" cy="{cy}" rx="{br-34}" ry="{bry-34}" fill="none" stroke="{col}" stroke-width="10"/>'
    o += f'<ellipse cx="{cx}" cy="{cy}" rx="{br-58}" ry="{bry-58}" fill="none" stroke="{col}" stroke-width="4" stroke-dasharray="14 22"/>'
    moon_fill = {"A": GOLD, "B": "#f2c46d", "C": W, "D": "#e8d8a6"}[st]
    cat = {"A": INK, "B": "#6b5a7d", "C": K, "D": "#a9bccf"}[st]
    o += crescent(cx + 30, cy - 120, 290, moon_fill, s["ink"] if st != "D" else ORN, "mc", sw=10)
    o += sil_cat(cx - 70, cy + 300, 4.6, cat)
    o += "".join(star6(cx + dx, cy + dy, k, col) for dx, dy, k in [(-330, -380, 5), (300, -470, 4), (330, 200, 6), (-360, 160, 4), (-150, 520, 4)])
    if ny:
        o += santa(cx - 70, cy + 300 - 4.6 * 71, 5.0, rot=-6, ink=s["ink"] if st != "C" else W, red=s["red"] if st != "C" else K)
        o += holly(cx, cy + bry - 120, 7, s["green"], s["red"], s["ink"] if st != "D" else "#2a2630", leaf_fill=W if st == "C" else None)
        o += "".join(snowflake(cx + dx, cy + dy, 5, s["snow"] if st not in ("A", "C") else col) for dx, dy in [(-300, -100), (320, -250), (260, 420), (-280, 400)])
    return o + "</svg>"

VOODOO_ZONES = [(40, 30, 620, 950), (700, 50, 820, 380), (700, 470, 830, 480), (40, 1030, 620, 600), (700, 990, 620, 620), (1350, 990, 600, 500), (1350, 1530, 600, 480)]
def overlay_voodoo(st, ny):
    s = STYLE[st]; rnd = random.Random(5)
    ink = {"A": INK, "B": "#4a3b63", "C": K, "D": "#2a2630"}[st]
    heart = s["acc2"] if st != "C" else K
    o = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 2048 2048">'
    for (x, y, w, h) in VOODOO_ZONES:
        for _ in range(max(2, (w * h) // 90000)):
            px, py = rnd.uniform(x + 60, x + w - 60), rnd.uniform(y + 60, y + h - 60); r = rnd.uniform(0, 360)
            kind = rnd.random()
            if ny and kind < .35: o += snowflake(px, py, rnd.uniform(4, 6), s["snow"] if st != "C" else W, ink)
            elif kind < .7: o += pawprint(px, py, rnd.uniform(3.5, 5), ink, r, .55)
            else: o += f'<path transform="translate({R(px)} {R(py)}) rotate({R(r)}) scale({R(rnd.uniform(3,4.5))})" d="M0 4 C-8 -2 -6 -9 0 -5 C6 -9 8 -2 0 4Z" fill="{heart}" stroke="{ink}" stroke-width=".4"/>'
    if ny:
        o += holly(360, 520, 6, s["green"], s["red"], ink, leaf_fill=W if st == "C" else None)
    return o + "</svg>"

def overlay_paw(st, ny):
    s = STYLE[st]
    paper = {"A": PALE, "B": "#fbf4ec", "C": W, "D": "#2a262e"}[st]
    ink = {"A": INK, "B": "#4a3b63", "C": K, "D": ORN}[st]
    x, y, w, h = PAW_TAG
    o = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 2048 2048">'
    for hx in (x + 8, x + w // 2 + 4):
        hw = w // 2 - 16; top, bot = y + 14, y + h - 90
        o += f'<rect x="{hx}" y="{top}" width="{hw}" height="{bot-top}" rx="18" fill="{paper}"/>'
        o += f'<rect x="{hx+16}" y="{top+16}" width="{hw-32}" height="{bot-top-32}" rx="12" fill="none" stroke="{ink}" stroke-width="5"/>'
        tx, ty = hx + 78, top + (bot - top) / 2
        label = "MERRY MEOW" if ny else "KITTY'S PAW"
        o += f'<text x="{tx}" y="{ty}" transform="rotate(-90 {tx} {ty})" text-anchor="middle" font-family="Georgia,serif" font-weight="700" font-size="64" letter-spacing="4" fill="{ink}">{label}</text>'
        o += pawprint(hx + hw * .62, ty, 9, ink, -90)
        o += "".join(f'<path transform="translate({R(hx+hw*.62)} {R(ty+dy)}) rotate(-90) scale(3)" d="M0 4 C-8 -2 -6 -9 0 -5 C6 -9 8 -2 0 4Z" fill="{s["acc2"] if st!="C" else K}"/>' for dy in (-190, 190))
        if ny:
            o += holly(hx + hw * .62, top + 70, 4, s["green"], s["red"], ink, leaf_fill=W if st == "C" else None)
            o += snowflake(hx + hw * .62, bot - 70, 4, ink)
    return o + "</svg>"

def overlay_music(st, ny):
    s = STYLE[st]
    col = {"A": GOLD, "B": "#8e6aa8", "C": K, "D": ORN}[st]
    fill = {"A": PALE, "B": "#fbf4ec", "C": W, "D": "#2a262e"}[st]
    o = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 2048 2048">'
    cx, cy, r = MB_LID
    o += f'<circle cx="{cx}" cy="{cy}" r="{r-20}" fill="{fill}" stroke="{col}" stroke-width="12"/>'
    o += f'<circle cx="{cx}" cy="{cy}" r="{r-48}" fill="none" stroke="{col}" stroke-width="4" stroke-dasharray="10 14"/>'
    o += pawprint(cx, cy + 10, 11, col)
    o += "".join(star6(cx + (r - 80) * math.cos(math.radians(a)), cy + (r - 80) * math.sin(math.radians(a)), 3.2, col) for a in range(0, 360, 45)) if not ny else \
         "".join(snowflake(cx + (r - 80) * math.cos(math.radians(a)), cy + (r - 80) * math.sin(math.radians(a)), 3.2, col) for a in range(0, 360, 45))
    bx, by, br = MB_BOTTOM
    o += pawprint(bx, by, 16, col, 0, .8)
    o += "".join(pawprint(bx + dx, by + dy, 5, col, 0, .6) for dx, dy in [(-180, -180), (180, -180), (-180, 180), (180, 180)])
    if ny:
        o += holly(cx, cy + r - 40, 5, s["green"], s["red"], s["ink"] if st != "D" else "#2a2630", leaf_fill=W if st == "C" else None)
    return o + "</svg>"

CRACK_C = (848, 886); GLASS = ((880, 1000), (640, 920))
def mirror_crack(st, ny):
    col = "#cfeaff" if ny else {"A": "#f2c46d", "B": "#ff9ecb", "C": "#ffffff", "D": "#e8d8a6"}[st]
    rnd = random.Random(42)
    (gx, gy), (grx, gry) = GLASS
    cx, cy = CRACK_C
    inside = lambda x, y: ((x - gx) / grx) ** 2 + ((y - gy) / gry) ** 2 < 0.97
    def jag(points, amp):
        out = [points[0]]
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            for t in (.33, .66):
                out.append((x1 + (x2 - x1) * t + rnd.uniform(-amp, amp), y1 + (y2 - y1) * t + rnd.uniform(-amp, amp)))
            out.append((x2, y2))
        return out
    def ring(x, y, rx, ry, n=14, amp=6):
        pts = [(x + rx * math.cos(2 * math.pi * i / n), y + ry * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]
        return jag(pts, amp)
    paths = []
    paths.append(ring(cx, cy + 40, 150, 120, 16, 7))
    toes = []
    for ang in (-150, -112, -68, -30):
        tx, ty = cx + 250 * math.cos(math.radians(ang)), cy + 40 + 230 * math.sin(math.radians(ang))
        toes.append((tx, ty)); paths.append(ring(tx, ty, 62, 74, 12, 5))
    for i in range(16):
        a = 2 * math.pi * i / 16 + rnd.uniform(-.12, .12)
        r0 = 330 if -2.7 < math.atan2(math.sin(a), math.cos(a)) < -0.4 else 170
        pts = []
        r = r0
        while True:
            x, y = cx + r * math.cos(a), cy + 40 + r * math.sin(a) * 1.15
            if not inside(x, y): break
            pts.append((x, y)); r += rnd.uniform(60, 110); a += rnd.uniform(-.08, .08)
        if len(pts) > 1:
            paths.append(jag(pts, 10))
            for (bx, by) in pts[1::2]:
                b = a + rnd.choice([-1, 1]) * rnd.uniform(.5, .9); L = rnd.uniform(40, 110)
                ex, ey = bx + L * math.cos(b), by + L * math.sin(b)
                if inside(ex, ey): paths.append([(bx, by), (ex, ey)])
    for rr in (430, 640):
        arc = []
        for k in range(0, 361, 6):
            x, y = cx + rr * math.cos(math.radians(k)), cy + 40 + rr * 1.15 * math.sin(math.radians(k))
            if inside(x, y) and rnd.random() > .15: arc.append((x, y))
            else:
                if len(arc) > 2: paths.append(jag(arc, 6))
                arc = []
        if len(arc) > 2: paths.append(jag(arc, 6))
    d = " ".join("M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in p) for p in paths)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 2048 2048"><defs><filter id="gl" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="7"/></filter></defs>'
            f'<rect width="2048" height="2048" fill="#000"/>'
            f'<path d="{d}" fill="none" stroke="{col}" stroke-width="12" stroke-linejoin="round" filter="url(#gl)" opacity=".8"/>'
            f'<path d="{d}" fill="none" stroke="{col}" stroke-width="3.5" stroke-linejoin="round"/>'
            f'<path d="{d}" fill="none" stroke="#ffffff" stroke-width="1.4" stroke-linejoin="round" opacity=".8"/>'
            f'<circle cx="{cx}" cy="{cy+40}" r="10" fill="#ffffff"/></svg>')

ITEMS3D = {"mirror": (fields_mirror, overlay_mirror), "voodoo": (fields_voodoo, overlay_voodoo),
           "paw": (fields_paw, overlay_paw), "music": (fields_music, overlay_music)}

# ------------------------------------------------------------------ build
def main():
    if OUT.exists(): shutil.rmtree(OUT)
    with Renderer() as r:
        for key in SV:
            parts = key.split("/")
            if parts[0] == "tarot":
                _, tset, st, k = parts
                r.render(SV[key], 514, 1000, OUT / "tarot" / tset / st / f"{CARDS[k]}.png", bg=CARD_BG[st])
            elif parts[0] == "ouija":
                _, season, st = parts
                r.render(SV[key], 1740, 1170, OUT / "ouija" / season / st / "face.png", bg=BOARD_BG[st], stretch=True)
            elif parts[0] == "circle":
                _, season, st = parts
                r.render(transparent_circle(SV[key]), 2048, 2048, OUT / "summon" / season / f"{st}.png")
        for season in SEASONS:
            for st in "ABCD":
                r.render(backs.card_back(st, season == "newyear"), 488, 896, OUT / "tarot" / "back" / season / f"{st}.png")
        body, outline = planchette_masks()
        X, Y, Wd, Ht = PL_BOX
        for season in SEASONS:
            for st in "ABCD":
                tmp = OUT / "_tmp.png"
                r.render(planchette_deco(st, season == "newyear"), Wd, Ht, tmp)
                deco = Image.open(tmp).convert("RGBA")
                c = PL_COL[st]
                base = np.zeros((Ht, Wd, 4)); base[..., :3] = hexrgb(c["base"]); base[..., 3] = body * 255
                img = Image.fromarray(base.astype(np.uint8), "RGBA")
                deco_a = np.asarray(deco).astype(float); deco_a[..., 3] *= body
                img.alpha_composite(Image.fromarray(deco_a.astype(np.uint8), "RGBA"))
                line = np.zeros((Ht, Wd, 4)); line[..., :3] = hexrgb(c["line"]); line[..., 3] = outline * 255
                img.alpha_composite(Image.fromarray(line.astype(np.uint8), "RGBA"))
                p = OUT / "ouija" / season / st / "planchette.png"; img.save(p, optimize=True)
                tmp.unlink()
        for item, (ff, of) in ITEMS3D.items():
            for st in "ABCD":
                for i, (rgb, alpha, k) in enumerate(ff(st)):
                    save_field(rgb, alpha, OUT / "items3d" / item / f"{st}_field{i+1}.png")
                for season in SEASONS:
                    r.render(of(st, season == "newyear"), 2048, 2048, OUT / "items3d" / item / season / f"{st}_overlay.png")
                    if item == "mirror":
                        r.render(mirror_crack(st, season == "newyear"), 2048, 2048, OUT / "items3d" / "mirror" / season / f"{st}_crack.png", bg="#000")
    for p in list((OUT / "tarot").rglob("*.png")) + list((OUT / "ouija").rglob("face.png")):
        Image.open(p).convert("RGB").save(p.with_suffix(".jpg"), quality=92, subsampling=0)
        p.unlink()
    print("done", sum(1 for _ in OUT.rglob("*.*")))

if __name__ == "__main__":
    main()
