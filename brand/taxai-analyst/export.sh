#!/usr/bin/env bash
set -euo pipefail

# Export PNGs from SVG assets in this directory.
# Prefers Inkscape; falls back to rsvg-convert or ImageMagick if available.

DIR=$(cd "$(dirname "$0")" && pwd)
OUT="$DIR/exports"
mkdir -p "$OUT"

icon_svg="$DIR/icon.svg"
icon_mono_svg="$DIR/icon-mono.svg"
avatar_svg="$DIR/avatar.svg"
banner_svg="$DIR/banner-1500x500.svg"

command_exists() { command -v "$1" >/dev/null 2>&1; }

export_svg_png() {
  local input_svg="$1"; shift
  local output_png="$1"; shift
  local width="$1"; shift

  if command_exists inkscape; then
    inkscape --export-type=png --export-width="$width" --export-filename="$output_png" "$input_svg" >/dev/null 2>&1
    return 0
  elif command_exists rsvg-convert; then
    rsvg-convert -w "$width" -o "$output_png" "$input_svg"
    return 0
  elif command_exists convert; then
    convert -background none -density 384 "$input_svg" -resize "${width}x" "$output_png"
    return 0
  else
    echo "No exporter found (need inkscape or rsvg-convert or ImageMagick convert)." >&2
    return 1
  fi
}

echo "Exporting icons..."
for size in 64 128 256 512 1024; do
  export_svg_png "$icon_svg" "$OUT/icon-${size}.png" "$size"
  export_svg_png "$icon_mono_svg" "$OUT/icon-mono-${size}.png" "$size"
done

echo "Exporting avatar..."
for size in 256 512 1024; do
  export_svg_png "$avatar_svg" "$OUT/avatar-${size}.png" "$size"
done

echo "Exporting banner..."
export_svg_png "$banner_svg" "$OUT/banner-1500x500.png" 1500

echo "Done. Outputs in $OUT"

