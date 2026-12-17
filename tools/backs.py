"""Card back designs (vertical, viewBox 300 x 551)."""
import math, random
from art import *

def card_back(st, ny=False):
    s = STYLE[st]; W_, H_ = 300, 551; cx, cy = 150, 275
    rnd = random.Random(11)
    o = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W_} {H_}"><defs>'
    o += '<pattern id="dots" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><circle cx="2.5" cy="2.5" r="1.2" fill="#141414"/></pattern>'
    o += '<radialGradient id="fade" cx="150" cy="275" r="300" gradientUnits="userSpaceOnUse"><stop offset=".25" stop-color="black"/><stop offset="1" stop-color="white"/></radialGradient><mask id="fm"><rect width="300" height="551" fill="url(#fade)"/></mask>'
    o += '<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3d3157"/><stop offset=".6" stop-color="#7a5e86"/><stop offset="1" stop-color="#b58e9c"/></linearGradient>'
    o += '</defs>'
    o += f'<rect width="{W_}" height="{H_}" fill="{s["bg"]}"/>'
    if st == "A":
        for _ in range(500):
            o += f'<circle cx="{rnd.uniform(0,W_):.1f}" cy="{rnd.uniform(0,H_):.1f}" r="{rnd.choice([.5,.7,.9])}" fill="#5a3d1f" opacity="{rnd.choice([.18,.25,.32])}"/>'
        for j, y in enumerate(range(20, H_, 44)):
            for i, x in enumerate(range(20 + (22 if j % 2 else 0), W_, 44)):
                o += pawprint(x, y, 1.1, INK, rot=(i * 37 + j * 23) % 60 - 30, op=.28) if (i + j) % 2 == 0 else star6(x, y, .9, GOLD)
        o += f'<circle cx="{cx}" cy="{cy}" r="96" fill="none" stroke="{GOLD}" stroke-width="1.4"/>'
        o += f'<circle cx="{cx}" cy="{cy}" r="86" fill="{PALE}" stroke="{INK}" stroke-width="4"/><circle cx="{cx}" cy="{cy}" r="78" fill="none" stroke="{GOLD}" stroke-width="1.2"/>'
        o += crescent(cx + 6, cy - 6, 52, GOLD, INK, "cr") + sil_cat(cx - 14, cy + 52, .78, INK)
    elif st == "B":
        P1, P2, P3 = "#efe5ee", "#d9c6d6", "#f3d7c4"
        for j, y in enumerate(range(0, H_ + 60, 92)):
            for i, x in enumerate(range(-46 if j % 2 else 0, W_ + 60, 92)):
                o += f'<circle cx="{x}" cy="{y}" r="44" fill="{P1}" stroke="{P2}" stroke-width="2"/>'
                o += "".join(f'<circle cx="{R(x+24*math.cos(math.radians(a)))}" cy="{R(y+24*math.sin(math.radians(a)))}" r="9" fill="{P3}" stroke="{P2}" stroke-width="1.5"/>' for a in range(0, 360, 45))
                o += f'<circle cx="{x}" cy="{y}" r="12" fill="#c9bccf"/><circle cx="{x}" cy="{y}" r="5" fill="{P3}"/>'
        o += f'<circle cx="{cx}" cy="{cy}" r="92" fill="#f8f1e7"/><circle cx="{cx}" cy="{cy}" r="84" fill="url(#sky)" stroke="#b79ac0" stroke-width="2"/>'
        o += "".join(sparkle(cx + dx, cy + dy, k, "#fff8ec") for dx, dy, k in [(-50, -40, .5), (52, -48, .6), (56, 30, .4), (-58, 34, .45)])
        o += crescent(cx - 4, cy, 56, "#f6e7c8", "#f6e7c8", "cr", sw=0)
        g = (f'<path d="M30 4 C34 18 -8 20 -26 10" fill="none" stroke="#f8f3ef" stroke-width="8" stroke-linecap="round"/>'
             f'<ellipse rx="31" ry="15" fill="#f8f3ef"/><circle cx="-26" cy="-7" r="12.5" fill="#f8f3ef"/>'
             f'<path d="M-36.2 -14.2 L-39.8 -26.7 L-29.2 -19.1Z M-22.8 -19.1 L-12.2 -26.7 L-15.8 -14.2Z" fill="#f8f3ef" stroke-linejoin="round"/>'
             f'<path d="M-35 -16 L-37.4 -23.6 L-30.8 -18.8Z M-21.2 -18.8 L-14.6 -23.6 L-17 -16Z" fill="#e9a7ae" stroke="none"/>'
             f'<path d="M-33 -6 q3 3 6 0 M-23 -7 q3 3 6 0" fill="none" stroke-width="1.3"/>')
        o += f'<g transform="translate({cx+4} {cy+36}) scale(.95)" stroke="#3d2f4a" stroke-width="1.5">{g}</g>'
        if ny: o += santa(cx - 21, cy + 18, .62, rot=-20, ink="#3d2f4a", red=s["red"])
    elif st == "C":
        o += f'<rect width="{W_}" height="{H_}" fill="url(#dots)" mask="url(#fm)"/>'
        o += "".join(f'<line x1="{R(cx+95*math.cos(math.radians(a)))}" y1="{R(cy+95*math.sin(math.radians(a)))}" x2="{R(cx+600*math.cos(math.radians(a)))}" y2="{R(cy+600*math.sin(math.radians(a)))}" stroke="{K}" stroke-width="{.6+(i%3)*.5}"/>' for i, a in enumerate(range(0, 360, 5)))
        o += f'<circle cx="{cx}" cy="{cy}" r="88" fill="{W}" stroke="{K}" stroke-width="4"/><circle cx="{cx}" cy="{cy}" r="80" fill="none" stroke="{K}" stroke-width="1" stroke-dasharray="3 3"/>'
        o += crescent(cx + 6, cy - 6, 52, W, K, "cr", sw=3) + sil_cat(cx - 14, cy + 52, .78, K)
        for y0 in (22, H_ - 22):
            o += f'<rect x="20" y="{y0-12}" width="260" height="24" fill="{K}"/>' + "".join(pawprint(x, y0, .9, W, 0) for x in range(40, 270, 30))
    else:
        o += f'<rect x="10" y="10" width="280" height="531" rx="8" fill="none" stroke="{ORN}" stroke-width="1.6"/><rect x="16" y="16" width="268" height="519" rx="5" fill="none" stroke="{ORN2}" stroke-width=".8"/>'
        for _ in range(40):
            o += star6(rnd.uniform(24, 276), rnd.uniform(24, 527), rnd.uniform(.4, .8), DTXT)
        for j in range(6):
            a = math.radians(-90 + j * 60); x, y = cx + 124 * math.cos(a), cy + 124 * math.sin(a)
            o += f'<circle cx="{R(x)}" cy="{R(y)}" r="16" fill="#211e24" stroke="{ORN}" stroke-width="1.4"/>' + pawprint(x, y + 1, 1.05, ORN)
        o += f'<circle cx="{cx}" cy="{cy}" r="96" fill="none" stroke="{ORN2}" stroke-width=".8" stroke-dasharray="2 4"/>'
        o += f'<circle cx="{cx}" cy="{cy}" r="86" fill="#211e24" stroke="{ORN}" stroke-width="2.4"/><circle cx="{cx}" cy="{cy}" r="80" fill="none" stroke="{ORN2}" stroke-width=".8"/>'
        o += crescent(cx + 6, cy - 6, 52, "#e8d8a6", "#e8d8a6", "cr", sw=0) + sil_cat(cx - 14, cy + 52, .78, "#a9bccf")
    if ny:
        if st != "B":
            hat_ink = PALE if st == "A" else (W if st == "C" else "#2a2630")
            o += santa(cx - 14, cy - 18, .95, rot=-6, ink=hat_ink, red=s["red"] if st != "C" else K)
        for _ in range(16):
            x, y = rnd.uniform(15, 285), rnd.uniform(15, 536)
            if (x - cx) ** 2 + (y - cy) ** 2 < 105 ** 2: continue
            o += snowflake(x, y, rnd.uniform(.8, 1.3), s["snow"], K if st == "C" else (INK if st == "A" else None))
        o += holly(cx, cy + 92, 1.4, s["green"], s["red"], s["ink"] if st != "D" else "#2a2630", leaf_fill=W if st == "C" else None)
    return o + "</svg>"
