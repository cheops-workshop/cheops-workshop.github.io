#!/usr/bin/env python3
"""Build the call-for-papers flyers.

Run from the repository root, after build.py:

    /tmp/brand-venv/bin/python _brand/flyers.py [_brand/flyers/cheopsYY.yml] [--site URL]

The file defaults to the newest one in _brand/flyers/. The script writes to
_brand/flyers/out/:

- an A4 flyer and a 4:5 social flyer in two styles, navy and horizon (navy
  top, light bottom), each as a vector PDF and a PNG;
- a 16:9 slide, as a PDF and a PNG;
- the call for papers as plain text, for mailing lists;
- the logos as transparent PNGs and SVGs, in logos/, for slides;
- an image of the website on a laptop and a phone, to announce the site.
  It shows the live site, or the page at --site, for example
  http://127.0.0.1:4000/ from jekyll serve.

If pptxgenjs is installed (npm install --prefix _brand), it also writes
editable PowerPoint versions of the flyers and the slide.
"""

import argparse
import base64
import glob
import html
import io
import json
import os
import re
import shutil
import subprocess
import textwrap

import segno
import yaml

import build

ROOT = build.ROOT
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "flyers", "out")
FONTS = "file://" + os.path.join(ROOT, "assets", "fonts")
MUTED = "#5d6475"
LINE = "#e1e6ef"
ACCENT = "#2c4677"
SOFT = "#c9d1e3"
HORIZON = 596
STYLES = ("navy", "horizon")

def esc(text):
    """Escape text and turn **bold** into <b>."""
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(str(text)))


def logo_svg(yy):
    """The edition logo for navy backgrounds, used as each flyer's title."""
    with open(os.path.join(build.OUT, f"cheops{yy}-logo-white.svg")) as f:
        return f.read()


def style_css(kind, style):
    """CSS that puts the title area of a flyer on navy."""
    navy, gold = build.NAVY, build.GOLD
    glow = f"radial-gradient(120% 100% at 85% 40%,#2a3f6b 0%,{navy} 65%)"
    dark = (f".dark{{color:#fff}} .dark h1 span,.dark .k{{color:{gold}}} "
            f".dark .with{{color:{SOFT}}}")
    if kind == "a4":
        if style == "horizon":
            return dark + f"header{{border-bottom:none;background:linear-gradient(180deg,{navy},{build.DEEP})}}"
        return dark + f"header{{border-bottom:none;background:{glow}}}"
    if style == "horizon":
        return dark + (f"body{{background:linear-gradient(180deg,{navy} 0,{build.DEEP} {HORIZON}px,"
                       f"{build.PAPER} {HORIZON}px)}}")
    return dark + f"""
body{{background:{glow}}} body,h1,h2,.when,footer b{{color:#fff}}
.dates .k,footer p{{color:{SOFT}}}
.dates .key b{{background:{gold};color:{navy}}} .dates .key .k,.k{{color:{gold}}}
.chips span{{background:rgba(255,255,255,.07);border-color:rgba(255,255,255,.28)}}
footer{{border-top-color:rgba(255,255,255,.5)}}"""

def qr(url, kind):
    buf = io.BytesIO()
    opts = {"border": 0, "dark": build.NAVY}
    if kind == "svg":
        opts.update(xmldecl=False, svgns=True, omitsize=True)
    else:
        opts.update(scale=12)
    segno.make(url, error="m").save(buf, kind=kind, **opts)
    return buf.getvalue()


