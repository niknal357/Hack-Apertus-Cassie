# myCSS voice assistant: integration mockups

A static prototype that shows **where** a voice-first AI assistant would live in myCSS and **what** it looks like: a third entry in the existing help panel, next to the Customer Service Centre and the 24/7 medical advice line. Choosing it opens `<css-voicebot>`, an orb with the greeting "Hey, I'm the CSS AI assistant. How can I help you?". The assistant does not listen or answer yet.

It uses only the CSS frontend stack from the challenge cheat sheet: **Angular** for the web portal and **Ionic with Angular** for the app, in TypeScript.

| Project | What it is | Stack |
|---|---|---|
| `projects/voicebot-element` | The assistant UI as one custom element, `<css-voicebot>`, compiled to a single file `css-voicebot.js`. | Angular 22 + `@angular/elements` |
| `projects/mycss-mobile` | Mockup of the myCSS app: loading screen, "Welcome back" screen, the "?" help sheet with the new third entry. | Ionic 9 + Angular 22 |
| `projects/mycss-web` | Mockup of the myCSS web login page with the "Do you need assistance?" panel and the new third entry. | Angular 22 |
| `projects/shared` | Design tokens, texts (de, fr, it, en) and the logo. | CSS, TypeScript |
| `site/` | Start page that links the three builds and shows the app in a phone frame. | HTML |

Both mockups load the **compiled** `css-voicebot.js` with a script tag and place `<css-voicebot locale="de">` in their own dialog. That is exactly what the real apps would do.

## Run it

Needs Node.js 22 or newer.

```bash
cd src/mycss-mock
npm ci
npm start          # builds everything, then serves http://127.0.0.1:4300/
```

| URL | Shows |
|---|---|
| `http://127.0.0.1:4300/` | Start page with links and a phone-frame preview |
| `http://127.0.0.1:4300/mobile/` | The app mockup (open on a phone, or use the browser's device mode) |
| `http://127.0.0.1:4300/web/` | The web login mockup |
| `http://127.0.0.1:4300/element/` | The element alone |

Add `?lang=de`, `fr`, `it` or `en` to choose the language. `npm run build` only builds (`dist/site`); `npm run serve` only serves.

## Use the element in another page

```html
<script type="module" src="css-voicebot.js"></script>
<css-voicebot locale="de" style="height: 600px"></css-voicebot>
```

| Attribute | Values | Default |
|---|---|---|
| `locale` | `de`, `fr`, `it`, `en` | `en` |

Theming is done with CSS custom properties on the element: `--css-voicebot-brand`, `--css-voicebot-brand-light`, `--css-voicebot-navy`, `--css-voicebot-background`, `--css-voicebot-font`, `--css-voicebot-orb-size`.

In an Angular or Ionic template, add `CUSTOM_ELEMENTS_SCHEMA` to the component and write `<css-voicebot [attr.locale]="locale()"></css-voicebot>`.

## What is real and what is not

- The layouts were rebuilt from the public myCSS login page (`id.css.ch`) and a screenshot of the app's start screen. Sizes and colours were measured there; see [`css-brand-style-guide.md`](../../hackathon/partners/css/css-brand-style-guide.md).
- The login fields are drawn, not real inputs. Nothing can be typed, stored or sent.
- The app's "Login" and "Register" buttons and its loading screen are our estimate: the real ones were not visible in our reference.
- The CSS logo and name are trademarks and the CSS font is commercial: see [`NOTICE.md`](NOTICE.md).

## Screenshots

Rendered from this code (font: Mulish, see the notice).

| App: start | App: help sheet | App: assistant |
|---|---|---|
| ![App start screen](docs/screenshots/mobile-start.png) | ![App help sheet with the third entry](docs/screenshots/mobile-help.png) | ![Assistant in the app](docs/screenshots/mobile-assistant.png) |

| Web: login | Web: help panel | Web: assistant |
|---|---|---|
| ![Web login mockup](docs/screenshots/web-desktop.png) | ![Web help panel with the third entry](docs/screenshots/web-desktop-help.png) | ![Assistant on the web](docs/screenshots/web-desktop-assistant.png) |

More: [loading screen](docs/screenshots/mobile-splash.png), [web help panel at phone width](docs/screenshots/web-phone-help.png).

## Build order

The two mockups copy `css-voicebot.js` from the element's build output. `npm run build` builds in the right order. If you run `ng build mycss-web` or `ng build mycss-mobile` on its own, build `voicebot-element` first and copy `dist/voicebot-element/browser/main.js` to `dist/voicebot-element/css-voicebot.js`, as `scripts/build-site.mjs` does.
