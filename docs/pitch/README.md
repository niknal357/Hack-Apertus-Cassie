# Pitch deck

`Cassie_PitchDeck.pdf` is the pitch deck for the submission ZIP (max. 10 slides; this one has 9). Edit `deck.html`, then run `./build.sh` (headless Chrome) to rebuild the PDF and `contact-sheet.png`.

`Cassie_PitchDeck.pptx` is the same deck for presenting in PowerPoint or Keynote: each slide is a picture of the HTML slide, and on the solution slide the phone is a video that starts by itself when the slide opens and stops on its last frame. The underline under "does" draws itself in both, and the orb on the opening and end slides keeps moving (a seamless loop in the PPTX). `--demo path/to/demovid.mp4 --out ~/Desktop/Cassie_PitchDeck.pptx` puts the demo film (not in the repo) full-size, with sound, on the empty slide. Rebuild it after `./build.sh` with `uvx --with playwright --with python-pptx --with pillow python make_pptx.py` (needs Google Chrome and ffmpeg).

- Colours and type follow the CSS style guide (navy `#00327D`, logo cyan `#00A4E0`, Mulish as the free Museo Sans substitute, OFL). Hack Apertus red `#E30613` marks Apertus only.
- `assets/orb-live.js` moves the real orb on the opening and end slides for as long as the slide is open: `orb-live.ts` runs the voicebot's own `OrbField` on a canvas. Rebuild it with `npx esbuild@0.24.0 orb-live.ts --bundle --format=iife --minify --outfile=assets/orb-live.js`. The PDF shows `assets/orb.svg`, the same orb standing still.
- `assets/orb.svg` is Cassie's real orb, drawn by the voicebot's own `OrbField`: `npx esbuild render-orb.ts --bundle --platform=node --format=esm --outfile=/tmp/r.mjs && node /tmp/r.mjs 12 0 assets/orb.svg`.
- `assets/cassie.svg` is the Cassie wordmark from the demo video (`demo-video/src/cassie.js`); the end slide sets it beside the CSS wordmark as the video's lock-up does.
- `assets/lia.svg` is the person figure from the orb's own figure library: the same command with `12 0 assets/lia.svg '{"kind":"icon","name":"person"}'` (then cropped to the figure).
- The architecture slide follows [ARCHITECTURE.md](../ARCHITECTURE.md).
- The solution slide shows Cassie opening in a phone: `assets/cassie-open.mp4` is a silent cut of the demo video's recording of the real app (`demo-video/captures/app-open`): half a second of the login page, the tap on the question mark, Cassie opening, "Grüezi, ich bin Cassie," and an ease-out to a stop. It plays in `deck.html` in a browser when the slide comes into view; the PDF shows its last frame (`assets/cassie-open-end.jpg`), and the PPTX plays it.
