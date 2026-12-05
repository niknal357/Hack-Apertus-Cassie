#!/usr/bin/env bash
# Builds the pitch deck PDF (and a contact-sheet PNG) from deck.html with headless Chrome.
set -euo pipefail
cd "$(dirname "$0")"
CHROME="${CHROME:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"
"$CHROME" --headless=new --disable-gpu --no-pdf-header-footer --print-to-pdf=Cassie_PitchDeck.pdf "file://$PWD/deck.html" 2>/dev/null
"$CHROME" --headless=new --disable-gpu --hide-scrollbars --window-size=1280,4320 --screenshot=contact-sheet.png "file://$PWD/deck.html" 2>/dev/null
echo "pitch/Cassie_PitchDeck.pdf"
