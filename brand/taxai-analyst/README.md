# TaxAI Analyst — Logos and Social Exports

This folder contains scalable SVG assets for social profiles, headers, and embeds.

## Files
- `svg/taxai_logomark_square_dark.svg` — square avatar with dark background
- `svg/taxai_logomark_square_light.svg` — square avatar with light background
- `svg/taxai_logo_horizontal_on_dark.svg` — horizontal logo for dark backgrounds
- `svg/taxai_logo_horizontal_on_light.svg` — horizontal logo for light backgrounds
- See `BRAND.md` for palette, typography, and guidance

## Which file should I use?
- Profile avatars (Twitter/X, LinkedIn, GitHub): use a square logomark
  - Prefer `taxai_logomark_square_dark.svg` in most apps supporting dark mode
  - Use `taxai_logomark_square_light.svg` if the profile area is light-only
- Banners/Headers: use a horizontal logo matching your background (on-light/on-dark)

## Quick PNG exports
You can export any SVG to PNG using Inkscape or librsvg.

Using Inkscape (recommended):
```bash
# 1024px avatar export
inkscape svg/taxai_logomark_square_dark.svg \
  --export-type=png --export-filename=exports/taxai_logomark_square_dark_1024.png \
  --export-width=1024 --export-height=1024

# Horizontal 2000px wide
inkscape svg/taxai_logo_horizontal_on_light.svg \
  --export-type=png --export-filename=exports/taxai_logo_horizontal_on_light_2000.png \
  --export-width=2000
```

Using librsvg (fast, headless):
```bash
mkdir -p exports
rsvg-convert -w 1024 -h 1024 svg/taxai_logomark_square_dark.svg > exports/taxai_logomark_square_dark_1024.png
```

## Social sizing quick tips
- Twitter/X avatar: 400×400 PNG (use 1024 for crispness)
- LinkedIn avatar: 400×400 PNG (center important content)
- GitHub org avatar: 400×400 PNG (keep safe margins)
- LinkedIn cover: 1584×396; export horizontal logo onto your artwork

## Editing
- Open SVGs in Figma/Illustrator/Inkscape; adjust colors from `BRAND.md`
- Keep gradient definition consistent (`#2563EB` → `#10B981` at 45°)