def committee(page_path, heading):
    """Return the list under a heading of the edition page, links as plain text."""
    with open(page_path) as f:
        text = f.read()
    m = re.search(rf"^#+ {re.escape(heading)}\s*$(.*?)(?=^#|\Z)", text, re.M | re.S)
    if not m:
        return []
    items = re.findall(r"^- (.+)$", m.group(1), re.M)
    return [re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", i).strip() for i in items]


def load(path):
    with open(path) as f:
        data = yaml.safe_load(f)
    page = build.front_matter(os.path.join(ROOT, data["page"]))
    for d in page["deadlines"]:
        d["short"] = build.short_date(d["date"])
        d["key"] = d["title"] == data["key_deadline"]
    data["p"] = page
    data["committee"] = committee(os.path.join(ROOT, data["page"]), "Program Committee")
    data["yy"] = str(page["year"])[2:]
    data["host"] = data["url"].split("//")[1].rstrip("/")
    return data


BASE_CSS = f"""
@font-face{{font-family:Montserrat;src:url({FONTS}/montserrat-latin.woff2) format('woff2');font-weight:100 900}}
@font-face{{font-family:Montserrat;src:url({FONTS}/montserrat-latin-ext.woff2) format('woff2');font-weight:100 900;unicode-range:U+0100-02BA,U+1E00-1EFF}}
@font-face{{font-family:Inter;src:url({FONTS}/inter-latin.woff2) format('woff2');font-weight:100 900}}
@font-face{{font-family:Inter;src:url({FONTS}/inter-latin-ext.woff2) format('woff2');font-weight:100 900;unicode-range:U+0100-02BA,U+1E00-1EFF}}
@font-face{{font-family:'JetBrains Mono';src:url({FONTS}/jetbrains-mono-latin.woff2) format('woff2');font-weight:400 800}}
:root{{--navy:{build.NAVY};--gold:{build.GOLD_TEXT};--accent:{ACCENT};
--ink:{build.NAVY};--muted:{MUTED};--line:{LINE};--paper:{build.PAPER}}}
*{{box-sizing:border-box;margin:0;padding:0}}
html{{-webkit-print-color-adjust:exact;print-color-adjust:exact}}
body{{font-family:Inter,sans-serif;color:var(--ink)}}
.k{{font:700 9pt 'JetBrains Mono',monospace;letter-spacing:.2em;text-transform:uppercase}}
h1{{font:600 1em/0.95 Montserrat,sans-serif;letter-spacing:-.01em}}
h1 span,.k{{color:var(--gold)}}
h1 svg{{display:block;width:auto}}
"""


def a4(d, style):
    p = d["p"]
    topics = "".join(f"<li>{esc(t['long'])}</li>" for t in d["topics"])
    dates = "".join(
        f'<tr class="{"key" if x["key"] else ""}"><td>{esc(x["title"])}</td>'
        f'<td>{esc(x["short"])}</td></tr>' for x in p["deadlines"])
    sub = "".join(f"<p>{esc(s)}</p>" for s in d["submission"])
    chairs = "".join(
        f'<div><div class="k">{esc(c["role"])}</div><b>{esc(c["name"])}</b>'
        f'<span>{esc(c["org"])}</span></div>' for c in d["chairs"])
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>CHEOPS’{d["yy"]} call for papers</title><style>{BASE_CSS}
@page{{size:A4;margin:0}}
html,body{{width:210mm;height:297mm;overflow:hidden}}
body{{display:flex;flex-direction:column;font-size:10pt;line-height:1.4}}
header{{background:{build.NAVY};padding:11mm 16mm 10mm;position:relative}}
header .top{{display:flex;justify-content:space-between;margin-bottom:7mm}}
header .top .k:last-child{{text-transform:none;letter-spacing:.04em}}
header h1 svg{{height:19mm}}
header h2{{font:500 14pt/1.3 Montserrat,sans-serif;margin:6mm 0 4mm;max-width:150mm}}
header .when{{font-weight:700;font-size:12pt}}
header .with{{font-size:11pt;color:var(--muted);margin-top:1mm}}
main{{flex:1;padding:7mm 16mm 0;display:flex;flex-direction:column}}
.intro{{font-size:11pt;line-height:1.45;max-width:165mm}}
main .k{{margin:6mm 0 3mm}}
ul{{list-style:none;columns:2;column-gap:10mm}}
li{{break-inside:avoid;position:relative;padding:0 0 1.6mm 5.5mm}}
li::before{{content:'';position:absolute;left:0;top:.45em;width:2.2mm;height:2.2mm;background:var(--accent)}}
.cols{{display:grid;grid-template-columns:1fr 1fr;gap:10mm;margin-top:auto;padding-bottom:6mm}}
.cols>div{{border-top:1.2pt solid var(--navy)}}
.cols .k{{margin:3mm 0 2mm}}
table{{width:100%;border-collapse:collapse}}
td{{padding:1.3mm 0;border-bottom:.5pt solid var(--line)}}
td:last-child{{text-align:right;font-weight:700;white-space:nowrap}}
tr.key td{{color:var(--gold);font-weight:700}}
.sub p{{margin-bottom:2mm}}
.sub .osr{{color:var(--muted);font-size:9.5pt}}
footer{{background:var(--paper);border-top:.5pt solid var(--line);padding:5mm 16mm;display:flex;gap:8mm;align-items:center}}
footer .chairs{{flex:1;display:grid;grid-template-columns:repeat(3,1fr);gap:6mm;font-size:9.5pt;line-height:1.35}}
footer .k{{font-size:7.5pt;margin-bottom:1.5mm}}
footer b{{display:block;font-size:10.5pt}}
footer span{{color:var(--muted)}}
footer .qr{{width:21mm;background:#fff;padding:1.8mm;border:.5pt solid var(--line);border-radius:1.5mm}}
footer .qr svg{{display:block;width:100%;height:auto}}
{style_css("a4", style)}
</style></head><body>
<header class="dark">
  <div class="top"><span class="k">Call for papers</span><span class="k">{esc(d["host"])}</span></div>
  <h1>{logo_svg(d["yy"])}</h1>
  <h2>{esc(p["edition"])} Workshop on Challenges and Opportunities of Efficient and Performant Storage Systems</h2>
  <div class="when">{esc(p["workshop_date"])} · {esc(p["location"])}</div>
  <div class="with">Held in conjunction with {esc(p["conference"])}</div>
</header>
<main>
  <p class="intro">{esc(d["intro"])}</p>
  <div class="k">Topics include, but are not limited to</div>
  <ul>{topics}</ul>
  <div class="cols">
    <div><div class="k">Important dates (AoE)</div><table>{dates}</table></div>
    <div class="sub"><div class="k">Submissions</div>{sub}<p class="osr">{esc(d["osr"])}</p></div>
  </div>
</main>
<footer><div class="chairs">{chairs}</div><div class="qr">{qr(d["url"], "svg").decode()}</div></footer>
</body></html>"""


def social_dates(p):
    return [x for x in p["deadlines"] if "submission" in x["title"] or "notification" in x["title"]]


def social(d, style):
    p = d["p"]
    topics = "".join(f"<span>{esc(t['short'])}</span>" for t in d["topics"])
    dates = "".join(
        f'<div class="{"key" if x["key"] else ""}"><div class="k">{esc(x["title"])}</div>'
        f'<b>{esc(x["short"])}</b></div>' for x in social_dates(p))
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>CHEOPS’{d["yy"]} call for papers</title><style>{BASE_CSS}
@page{{size:1080px 1350px;margin:0}}
html,body{{width:1080px;height:1350px;overflow:hidden}}
body{{background:{build.NAVY};padding:72px 80px 64px;display:flex;flex-direction:column;position:relative}}
.k{{font-size:17px}}
.top{{display:flex;justify-content:space-between}}
.top .k:last-child{{text-transform:none;letter-spacing:.04em}}
h1{{margin:76px 0 48px}}
h1 svg{{height:104px}}
h2{{font:500 36px/1.25 Montserrat,sans-serif;max-width:860px}}
.when{{font:700 29px Inter,sans-serif;margin-top:28px}}
.with{{font-size:25px;color:var(--muted);margin-top:6px}}
.dates{{display:grid;grid-template-columns:repeat(3,1fr);gap:24px;margin-top:72px}}
.dates .k{{font-size:15px;color:var(--muted);margin-bottom:12px}}
.dates b{{font:600 40px Montserrat,sans-serif;display:inline-block}}
.dates .key b{{background:var(--navy);color:#fff;padding:4px 16px;margin-left:-16px;border-radius:8px}}
.dates .key .k{{color:var(--gold)}}
.topics{{margin-top:68px}}
.topics .k{{margin-bottom:20px}}
.chips{{display:flex;flex-wrap:wrap;gap:10px}}
.chips span{{font-size:19px;padding:7px 16px;border:1.5px solid var(--line);border-radius:999px;background:#fff}}
footer{{margin-top:auto;border-top:2px solid var(--navy);padding-top:26px}}
footer b{{font:600 36px Montserrat,sans-serif;display:block}}
footer p{{font-size:20px;color:var(--muted);margin-top:8px}}
{style_css("social", style)}
</style></head><body>
<div class="dark">
<div class="top"><span class="k">Call for papers</span><span class="k">{esc(p["conference"])} workshop</span></div>
<h1>{logo_svg(d["yy"])}</h1>
<h2>{esc(p["edition"])} Workshop on Challenges and Opportunities of Efficient and Performant Storage Systems</h2>
<div class="when">{esc(p["workshop_date"])} · {esc(p["location"])}</div>
<div class="with">Held in conjunction with {esc(p["conference"])}</div>
</div>
<div class="dates">{dates}</div>
<div class="topics"><div class="k">Topics include</div><div class="chips">{topics}</div></div>
<footer><b>{esc(d["host"])}</b><p>{esc(d["social_footer"])}</p></footer>
</body></html>"""


def slide_dates(p):
    return [x for x in p["deadlines"] if x["title"].lower() != "workshop"]


def slide(d):
    """A 16:9 slide for the end of a talk or a break between sessions."""
    p = d["p"]
    gold = build.GOLD
    dates = "".join(
        f'<div class="{"key" if x["key"] else ""}"><div class="k">{esc(x["title"])}</div>'
        f'<b>{esc(x["short"])}</b></div>' for x in slide_dates(p))
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>CHEOPS’{d["yy"]} call for papers</title><style>{BASE_CSS}
@page{{size:1920px 1080px;margin:0}}
html,body{{width:1920px;height:1080px;overflow:hidden}}
body{{background:radial-gradient(120% 100% at 85% 35%,#2a3f6b 0%,{build.NAVY} 65%);color:#fff;
 padding:80px 110px 72px;display:flex;flex-direction:column;position:relative}}
.k,h1 span{{color:{gold}}}
.k{{font-size:20px}}
.top{{display:flex;justify-content:space-between}}
.top .k:last-child{{text-transform:none;letter-spacing:.04em}}
h1{{margin:76px 0 48px}}
h1 svg{{height:170px}}
h2{{font:500 42px/1.25 Montserrat,sans-serif;max-width:1400px}}
.when{{font:700 34px Inter,sans-serif;margin-top:28px}}
.with{{font-size:28px;color:{SOFT};margin-top:6px}}
.dates{{display:flex;gap:72px;margin-top:auto}}
.dates .k{{font-size:17px;color:{SOFT};margin-bottom:14px}}
.dates b{{font:600 48px Montserrat,sans-serif;display:inline-block}}
.dates .key .k{{color:{gold}}}
.dates .key b{{background:{gold};color:{build.NAVY};padding:4px 18px;margin-left:-18px;border-radius:10px}}
footer{{margin:44px 300px 0 0;border-top:2px solid rgba(255,255,255,.5);padding-top:26px}}
footer b{{font:600 40px Montserrat,sans-serif;display:block}}
footer p{{font-size:24px;color:{SOFT};margin-top:8px}}
.qr{{position:absolute;right:110px;bottom:72px;width:200px;background:#fff;padding:14px;border-radius:12px}}
.qr svg{{display:block;width:100%;height:auto}}
</style></head><body>
<div class="top"><span class="k">Call for papers</span><span class="k">{esc(p["conference"])} workshop</span></div>
<h1>{logo_svg(d["yy"])}</h1>
<h2>{esc(p["edition"])} Workshop on Challenges and Opportunities of Efficient and Performant Storage Systems</h2>
<div class="when">{esc(p["workshop_date"])} · {esc(p["location"])}</div>
<div class="with">Held in conjunction with {esc(p["conference"])}</div>
<div class="dates">{dates}</div>
<footer><b>{esc(d["host"])}</b><p>{esc(d["social_footer"])}</p></footer>
<div class="qr">{qr(d["url"], "svg").decode()}</div>
</body></html>"""


def site_shots(url, name):
    """Screenshot the website at laptop and phone width. Returns the two PNG paths."""
    shots = []
    for kind, w, h in (("desktop", 1440, 900), ("phone", 390, 844)):
        png = os.path.join(OUT, f".{name}-{kind}.png")
        subprocess.run([build.chromium(), "--headless", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                        "--force-device-scale-factor=2", f"--window-size={w},{h}", f"--screenshot={png}", url],
                       check=True, capture_output=True, timeout=120)
        shots.append(png)
    return shots


def site_image(d, desktop, phone):
    """The website on a laptop and a phone, with a short announcement, at 16:9."""
    p = d["p"]
    gold = build.GOLD
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>CHEOPS’{d["yy"]} website</title><style>{BASE_CSS}
@page{{size:1600px 900px;margin:0}}
html,body{{width:1600px;height:900px;overflow:hidden}}
body{{background:radial-gradient(120% 100% at 80% 30%,#2a3f6b 0%,{build.NAVY} 65%);color:#fff;position:relative}}
.text{{position:absolute;left:90px;top:110px;width:500px}}
.k,h1 span{{color:{gold}}}
.k{{font-size:18px}}
h1{{margin:44px 0 34px}}
h1 svg{{width:500px;height:auto}}
h2{{font:500 34px/1.2 Montserrat,sans-serif}}
.when{{font:700 24px Inter,sans-serif;margin-top:26px}}
.with{{font-size:21px;color:{SOFT};margin-top:4px}}
.host{{position:absolute;left:90px;bottom:84px;font:600 34px Montserrat,sans-serif}}
.laptop{{position:absolute;left:690px;top:150px;width:830px}}
.screen{{background:#0c1426;border-radius:18px 18px 4px 4px;padding:14px;box-shadow:0 30px 80px rgba(0,0,0,.45)}}
.screen img{{display:block;width:100%;border-radius:4px}}
.base{{height:22px;margin:0 -50px;background:linear-gradient(180deg,#c9d1e3,#8a96b3);border-radius:0 0 14px 14px}}
.phone{{position:absolute;left:600px;top:400px;width:214px;background:#0c1426;padding:9px;border-radius:34px;
 box-shadow:0 30px 70px rgba(0,0,0,.5)}}
.phone img{{display:block;width:100%;border-radius:26px}}
</style></head><body>
<div class="text">
  <div class="k">The website is live</div>
  <h1>{logo_svg(d["yy"])}</h1>
  <h2>Call for papers, important dates and submission details</h2>
  <div class="when">{esc(p["workshop_date"])} · {esc(p["location"])}</div>
  <div class="with">Held in conjunction with {esc(p["conference"])}</div>
</div>
<div class="host">{esc(d["host"])}</div>
<div class="laptop"><div class="screen"><img src="file://{desktop}" alt=""></div><div class="base"></div></div>
<div class="phone"><img src="file://{phone}" alt=""></div>
</body></html>"""


LOGOS = ("cheops{yy}-logo", "cheops-logo", "cheops-logo-full", "cheops-mark")
LOGO_HEIGHT = 480


def export_logos(yy):
    """Write each logo as a transparent PNG and an SVG to OUT/logos/, for slides.

    The plain files are for light backgrounds and the -white files for navy or
    dark ones. Returns the path of the white edition logo PNG.
    """
    out = os.path.join(OUT, "logos")
    os.makedirs(out, exist_ok=True)
    for base in LOGOS:
        for suffix in ("", "-white"):
            name = base.format(yy=yy) + suffix
            src = os.path.join(build.OUT, name + ".svg")
            with open(src) as f:
                vb = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', f.read())
            w = round(float(vb.group(1)) / float(vb.group(2)) * LOGO_HEIGHT)
            html = (f'<html><body style="margin:0"><img src="file://{src}" width="{w}" '
                    f'height="{LOGO_HEIGHT}" style="display:block"></body></html>')
            build.shoot(html, os.path.join(out, name + ".png"), w, LOGO_HEIGHT, transparent=True)
            shutil.copy(src, os.path.join(out, name + ".svg"))
    return os.path.join(out, f"cheops{yy}-logo-white.png")


def plain(text):
    return re.sub(r"\*\*(.+?)\*\*", r"\1", str(text))


def text_cfp(d):
    """The call for papers as plain text, wrapped at 72 columns, for mailing lists."""
    p = d["p"]
    para = lambda t: textwrap.fill(plain(t), 72)
    item = lambda t: textwrap.fill(plain(t), 72, initial_indent="  - ", subsequent_indent="    ")
    out = [
        "CALL FOR PAPERS", "",
        para(f"CHEOPS’{d['yy']}: {p['edition']} Workshop on Challenges and Opportunities "
             "of Efficient and Performant Storage Systems"),
        "",
        f"{p['workshop_date']} · {p['location']}",
        f"Held in conjunction with {p['conference']}",
        d["url"], "",
        para(d["intro"]), "",
        "Topics include, but are not limited to:", "",
        *[item(t["long"]) for t in d["topics"]], "",
        "Important dates (AoE):", "",
    ]
    width = max(len(x["title"]) for x in p["deadlines"]) + 4
    out += [f"  {x['title']:<{width}}{x['short']}" for x in p["deadlines"]]
    out += ["", "Submissions:", "", *[item(t) for t in d["submission"]], item(d["osr"]), "",
            "Organizers:", ""]
    width = max(len(c["role"]) for c in d["chairs"]) + 3
    out += [textwrap.fill(f"{c['name']}, {c['org']}", 72, initial_indent=f"  {c['role'] + ':':<{width}}",
                          subsequent_indent=" " * (width + 2)) for c in d["chairs"]]
    if d["committee"]:
        out += ["", "Program committee:", "", *[item(m) for m in d["committee"]]]
    out += ["", f"More information: {d['url']}", ""]
    return "\n".join(out)


def render(page_html, name, w, h):
    # Snap Chromium cannot read /tmp, so the page goes next to this script.
    src = os.path.join(HERE, f".{name}.html")
    with open(src, "w") as f:
        f.write(page_html)
    try:
        base = [build.chromium(), "--headless", "--no-sandbox", "--disable-gpu",
                "--hide-scrollbars", "--force-device-scale-factor=2",
                f"--window-size={w},{h}"]
        url = "file://" + src
        subprocess.run(base + ["--no-pdf-header-footer", f"--print-to-pdf={OUT}/{name}.pdf", url],
                       check=True, capture_output=True, timeout=120)
        subprocess.run(base + [f"--screenshot={OUT}/{name}.png", url],
                       check=True, capture_output=True, timeout=120)
    finally:
        os.unlink(src)


def chips(labels, pt, x0, width, pad, gap):
    """Lay out tags left to right, wrapping at width. Sizes are in inches."""
    inter = build.Wordmark(os.path.join(ROOT, "assets", "fonts", "inter-latin.woff2"), 400)
    out, x, row = [], x0, 0
    for label in labels:
        buf = build.hb.Buffer()
        buf.add_str(label)
        buf.guess_segment_properties()
        build.hb.shape(inter.font, buf)
        w = sum(p.x_advance for p in buf.glyph_positions) / inter.upem * pt / 72
        w += 2 * pad + 0.02
        if x + w > x0 + width:
            x, row = x0, row + 1
        out.append({"text": label, "x": x, "row": row, "w": w})
        x += w + gap
    return out


def read_bytes(path):
    with open(path, "rb") as f:
        return f.read()


def logo_ratio(yy):
    with open(os.path.join(build.OUT, f"cheops{yy}-logo-white.svg")) as f:
        vb = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', f.read())
    return float(vb.group(1)) / float(vb.group(2))


def export_json(d, path):
    """Write the flyer content that flyers-pptx.js reads."""
    p = d["p"]
    out = {
        "yy": d["yy"], "host": d["host"], "url": d["url"], "intro": d["intro"],
        "edition": p["edition"], "conference": p["conference"],
        "workshop_date": p["workshop_date"], "location": p["location"],
        "deadlines": [{"title": x["title"], "short": x["short"], "key": x["key"]}
                      for x in p["deadlines"]],
        "social_dates": [x["title"] for x in social_dates(p)],
        "slide_dates": [x["title"] for x in slide_dates(p)],
        "topics": d["topics"], "submission": d["submission"], "osr": d["osr"],
        "social_footer": d["social_footer"], "chairs": d["chairs"],
        "colors": {"navy": build.NAVY, "deep": build.DEEP, "gold": build.GOLD,
                   "gold_text": build.GOLD_TEXT, "accent": ACCENT, "muted": MUTED,
                   "line": LINE, "paper": build.PAPER, "soft": SOFT},
        "styles": STYLES, "horizon": HORIZON / 144,
        "qr_png": base64.b64encode(qr(d["url"], "png")).decode(),
        "logo_png": base64.b64encode(read_bytes(d["logo_png"])).decode(),
        "logo_ratio": logo_ratio(d["yy"]),
        "social_chips": chips([t["short"] for t in d["topics"]], 9.5, 0.556, 6.39, 0.12, 0.07),
    }
    with open(path, "w") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)


def pptx(json_path):
    if not shutil.which("node") or not os.path.isdir(os.path.join(HERE, "node_modules", "pptxgenjs")):
        print("skipped PowerPoint: run 'npm install --prefix _brand' first")
        return
    subprocess.run(["node", os.path.join(HERE, "flyers-pptx.js"), json_path, OUT], check=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Build the call-for-papers flyers.")
    ap.add_argument("yml", nargs="?", help="flyer text, default: the newest _brand/flyers/cheops*.yml")
    ap.add_argument("--site", help="website to show in the site image, default: the live site")
    args = ap.parse_args()
    src = args.yml or sorted(glob.glob(os.path.join(HERE, "flyers", "cheops*.yml")))[-1]
    data = load(src)
    os.makedirs(OUT, exist_ok=True)
    data["logo_png"] = export_logos(data["yy"])
    name = f"cheops{data['yy']}-cfp"
    for style in STYLES:
        suffix = "" if style == "navy" else f"-{style}"
        render(a4(data, style), f"{name}-a4{suffix}", 794, 1123)
        render(social(data, style), f"{name}-social{suffix}", 1080, 1350)
    render(slide(data), f"{name}-slide", 1920, 1080)
    with open(os.path.join(OUT, f"{name}.txt"), "w") as f:
        f.write(text_cfp(data))
    shots = site_shots(args.site or data["url"], name)
    try:
        render(site_image(data, *shots), f"cheops{data['yy']}-site", 1600, 900)
    finally:
        for png in shots:
            os.unlink(png)
    export_json(data, os.path.join(OUT, f"{name}.json"))
    pptx(os.path.join(OUT, f"{name}.json"))
    print(f"wrote {name}-* to {os.path.relpath(OUT, ROOT)}/")
