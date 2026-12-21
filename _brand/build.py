#!/usr/bin/env python3
"""Build the CHEOPS logo, icon and social-card files.

Run from the repository root:

    python3 -m venv /tmp/brand-venv
    /tmp/brand-venv/bin/pip install -r _brand/requirements.txt
    /tmp/brand-venv/bin/python _brand/build.py [YEAR]

YEAR defaults to the newest edition page, such as 2027.md. The PNG files
need a Chromium or Chrome binary on PATH.
"""

import datetime
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile

import uharfbuzz as hb
import yaml
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "brand")
FONT = os.path.join(ROOT, "assets", "fonts", "space-grotesk-latin.woff2")
TEXT_FONT = os.path.join(ROOT, "assets", "fonts", "inter-latin.woff2")
NAME = ["Challenges and Opportunities of Efficient",
        "and Performant Storage Systems"]

NAVY = "#1b2a4a"
DEEP = "#24375f"
BLUE = "#5577b3"
SKY = "#a9bfe3"
GOLD = "#e3b65c"
GOLD_TEXT = "#8a5d12"
PAPER = "#f5f7fb"
WHITE = "#ffffff"

# The Great Pyramid of Cheops cut into four courses, one per storage tier:
# a small, fast tier at the top (the gold capstone), a large, cold one at
# the base. The east face is in shadow.
ON_LIGHT = [GOLD, SKY, BLUE, DEEP]
ON_DARK = [GOLD, "#e3eaf7", SKY, BLUE]
SHADE = 0.86

W, H = 200, 127
GAP = 7


def shade(color):
    c = color.lstrip("#")
    return "#" + "".join(f"{round(int(c[i:i + 2], 16) * SHADE):02x}" for i in (0, 2, 4))


def faces(gap=GAP, n=4):
    """Return (course, west face, east face) polygons, top course first."""
    step = (H + gap) / n
    out = []
    for i in range(n):
        y0, y1 = i * step, i * step + step - gap
        h0, h1 = W / 2 * y0 / H, W / 2 * y1 / H
        c = W / 2
        west = [(c - h0, y0), (c, y0), (c, y1), (c - h1, y1)]
        east = [(c, y0), (c + h0, y0), (c + h1, y1), (c, y1)]
        if i == 0:
            west, east = west[1:], east[1:]
        out.append((i, west, east))
    return out


def points(poly):
    return " ".join(f"{round(x, 2):g},{round(y, 2):g}" for x, y in poly)


def pyramid(tones, flat=False, gap=GAP):
    out = []
    for i, west, east in faces(gap):
        out.append(f'<polygon points="{points(west)}" fill="{tones[i]}"/>')
        out.append(f'<polygon points="{points(east)}" fill="{tones[i] if flat else shade(tones[i])}"/>')
    return "".join(out)


class Wordmark:
    def __init__(self, path, weight=600):
        tt = TTFont(path)
        tt.flavor = None
        buf = io.BytesIO()
        tt.save(buf)
        blob = hb.Blob(buf.getvalue())
        self.face = hb.Face(blob)
        self.font = hb.Font(self.face)
        self.font.set_variations({"wght": weight})
        self.upem = self.face.upem
        self.cap = self.font.get_glyph_extents(self.font.get_nominal_glyph(ord("H"))).y_bearing

    def path(self, text, cap_height, x, baseline, tracking=0.02):
        """Return an SVG path for text and the x where its ink ends."""
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.font, buf, {"kern": True, "liga": True})
        s = cap_height / self.cap
        first = self.font.get_glyph_extents(buf.glyph_infos[0].codepoint).x_bearing
        pen_x = x / s - first
        parts = []
        end = x
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            sp = SVGPathPen(None, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
            tp = TransformPen(sp, (s, 0, 0, -s, (pen_x + pos.x_offset) * s, baseline))
            self.font.draw_glyph_with_pen(info.codepoint, tp)
            parts.append(sp.getCommands())
            ext = self.font.get_glyph_extents(info.codepoint)
            end = (pen_x + ext.x_bearing + ext.width) * s
            pen_x += pos.x_advance + tracking * self.upem
        return "".join(parts), end


def svg(w, h, body, title):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:g} {h:g}" '
        f'role="img" aria-label="{title}"><title>{title}</title>{body}</svg>\n'
    )


def write(name, text):
    with open(os.path.join(OUT, name), "w") as f:
        f.write(text)


