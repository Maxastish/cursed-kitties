"""Shared drawing helpers for game-ready assets."""
import math, random
R = lambda v: f"{v:.1f}"

INK = "#1d1a24"; KRAFT = "#cfae80"; PALE = "#efe1bb"; GOLD = "#b8892f"; RED = "#82261f"; WATER = "#2a3553"
K = "#141414"; W = "#fbfbf7"
DBG = "#19171b"; ORN = "#cdc4b4"; ORN2 = "#8f877c"; DTXT = "#efe8dc"
FUR = "#f6f3ea"

def pawprint(x, y, k, c, rot=0, op=1):
    return (f'<g transform="translate({R(x)} {R(y)}) rotate({R(rot)}) scale({R(k)})" fill="{c}" opacity="{op}"><ellipse cx="0" cy="3" rx="5" ry="4"/>'
            f'<circle cx="-5.4" cy="-3" r="2"/><circle cx="-1.8" cy="-6" r="2"/><circle cx="1.8" cy="-6" r="2"/><circle cx="5.4" cy="-3" r="2"/></g>')

def star6(x, y, k, c):
    return f'<path transform="translate({R(x)} {R(y)}) scale({R(k)})" d="M0 -6 L1.6 -2.8 L5.2 -3 L3.2 0 L5.2 3 L1.6 2.8 L0 6 L-1.6 2.8 L-5.2 3 L-3.2 0 L-5.2 -3 L-1.6 -2.8Z" fill="{c}"/>'

def sparkle(x, y, k, c, ink=None):
    st = f' stroke="{ink}" stroke-width="{R(1/k)}"' if ink else ""
    return f'<path transform="translate({R(x)} {R(y)}) scale({R(k)})" d="M0 -8 Q1 -1 8 0 Q1 1 0 8 Q-1 1 -8 0 Q-1 -1 0 -8Z" fill="{c}"{st}/>'

def snowflake(x, y, k, c, ink=None):
    arms = "".join(f'<path d="M0 0 L0 -8 M0 -5 l-2.5 -2.5 M0 -5 l2.5 -2.5" transform="rotate({a})"/>' for a in range(0, 360, 60))
    o = f'<g transform="translate({R(x)} {R(y)}) scale({R(k)})" fill="none" stroke-linecap="round">'
    if ink: o += f'<g stroke="{ink}" stroke-width="3.4">{arms}</g>'
    return o + f'<g stroke="{c}" stroke-width="1.6">{arms}</g></g>'

def sil_cat(x, y, k, c, flip=False, outline=None, ow=3):
    fx = -k if flip else k
    body = ('<path d="M20 -3 C40 -2 45 -22 34 -31" fill="none" stroke="{c}" stroke-width="6" stroke-linecap="round"/>'
            '<path d="M-24 0 C-29 -30 -18 -54 0 -56 C18 -54 29 -30 24 0 Z"/><circle cx="0" cy="-64" r="16"/>'
            '<path d="M-15 -68 L-13 -88 L-3 -78 Z M15 -68 L13 -88 L3 -78 Z"/>')
    o = f'<g transform="translate({R(x)} {R(y)}) scale({R(fx)} {R(k)})">'
    if outline:
        o += f'<g fill="{outline}" stroke="{outline}" stroke-width="{ow}" stroke-linejoin="round">{body.format(c=outline).replace("stroke-width=\"6\"", f"stroke-width=\"{6+ow}\"")}</g>'
    o += f'<g fill="{c}">{body.format(c=c)}</g></g>'
    return o

def santa(x, y, k=1, rot=0, ink=INK, red="#82261f"):
    sw = R(1.3 / k)
    return (f'<g transform="translate({R(x)} {R(y)}) rotate({rot}) scale({R(k)})">'
            f'<path d="M-15 0 C-12 -20 4 -30 22 -22 L17 -15 C10 -19 3 -15 15 0Z" fill="{red}" stroke="{ink}" stroke-width="{sw}" stroke-linejoin="round"/>'
            f'<ellipse cx="0" cy="1" rx="17" ry="5" fill="{FUR}" stroke="{ink}" stroke-width="{sw}"/>'
            f'<circle cx="22" cy="-21" r="5" fill="{FUR}" stroke="{ink}" stroke-width="{sw}"/></g>')

def holly(x, y, k, green, red, ink, leaf_fill=None):
    return (f'<g transform="translate({R(x)} {R(y)}) scale({R(k)})">'
            f'<path d="M0 0 C-6 -6 -14 -4 -20 -10 C-16 -2 -18 2 -12 6 C-8 2 -4 4 0 0Z M0 0 C6 -6 14 -4 20 -10 C16 -2 18 2 12 6 C8 2 4 4 0 0Z" fill="{leaf_fill or green}" stroke="{ink}" stroke-width="{R(1/k)}"/>'
            f'<circle cx="-3" cy="2" r="3.2" fill="{red}" stroke="{ink}" stroke-width="{R(.8/k)}"/><circle cx="3" cy="2" r="3.2" fill="{red}" stroke="{ink}" stroke-width="{R(.8/k)}"/><circle cx="0" cy="-3" r="3.2" fill="{red}" stroke="{ink}" stroke-width="{R(.8/k)}"/></g>')

def crescent(cx, cy, r, fill, ink, mid, sw=2):
    ox, oy, ir = cx + r * .45, cy - r * .3, r * .83
    def mask(name, rr, ri):
        return (f'<mask id="{name}"><rect x="{R(cx-r*2)}" y="{R(cy-r*2)}" width="{R(r*4)}" height="{R(r*4)}" fill="black"/>'
                f'<circle cx="{R(cx)}" cy="{R(cy)}" r="{R(rr)}" fill="white"/><circle cx="{R(ox)}" cy="{R(oy)}" r="{R(ri)}" fill="black"/></mask>')
    o = mask(mid, r, ir) + mask(mid + "o", r + sw, max(1, ir - sw))
    if sw:
        o += f'<rect x="{R(cx-r*2)}" y="{R(cy-r*2)}" width="{R(r*4)}" height="{R(r*4)}" fill="{ink}" mask="url(#{mid}o)"/>'
    return o + f'<rect x="{R(cx-r*2)}" y="{R(cy-r*2)}" width="{R(r*4)}" height="{R(r*4)}" fill="{fill}" mask="url(#{mid})"/>'

STYLE = {
    "A": dict(bg=KRAFT, ink=INK, line=INK, acc=GOLD, acc2=RED, cat=INK, cat_outline=PALE, moon=GOLD, light=PALE, snow=PALE, green="#3f6b4a", red=RED),
    "B": dict(bg="#e7dbe6", ink="#4a3b63", line="#b79ac0", acc="#e2b55e", acc2="#c97767", cat="#f8f3ef", cat_outline="#4a3b63", moon="#f6e7c8", light="#fbf4ec", snow="#ffffff", green="#8da27f", red="#d9666f"),
    "C": dict(bg=W, ink=K, line=K, acc=W, acc2=K, cat=K, cat_outline=W, moon=W, light=W, snow=W, green=W, red=K),
    "D": dict(bg=DBG, ink="#2a2630", line=ORN, acc="#e8d8a6", acc2="#d69aa8", cat="#ece6dc", cat_outline="#2a2630", moon="#e8d8a6", light="#ece6dc", snow="#ece6dc", green="#7f9c86", red="#c4707e"),
}
