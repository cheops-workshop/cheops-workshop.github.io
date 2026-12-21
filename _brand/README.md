# CHEOPS brand

Use these rules for the website, the call-for-papers flyers, slides and
social posts. Jekyll does not publish this folder.

## Logo

The mark is the Great Pyramid of Cheops, cut into four courses. The courses
are a storage hierarchy: a small, fast tier at the top, shown as a gold
capstone, and a large, cold tier at the base. The blues get darker toward
the base. The pyramid is seen from the front left: the west face is lit,
the east face is in shadow, 22 % darker, and the base runs back to both
corners in a shallow V. It is 200 × 121 units; `build.py` sets the corners
and where each course starts and ends. The icon is drawn on a 32-pixel grid with
flat courses, a little steeper than the mark, so that all four courses stay
sharp at 16 px in a browser tab.

The wordmark is Montserrat SemiBold (600), with normal letter spacing. Its
cap height is 78 % of the pyramid height. The year is gold. Logos are
exempt from WCAG contrast rules, so the bright gold is used for the year
on white too.

| File                           | Use                                 |
|--------------------------------|-------------------------------------|
| `cheops-logo.svg`              | Series logo on white or light grey  |
| `cheops-logo-white.svg`        | Series logo on navy or dark photos  |
| `cheops27-logo[-white].svg`    | Logo for one edition, with the year |
| `cheops-logo-full[-white].svg` | Logo with the full workshop name    |
| `cheops-mark[-white].svg`      | Pyramid only, where space is small  |
| `cheops-icon.svg`, PNG icons   | Favicon, app icon, avatar           |
| `cheops27-social.png`          | Link preview, 1200 × 630            |

All files are in `assets/brand/`. The wordmark is converted to outlines, so
the files need no installed fonts.

- Keep clear space of one course height around the logo.
- Use the `-white` files on navy or dark backgrounds, and the other files
  on white or light grey.
- Do not recolour, stretch, rotate or reorder the courses. The gold
  capstone is always at the top.

## Colour

| Name      | Hex       | Use                                         |
|-----------|-----------|---------------------------------------------|
| Navy      | `#1b2a4a` | Wordmark, text, buttons, base course        |
| Mid blue  | `#3c6dad` | Third course                                |
| Deep blue | `#24375f` | Lower end of navy gradients                 |
| Steel     | `#7295c2` | Second course                               |
| Gold      | `#e0ad37` | Capstone, year; labels and button on navy   |
| Gold text | `#8a5d12` | Year, labels and key dates on light grounds |
| Link      | `#2c4677` | Links and bullets                           |
| Paper     | `#f5f7fb` | Page and flyer background                   |

The site hero, the flyers' title areas and the link preview are navy;
the site header, footer and the rest of each page are light. On navy, use the `-white`
files: the blues there run from pale to mid blue (`#dbe5f5`, `#9db8e2`,
`#5b82c2`), so the base stays visible. Use gold sparingly: the capstone, the year,
small labels and the one main button or key date. Gold text
on paper passes WCAG AA; the lighter `#e0ad37` does not, so use it only
for the logo, for shapes and on navy.

## Type

| Font           | Use                                         |
|----------------|---------------------------------------------|
| Montserrat     | Logo, titles, headings, large dates         |
| Inter          | Body text, lists, tables                    |
| JetBrains Mono | Small upper-case labels with wide spacing   |

The website serves all three from `assets/fonts/`. For flyers and slides,
install them from Google Fonts.

## Setup

You need Python 3.11 or later and Chromium or Chrome on `PATH`. For the
PowerPoint flyers you also need Node.js.

    python3 -m venv /tmp/brand-venv
    /tmp/brand-venv/bin/pip install -r _brand/requirements.txt
    npm install --prefix _brand

## Logo, icons and social card

`build.py` writes every file in `assets/brand/` and
`_includes/cheops-mark.svg`. It builds the logo with the year and the
social card for the newest edition page that uses `layout: cheops`, and
reads the social card's dates from that page's front matter. Pass a year
to build an older edition.

    /tmp/brand-venv/bin/python _brand/build.py [YEAR]

## Flyers

`flyers.py` builds the call-for-papers material into `_brand/flyers/out/`,
which git ignores:

- an A4 flyer for print and a 4:5 flyer for social media, in two styles:
  navy, and horizon (`-horizon` files), where the navy ends at the
  pyramid's base and the dates and topics sit on paper;
- a 16:9 slide (`-slide` files), to show at the end of a talk or between
  sessions;
- each of these as a vector PDF, a PNG and, if
  `npm install --prefix _brand` was run, an editable PowerPoint file;
- the call for papers as plain text (`cheopsYY-cfp.txt`), wrapped at 72
  columns, for mailing lists. It adds the program committee from the
  edition page.
- an image of the website on a laptop and a phone (`cheopsYY-site`, PDF
  and PNG), to post when the site goes live. It shows the live site, or
  the page given with `--site`, for example a local `jekyll serve`.
- the logos for slides and documents (`logos/`): every logo as SVG and
  as a transparent PNG 480 px high. Plain files are for light
  backgrounds, `-white` files for dark ones.

Every title is the edition logo itself, so the flyers always match it.

The text comes from `_brand/flyers/cheopsYY.yml`. The dates come from the
edition page that the file names. The script uses the newest file unless
you pass one.

    /tmp/brand-venv/bin/python _brand/flyers.py [_brand/flyers/cheopsYY.yml] [--site URL]

The PowerPoint files show as designed only where the three brand fonts are
installed.

## New edition

1. Copy the last edition page, for example `2027.md` to `2028.md`. Update
   its front matter: `year`, `edition`, `conference`, `conference_url`,
   `location`, `workshop_date`, `status`, `submission_url`, `deadlines`,
   and `image: /assets/brand/cheops28-social.png`.
2. Point `index.md` at the new page: `ln -sf 2028.md index.md`.
3. Run `build.py`. It writes `cheops28-logo*.svg` and
   `cheops28-social.png`.
4. Copy `_brand/flyers/cheops27.yml` to `cheops28.yml`. Update `page`,
   the topics, the chairs and `social_footer`, then run `flyers.py`.
5. Check the site with `bundle exec jekyll serve` or `jekyll serve`, then
   commit the new page and the files in `assets/brand/`.