def edition_page(year=None):
    """Return the front matter of the edition page for year, or the newest."""
    pages = sorted(f for f in os.listdir(ROOT) if re.fullmatch(r"\d{4}\.md", f))
    pages = [f for f in pages if front_matter(os.path.join(ROOT, f)).get("layout") == "cheops"]
    if year:
        pages = [f for f in pages if f == f"{year}.md"]
    if not pages:
        sys.exit(f"no edition page with layout: cheops for {year or 'any year'}")
    return front_matter(os.path.join(ROOT, pages[-1]))


def build_svgs(yy):
    wm = Wordmark(FONT)

    for suffix, tones in (("", ON_LIGHT), ("-white", ON_DARK)):
        write(f"cheops-mark{suffix}.svg", svg(W, H, pyramid(tones), "CHEOPS"))

    cap = H * 0.62
    tx = W + H * 0.3
    themes = (("", ON_LIGHT, NAVY, GOLD_TEXT), ("-white", ON_DARK, WHITE, GOLD))
    for name, year in (("cheops-logo", None), (f"cheops{yy}-logo", f"\u2019{yy}")):
        for suffix, tones, ink, accent in themes:
            d, end = wm.path("CHEOPS", cap, tx, H)
            body = pyramid(tones) + f'<path fill="{ink}" d="{d}"/>'
            if year:
                d2, end = wm.path(year, cap, end + cap * 0.06, H)
                body += f'<path fill="{accent}" d="{d2}"/>'
            title = "CHEOPS" + (year or "")
            write(f"{name}{suffix}.svg", svg(end + 1, H, body, title))

    # Full lockup: the wordmark over the workshop name, beside the mark.
    tf = Wordmark(TEXT_FONT, weight=500)
    big = H * 0.46
    small = H * 0.12
    fx = W + H * 0.22
    for suffix, tones, ink, _ in themes:
        d, end = wm.path("CHEOPS", big, fx, big)
        body = pyramid(tones) + f'<path fill="{ink}" d="{d}"/>'
        for i, line in enumerate(NAME):
            # The last line's descenders end at the bottom of the mark.
            base = H - small * 0.3 - (len(NAME) - 1 - i) * small * 1.7
            d2, e2 = tf.path(line, small, fx, base, tracking=0)
            body += f'<path fill="{ink}" d="{d2}"/>'
            end = max(end, e2)
        write(f"cheops-logo-full{suffix}.svg", svg(end + 1, H, body, "CHEOPS"))

    # App icon on a 32-unit grid, so each course fills whole pixels at 16 and
    # 32 px; scaled from the mark, the base blurred into the navy in a tab.
    # It is steeper than the mark.
    polys = []
    for i in range(4):
        y0, y1 = 4 + i * 6, 8 + i * 6
        h0, h1 = 14 * (y0 - 4) / 22, 14 * (y1 - 4) / 22
        poly = [(16 - h0, y0), (16 + h0, y0), (16 + h1, y1), (16 - h1, y1)]
        polys.append(f'<polygon points="{points(poly[1:] if i == 0 else poly)}" fill="{ON_DARK[i]}"/>')
    body = f'<rect width="32" height="32" rx="7" fill="{NAVY}"/>' + "".join(polys)
    write("cheops-icon.svg", svg(32, 32, body, "CHEOPS"))

    # The site template fills each course from a CSS variable.
    dark = f'{1 - SHADE:.2f}'
    marks = "".join(
        f'<polygon points="{points(west)}" fill="var(--mark-{i + 1})"/>'
        f'<polygon points="{points(east)}" fill="var(--mark-{i + 1})"/>'
        f'<polygon points="{points(east)}" fill="#000" fill-opacity="{dark}"/>'
        for i, west, east in faces())
    inc = (f'<svg class="{{{{ include.class | default: "mark" }}}}" viewBox="0 0 {W} {H}" '
           f'aria-hidden="true" focusable="false">{marks}</svg>\n')
    with open(os.path.join(ROOT, "_includes", "cheops-mark.svg"), "w") as f:
        f.write(inc)


def front_matter(path):
    with open(path) as f:
        m = re.match(r"---\n(.*?)\n---\n", f.read(), re.S)
    return yaml.safe_load(m.group(1))


def short_date(d):
    if isinstance(d, str):
        d = datetime.datetime.strptime(d, "%d %B %Y")
    return f"{d.day} {d:%b %Y}"


