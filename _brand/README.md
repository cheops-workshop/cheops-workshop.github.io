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

## Rebuild

`build.py` writes every file in `assets/brand/` and
`_includes/cheops-mark.svg`. It reads the social card's dates from the
edition page's front matter. Run it after you change the mark, or for a new
edition:

    python3 -m venv /tmp/brand-venv
    /tmp/brand-venv/bin/pip install fonttools brotli uharfbuzz pyyaml
    /tmp/brand-venv/bin/python _brand/build.py

For a new edition, add the year page to the loop at the end of `build.py`.
