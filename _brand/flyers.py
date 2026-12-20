#!/usr/bin/env python3
"""Build the call-for-papers flyers.

Run from the repository root, after build.py:

    /tmp/brand-venv/bin/python _brand/flyers.py [_brand/flyers/cheopsYY.yml]

The file defaults to the newest one in _brand/flyers/. The script writes an
A4 flyer and a 4:5 social flyer, each as a vector PDF and a PNG, to
_brand/flyers/out/. If pptxgenjs is installed (npm install --prefix _brand),
it also writes editable PowerPoint versions.
"""

import base64
import glob
import html
import io
import json
import os
import re
import shutil
import subprocess
import sys

import segno
import yaml

import build

ROOT = build.ROOT
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "flyers", "out")
FONTS = "file://" + os.path.join(ROOT, "assets", "fonts")
SOFT = "#dbe9f6"


def esc(text):
    """Escape text and turn **bold** into <b>."""
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(str(text)))


def mark_svg():
    with open(os.path.join(build.OUT, "cheops-mark-white.svg")) as f:
        return f.read()


def qr(url, kind):
    buf = io.BytesIO()
    opts = {"border": 0, "dark": build.NAVY}
    if kind == "svg":
        opts.update(xmldecl=False, svgns=True, omitsize=True)
    else:
        opts.update(scale=12)
    segno.make(url, error="m").save(buf, kind=kind, **opts)
    return buf.getvalue()


def load(path):
    with open(path) as f:
        data = yaml.safe_load(f)
    page = build.front_matter(os.path.join(ROOT, data["page"]))
    for d in page["deadlines"]:
        d["short"] = build.short_date(d["date"])
        d["key"] = d["title"] == data["key_deadline"]
    data["p"] = page
    data["yy"] = str(page["year"])[2:]
    data["host"] = data["url"].split("//")[1].rstrip("/")
    return data


BASE_CSS = f"""
@font-face{{font-family:'Space Grotesk';src:url({FONTS}/space-grotesk-latin.woff2) format('woff2');font-weight:300 700}}
@font-face{{font-family:'Space Grotesk';src:url({FONTS}/space-grotesk-latin-ext.woff2) format('woff2');font-weight:300 700;unicode-range:U+0100-02BA,U+1E00-1EFF}}
@font-face{{font-family:Inter;src:url({FONTS}/inter-latin.woff2) format('woff2');font-weight:100 900}}
@font-face{{font-family:Inter;src:url({FONTS}/inter-latin-ext.woff2) format('woff2');font-weight:100 900;unicode-range:U+0100-02BA,U+1E00-1EFF}}
@font-face{{font-family:'JetBrains Mono';src:url({FONTS}/jetbrains-mono-latin.woff2) format('woff2');font-weight:400 800}}
:root{{--navy:{build.NAVY};--blue:{build.BLUE};--soft:{SOFT};
--ink:#15263a;--muted:#52677b;--line:#d5e1eb;--paper:#f3f7fa}}
*{{box-sizing:border-box;margin:0;padding:0}}
html{{-webkit-print-color-adjust:exact;print-color-adjust:exact}}
body{{font-family:Inter,sans-serif;color:var(--ink)}}
.k{{font:700 9pt 'JetBrains Mono',monospace;letter-spacing:.2em;text-transform:uppercase}}
h1{{font:600 1em/0.95 'Space Grotesk',sans-serif;letter-spacing:-.01em}}
.mark svg{{display:block;width:100%;height:auto}}
"""


