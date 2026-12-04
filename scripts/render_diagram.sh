#!/usr/bin/env bash
# Regenerate site/assets/architecture.svg from architecture.mmd. Run this only
# when the diagram changes; the SVG is committed so deployment needs no build.
#
# Usage: bash scripts/render_diagram.sh
# Set CHROME_PATH if Chrome is not in the default macOS location.
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
chrome="${CHROME_PATH:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"
[ -x "$chrome" ] || { echo "Chrome not found; set CHROME_PATH" >&2; exit 1; }

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

printf '{"executablePath": "%s"}\n' "$chrome" > "$work/puppeteer.json"
cat > "$work/mermaid.json" <<'JSON'
{
  "theme": "base",
  "htmlLabels": false,
  "flowchart": { "htmlLabels": false },
  "themeVariables": {
    "fontFamily": "Verdana, DejaVu Sans, sans-serif",
    "fontSize": "15px",
    "primaryColor": "#ffffff",
    "primaryBorderColor": "#10263b",
    "primaryTextColor": "#10263b",
    "lineColor": "#465c6f",
    "edgeLabelBackground": "#f5f8fa"
  }
}
JSON

PUPPETEER_SKIP_DOWNLOAD=1 npx --yes @mermaid-js/mermaid-cli@12.2.0 \
  --puppeteerConfigFile "$work/puppeteer.json" \
  --configFile "$work/mermaid.json" \
  --backgroundColor white \
  --input "$root/site/assets/architecture.mmd" \
  --output "$root/site/assets/architecture.svg"
