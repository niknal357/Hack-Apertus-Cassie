#!/usr/bin/env bash
# Builds the pitch deck PDF (and a contact-sheet PNG) from deck.html with headless Chrome.
set -euo pipefail
cd "$(dirname "$0")"
CHROME="${CHROME:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"
# 1. A sharp picture of the 3D phone for the PDF (Chrome would print the turned phone blurred).
"$CHROME" --headless=new --disable-gpu --hide-scrollbars --window-size=1280,720 --force-device-scale-factor=3 \
  --default-background-color=00000000 --virtual-time-budget=3000 --screenshot=assets/.phone-full.png "file://$PWD/deck.html#phone-still" 2>/dev/null
python3 -c "from PIL import Image; Image.open('assets/.phone-full.png').crop((120, 0, 1560, 2160)).save('assets/phone-still.png', optimize=True)"
rm -f assets/.phone-full.png
# 2. The deck.
"$CHROME" --headless=new --disable-gpu --no-pdf-header-footer --print-to-pdf=Cassie_PitchDeck.pdf "file://$PWD/deck.html" 2>/dev/null
SLIDES=$(grep -c '<section class="slide' deck.html)
"$CHROME" --headless=new --disable-gpu --hide-scrollbars --window-size=1280,$((SLIDES * 720)) --screenshot=contact-sheet.png "file://$PWD/deck.html" 2>/dev/null
echo "docs/pitch/Cassie_PitchDeck.pdf ($SLIDES slides)"