def social_html(page):
    deadlines = page["deadlines"]
    paper = next((d for d in deadlines if d["title"] == "Paper submission"), deadlines[0])
    due = "PAPERS DUE" if paper["title"] == "Paper submission" else paper["title"].upper()
    with open(os.path.join(OUT, "cheops-mark-white.svg")) as f:
        mark = f.read()
    fonts = "file://" + os.path.join(ROOT, "assets", "fonts")
    yy = str(page["year"])[2:]
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{{font-family:'Space Grotesk';src:url({fonts}/space-grotesk-latin.woff2) format('woff2');font-weight:300 700}}
@font-face{{font-family:Inter;src:url({fonts}/inter-latin.woff2) format('woff2');font-weight:100 900}}
@font-face{{font-family:'JetBrains Mono';src:url({fonts}/jetbrains-mono-latin.woff2) format('woff2');font-weight:400 800}}
html,body{{margin:0;width:1200px;height:630px;overflow:hidden}}
body{{background:radial-gradient(120% 110% at 85% 40%,#2a3f6b 0%,{NAVY} 62%);color:#fff;font-family:Inter,sans-serif;position:relative}}
.k{{position:absolute;left:72px;top:64px;font:700 18px 'JetBrains Mono',monospace;letter-spacing:.2em;color:{GOLD}}}
h1{{position:absolute;left:66px;top:100px;margin:0;font:600 160px/1 'Space Grotesk',sans-serif;letter-spacing:-.01em}}
h1 span{{color:{GOLD}}}
p{{position:absolute;left:72px;top:282px;margin:0;width:660px;font:500 29px/1.3 'Space Grotesk',sans-serif}}
.m{{position:absolute;left:72px;top:416px;font:700 25px/1.35 Inter,sans-serif}}
.m span{{display:block;font-weight:400;color:#c9d1e3}}
.d{{position:absolute;left:72px;bottom:56px;display:flex;align-items:center;gap:18px;font:700 16px 'JetBrains Mono',monospace;letter-spacing:.2em;color:{GOLD}}}
.d strong{{background:{GOLD};color:{NAVY};border-radius:8px;font:700 34px 'Space Grotesk',sans-serif;letter-spacing:-.01em;padding:4px 16px}}
.u{{position:absolute;right:72px;bottom:62px;font:700 22px Inter,sans-serif}}
.p{{position:absolute;right:72px;top:290px;width:290px}}
.p svg{{width:100%;height:auto;display:block}}
</style></head><body>
<div class="k">CALL FOR PAPERS · {page["conference"].upper()} WORKSHOP</div>
<h1>CHEOPS<span>’{yy}</span></h1>
<p>{page.get("edition", "")} Workshop on Challenges and Opportunities of Efficient and Performant Storage Systems</p>
<div class="m">{page["workshop_date"]} · {page["location"]}<span>Held in conjunction with {page["conference"]}</span></div>
<div class="d">{due} <strong>{short_date(paper["date"])}</strong></div>
<div class="u">cheops-workshop.github.io</div>
<div class="p">{mark}</div>
</body></html>"""


def chromium():
    for name in ("chromium", "chromium-browser", "google-chrome", "chrome"):
        if shutil.which(name):
            return name
    sys.exit("no Chromium or Chrome binary on PATH")


def shoot(html, png, w, h, transparent=False):
    # Snap Chromium cannot read /tmp, so the page goes next to this script.
    fd, src = tempfile.mkstemp(suffix=".html", dir=os.path.dirname(__file__))
    with os.fdopen(fd, "w") as f:
        f.write(html)
    args = [chromium(), "--headless", "--no-sandbox", "--disable-gpu",
            "--hide-scrollbars", f"--window-size={w},{h}",
            f"--screenshot={png}", "file://" + src]
    if transparent:
        args.insert(-1, "--default-background-color=00000000")
    try:
        subprocess.run(args, check=True, capture_output=True, timeout=120)
    finally:
        os.unlink(src)


def build_pngs(page):
    icon = "file://" + os.path.join(OUT, "cheops-icon.svg")
    for size, name in ((180, "apple-touch-icon.png"), (512, "cheops-icon-512.png"),
                       (32, "favicon-32.png")):
        html = (f'<html><body style="margin:0"><img src="{icon}" '
                f'width="{size}" height="{size}" style="display:block"></body></html>')
        shoot(html, os.path.join(OUT, name), size, size, transparent=True)

    yy = str(page["year"])[2:]
    shoot(social_html(page), os.path.join(OUT, f"cheops{yy}-social.png"), 1200, 630)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    page = edition_page(args[0] if args else None)
    os.makedirs(OUT, exist_ok=True)
    build_svgs(str(page["year"])[2:])
    if "--svg-only" not in sys.argv:
        build_pngs(page)