def a4(d):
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
header{{background:var(--blue);color:#fff;padding:11mm 16mm 10mm;position:relative}}
header .top{{display:flex;justify-content:space-between;margin-bottom:7mm}}
header .top .k:last-child{{text-transform:none;letter-spacing:.04em}}
header h1{{font-size:66pt}}
header h2{{font:500 14pt/1.3 'Space Grotesk',sans-serif;margin:5mm 0 4mm;max-width:118mm}}
header .when{{font-weight:700;font-size:12pt}}
header .with{{font-size:11pt;color:var(--soft);margin-top:1mm}}
header .mark{{position:absolute;right:16mm;bottom:11mm;width:42mm}}
main{{flex:1;padding:7mm 16mm 0;display:flex;flex-direction:column}}
.intro{{font-size:11pt;line-height:1.45;max-width:165mm}}
main .k{{color:var(--blue);margin:6mm 0 3mm}}
ul{{list-style:none;columns:2;column-gap:10mm}}
li{{break-inside:avoid;position:relative;padding:0 0 1.6mm 5.5mm}}
li::before{{content:'';position:absolute;left:0;top:.45em;width:2.2mm;height:2.2mm;background:var(--blue)}}
.cols{{display:grid;grid-template-columns:1fr 1fr;gap:10mm;margin-top:auto;padding-bottom:6mm}}
.cols>div{{border-top:1.2pt solid var(--blue)}}
.cols .k{{margin:3mm 0 2mm}}
table{{width:100%;border-collapse:collapse}}
td{{padding:1.3mm 0;border-bottom:.5pt solid var(--line)}}
td:last-child{{text-align:right;font-weight:700;white-space:nowrap}}
tr.key td{{color:var(--blue);font-weight:700}}
.sub p{{margin-bottom:2mm}}
.sub .osr{{color:var(--muted);font-size:9.5pt}}
footer{{background:var(--paper);border-top:.5pt solid var(--line);padding:5mm 16mm;display:flex;gap:8mm;align-items:center}}
footer .chairs{{flex:1;display:grid;grid-template-columns:repeat(3,1fr);gap:6mm;font-size:9.5pt;line-height:1.35}}
footer .k{{color:var(--blue);font-size:7.5pt;margin-bottom:1.5mm}}
footer b{{display:block;font-size:10.5pt}}
footer span{{color:var(--muted)}}
footer .qr{{width:21mm;background:#fff;padding:1.8mm;border:.5pt solid var(--line)}}
footer .qr svg{{display:block;width:100%;height:auto}}
</style></head><body>
<header>
  <div class="top"><span class="k">Call for papers</span><span class="k">{esc(d["host"])}</span></div>
  <h1>CHEOPS’{d["yy"]}</h1>
  <h2>{esc(p["edition"])} Workshop on Challenges and Opportunities of Efficient and Performant Storage Systems</h2>
  <div class="when">{esc(p["workshop_date"])} · {esc(p["location"])}</div>
  <div class="with">Held in conjunction with {esc(p["conference"])}</div>
  <div class="mark">{mark_svg()}</div>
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


def social(d):
    p = d["p"]
    topics = "".join(f"<span>{esc(t['short'])}</span>" for t in d["topics"])
    dates = "".join(
        f'<div class="{"key" if x["key"] else ""}"><div class="k">{esc(x["title"])}</div>'
        f'<b>{esc(x["short"])}</b></div>' for x in social_dates(p))
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>CHEOPS’{d["yy"]} call for papers</title><style>{BASE_CSS}
@page{{size:1080px 1350px;margin:0}}
html,body{{width:1080px;height:1350px;overflow:hidden}}
body{{background:var(--blue);color:#fff;padding:72px 80px 64px;display:flex;flex-direction:column;position:relative}}
.k{{font-size:17px}}
.top{{display:flex;justify-content:space-between}}
.top .k:last-child{{text-transform:none;letter-spacing:.04em}}
h1{{font-size:164px;margin:60px 0 36px}}
h2{{font:500 36px/1.25 'Space Grotesk',sans-serif;max-width:620px}}
.when{{font:700 29px Inter,sans-serif;margin-top:28px}}
.with{{font-size:25px;color:var(--soft);margin-top:6px}}
.mark{{position:absolute;right:80px;top:420px;width:250px}}
.dates{{display:grid;grid-template-columns:repeat(3,1fr);gap:24px;margin-top:72px}}
.dates .k{{font-size:15px;color:var(--soft);margin-bottom:12px}}
.dates b{{font:600 40px 'Space Grotesk',sans-serif;display:inline-block}}
.dates .key b{{background:#fff;color:var(--blue);padding:4px 16px;margin-left:-16px}}
.dates .key .k{{color:#fff}}
.topics{{margin-top:68px}}
.topics .k{{margin-bottom:20px;color:var(--soft)}}
.chips{{display:flex;flex-wrap:wrap;gap:10px}}
.chips span{{font-size:19px;padding:7px 14px;border:1.5px solid rgba(255,255,255,.55)}}
footer{{margin-top:auto;border-top:2px solid rgba(255,255,255,.6);padding-top:26px}}
footer b{{font:600 36px 'Space Grotesk',sans-serif;display:block}}
footer p{{font-size:20px;color:var(--soft);margin-top:8px}}
</style></head><body>
<div class="top"><span class="k">Call for papers</span><span class="k">{esc(p["conference"])} workshop</span></div>
<h1>CHEOPS’{d["yy"]}</h1>
<h2>{esc(p["edition"])} Workshop on Challenges and Opportunities of Efficient and Performant Storage Systems</h2>
<div class="when">{esc(p["workshop_date"])} · {esc(p["location"])}</div>
<div class="with">Held in conjunction with {esc(p["conference"])}</div>
<div class="mark">{mark_svg()}</div>
<div class="dates">{dates}</div>
<div class="topics"><div class="k">Topics include</div><div class="chips">{topics}</div></div>
<footer><b>{esc(d["host"])}</b><p>{esc(d["social_footer"])}</p></footer>
</body></html>"""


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


def export_json(d, path):
    """Write the flyer content that flyers-pptx.js reads."""
    rows, mw, mh = build.blocks(build.PYRAMID)
    p = d["p"]
    out = {
        "yy": d["yy"], "host": d["host"], "url": d["url"], "intro": d["intro"],
        "edition": p["edition"], "conference": p["conference"],
        "workshop_date": p["workshop_date"], "location": p["location"],
        "deadlines": [{"title": x["title"], "short": x["short"], "key": x["key"]}
                      for x in p["deadlines"]],
        "social_dates": [x["title"] for x in social_dates(p)],
        "topics": d["topics"], "submission": d["submission"], "osr": d["osr"],
        "social_footer": d["social_footer"], "chairs": d["chairs"],
        "mark": {"w": mw, "h": mh, "blocks": [
            {"x": x, "y": y, "w": build.BW, "h": build.BH, "tier": t} for x, y, t in rows]},
        "tiers_on_blue": build.ON_BLUE,
        "colors": {"navy": build.NAVY, "blue": build.BLUE, "sky": build.SKY, "soft": SOFT},
        "qr_png": base64.b64encode(qr(d["url"], "png")).decode(),
        "social_chips": chips([t["short"] for t in d["topics"]], 9.5, 0.556, 6.39, 0.1, 0.07),
    }
    with open(path, "w") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)


def pptx(json_path):
    if not shutil.which("node") or not os.path.isdir(os.path.join(HERE, "node_modules", "pptxgenjs")):
        print("skipped PowerPoint: run 'npm install --prefix _brand' first")
        return
    subprocess.run(["node", os.path.join(HERE, "flyers-pptx.js"), json_path, OUT], check=True)


if __name__ == "__main__":
    args = sys.argv[1:]
    src = args[0] if args else sorted(glob.glob(os.path.join(HERE, "flyers", "cheops*.yml")))[-1]
    data = load(src)
    os.makedirs(OUT, exist_ok=True)
    name = f"cheops{data['yy']}-cfp"
    render(a4(data), f"{name}-a4", 794, 1123)
    render(social(data), f"{name}-social", 1080, 1350)
    export_json(data, os.path.join(OUT, f"{name}.json"))
    pptx(os.path.join(OUT, f"{name}.json"))
    print(f"wrote {name}-* to {os.path.relpath(OUT, ROOT)}/")
