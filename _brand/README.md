# CHEOPS brand

Use these rules for the website, the call-for-papers flyers, slides and
social posts. Jekyll does not publish this folder.

## Logo

The mark is a pyramid of storage blocks, drawn as a storage hierarchy: four
tiers, from a small, fast tier at the top to a large, cold tier at the base.
The tone gets darker toward the base. Each block is 48 × 24 units, with a
5-unit gap between blocks and rows. The icon uses the top three tiers.

The wordmark is Space Grotesk SemiBold (600), letter spacing +0.02 em. Its
cap height spans the lower three tiers of the mark.

| File                           | Use                                 |
|--------------------------------|-------------------------------------|
| `cheops-logo.svg`              | Series logo on white or light grey  |
| `cheops-logo-white.svg`        | Series logo on CHEOPS blue or navy  |
| `cheops27-logo[-white].svg`    | Logo for one edition, with the year |
| `cheops-logo-full[-white].svg` | Logo with the full workshop name    |
| `cheops-mark[-white].svg`      | Pyramid only, where space is small  |
| `cheops-icon.svg`, PNG icons   | Favicon, app icon, avatar           |
| `cheops27-social.png`          | Link preview, 1200 × 630            |

All files are in `assets/brand/`. The wordmark is converted to outlines, so
the files need no installed fonts.

- Keep clear space of one block height around the logo.
- Use the `-white` files on CHEOPS blue or navy, and the other files on
  white or light grey.
- Do not recolour, stretch, rotate or rearrange the blocks.

## Colour

| Name  | Hex       | Use                                     |
|-------|-----------|-----------------------------------------|
| Navy  | `#0b2545` | Wordmark, base tier, dark backgrounds   |
| Blue  | `#0a5fa6` | Main colour: hero, flyer, links         |
| Mid   | `#4a8fcf` | Second tier                             |
| Sky   | `#a7cbee` | Top tier, year on blue                  |
| Ink   | `#15263a` | Body text                               |
| Paper | `#f5f8fa` | Page background                         |

## Type

| Font           | Use                                         |
|----------------|---------------------------------------------|
| Space Grotesk  | Logo, titles, headings, large dates         |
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

`flyers.py` builds the call-for-papers flyers into `_brand/flyers/out/`,
which git ignores:

- an A4 flyer for print and a 4:5 flyer for social media;
- each as a vector PDF, a PNG and, if `npm install --prefix _brand` was
  run, an editable PowerPoint file.

The text comes from `_brand/flyers/cheopsYY.yml`. The dates come from the
edition page that the file names. The script uses the newest file unless
you pass one.

    /tmp/brand-venv/bin/python _brand/flyers.py [_brand/flyers/cheopsYY.yml]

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
