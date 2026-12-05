# Look and motion

The screen follows the team's CSS brand guide ([`hackathon/partners/css/css-brand-style-guide.md`](../../../docs/hackathon/partners/css/css-brand-style-guide.md)) and the myCSS mockups in [`src/mycss-mock`](../../mycss-mock): white screen, cyan wordmark, navy type in a light and a medium weight, quiet controls.

## Screen

One continuous screen. The orb sits in the middle. When a picture is shown it fills the stage and the orb travels into the top bar on the right, left of the engine label. Two caption lines at the bottom show what is being said, with the current word highlighted. After the start, the AI notice is read out in the middle of the screen and then stays docked at the bottom edge.

## Tokens

All colours, radii, shadows and motion values are custom properties in `frontend/src/styles.scss`. Components use the tokens and contain no colour values of their own.

## Font

Mulish (SIL Open Font License, bundled with `@fontsource-variable/mulish`) stands in for the commercial Museo Sans, which is not included.

## Orb

One sphere in the brand's blues, with its own tone for each state:

| State | Look |
| --- | --- |
| Waiting | Logo cyan over navy |
| Listening | Light cyan with a glow that follows the microphone level |
| Thinking | Periwinkle with a circling highlight |
| Speaking | Deep blue with rings |
| Muted or disconnected | Grey |

Tones and movement blend into each other; nothing jumps.

## Motion

- Things that travel (the orb into the top bar, the AI notice to the bottom edge) take about a second and start and stop gently (`--css-ease-in-out`).
- Things that appear arrive fast and settle slowly (`--css-ease-out`).
- In the intro the question "Wie kann ich Ihnen helfen?" appears when the voice says it. The timing comes from the length of the intro audio (`introAudioMs` in the voice service). The top bar arrives only after the start screen has faded.
- Pictures wait until the orb has left the middle (about 0.8 s after they arrive from the server), then appear one after the other. Chart lines draw themselves, bars and meters fill. Old pictures take about 0.3 s to fade out.
- Lines under the orb cross-fade. Elements that leave use Angular's `animate.leave`, so the start screen stays in the page for about 0.45 s after the tap while it fades.
- With "reduce motion" set on the device everything simply appears.

## Pictures

Each card type has its own component in `frontend/src/app/components/cards/`. `stage-card-host` picks the component by the card's `type`. The formats are in [protocol.md](protocol.md#pictures-cards). The line chart is inline SVG, drawn without a chart library.

## Logo

`frontend/public/brand/css-logo.svg` is the CSS wordmark from the public website. "CSS" and the logo are trademarks of CSS Versicherung, shown only to illustrate the idea; the start screen says "Hackathon-Prototyp · kein CSS-Service". They are not covered by this repository's licence.
