# demo-one frontend

Ionic Angular app (Angular 22, standalone components) for the voice demo. What it does and how to run the whole demo is in [`../README.md`](../README.md).

## Commands

```bash
npm install
npm run build                  # output in dist/frontend/browser, served by the backend on port 8787
npx ng serve --port 4310       # live reload; /ws and /api are passed on to the backend on 8787 (proxy.conf.json)
```

The backend serves the built files, so after a change here run `npm run build` and reload the page. `index.html` is sent with `no-store`, one reload is enough.

There are no unit tests. How the app was checked is described in [`../README.md`](../README.md#check-that-it-works).

## Where things are

| Path | Content |
| --- | --- |
| `src/app/services/voice-session.service.ts` | WebSocket, microphone, speech detection, turns, captions, talk-over; holds the state the screen shows (signals) |
| `src/app/services/audio-playback.service.ts` | Plays the answer sentence by sentence; pause, resume, how much was played |
| `src/app/services/echo-detector.ts` | Tells the customer's voice from the assistant's own voice in the microphone |
| `src/app/app.ts`, `app.html`, `app.scss` | Screen layout, start screen, intro sequence |
| `src/app/components/` | Orb, caption strip, picture cards, DEV sheet |
| `src/app/models/protocol.ts` | Message and card types |
| `src/styles.scss` | Design tokens (colours, radii, shadows, motion) |
| `public/brand/` | CSS wordmark (trademark, see the main README) |
| `angular.json` (assets) | Copies the speech detection model and its runtime from `node_modules` into `assets/vad` and `assets/onnx` at build time |

Details: [audio](../docs/audio.md), [messages and cards](../docs/protocol.md), [look and motion](../docs/look-and-motion.md).
