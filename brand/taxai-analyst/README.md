TaxAI Analyst — Brand Kit

Overview

This folder contains the core brand assets for TaxAI Analyst, optimised for social media and general branding needs.

Brand Essence

- Trustworthy analysis for taxes and finance, powered by practical AI.
- Visual tone: confident, modern, data‑driven.

Color Palette

- Primary Emerald: #10B981
- Primary Emerald Dark: #059669
- Navy (Background/Dark): #0B1224
- Neutral Light: #F8FAFC
- Accent Amber: #F59E0B
- Neutral Ink: #0F172A

Accessibility

- Aim for contrast ratio ≥ 4.5:1 on text over backgrounds.
- Prefer white/neutral text over emerald; prefer emerald/amber accents over navy backgrounds.

Typography

- Headings: Inter, UI Sans, Segoe UI, Roboto, Helvetica Neue, Arial, sans-serif
- Body: Inter, UI Sans, Segoe UI, Roboto, Helvetica Neue, Arial, sans-serif
- For exports to PNG, SVG includes system fallback fonts. If exact fidelity is required, convert text to outlines or install Inter before exporting.

Assets

- icon.svg — Primary monogram icon
- icon-mono.svg — Monochrome icon for single-color usage
- avatar.svg — Social avatar (square, safe-area margins)
- banner-1500x500.svg — Social header/banner
- export.sh — Script to export PNGs at common sizes

Usage Guidelines

- Clearspace: Keep at least 1× the icon’s inner circle radius as surrounding clearspace in avatars and compositions.
- Minimum size: Do not render the icon smaller than 24px in digital UI; use the monochrome variant for very small or constrained contexts.
- Backgrounds: Use the full-color icon on neutral or dark backgrounds. Use the monochrome (white or navy) icon on photographic or high‑noise backgrounds.
- Do not alter: colors, proportions, angles, or add effects like drop shadows or strokes.

Exporting PNGs

Run the export script from this directory. It will detect Inkscape, rsvg-convert, or ImageMagick automatically.

```
bash export.sh
```

Output will be written to ./exports with common sizes for avatars and icons, and a 1500×500 banner.

File Structure

- icon.svg
- icon-mono.svg
- avatar.svg
- banner-1500x500.svg
- export.sh

License

© TaxAI Analyst. Provided for internal brand and promotional use. Redistribution or modification outside of TaxAI Analyst projects requires permission.

