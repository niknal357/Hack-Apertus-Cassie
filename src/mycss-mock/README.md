# myCSS voice assistant: integration mockups

A static prototype that shows **where** a voice-first AI assistant would live in myCSS and **what** it looks like: a third entry in the existing help panel, next to the Customer Service Centre and the 24/7 medical advice line. Choosing it opens the voice agent full screen: the CSS logo top left, the four languages (web only) and a close button top right, an orb made of flowing dots in the middle, and small legal and cookie links bottom left. The assistant does not listen or answer yet.

On the web the voice agent is **a page of its own** at `voice-agent/`, below the login page, so it can be added to the site separately. In the app it opens as a full-screen modal. Both show the same `<css-voicebot>` element.

It uses only the CSS frontend stack from the challenge cheat sheet: **Angular** for the web portal and **Ionic with Angular** for the app, in TypeScript.

| Project                     | What it is                                                                                                                                                   | Stack                            |
| --------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------- |
| `projects/voicebot-element` | The whole voice agent screen as one custom element, `<css-voicebot>`, compiled to a single file `css-voicebot.js`, plus the standalone page that shows it.   | Angular 22 + `@angular/elements` |
| `projects/mycss-mobile`     | Mockup of the myCSS app: loading screen, "Welcome back" screen, the "?" help sheet with the new third entry, which opens the element in a full-screen modal. | Ionic 9 + Angular 22             |
| `projects/mycss-web`        | Mockup of the myCSS web login page with the "Do you need assistance?" panel and the new third entry, a link to the voice agent page.                         | Angular 22                       |
| `projects/shared`           | Design tokens, texts (de, fr, it, en), the logo, the loading screen and the opening transition.                                                              | CSS, TypeScript                  |
| `site/`                     | Start page that links the three builds and shows the app in a phone frame.                                                                                   | HTML                             |

The app loads the **compiled** `css-voicebot.js` with a script tag and places `<css-voicebot locale="de">`, which is exactly what the real app would do. The voice agent page is the element's own build: the same code under its build name, `main.js`.

## Run it

Needs Node.js 22 or newer.

```bash
cd src/mycss-mock
npm ci
npm start          # builds everything, then serves http://127.0.0.1:4300/
```

| URL                                      | Shows                                                                                       |
| ---------------------------------------- | ------------------------------------------------------------------------------------------- |
| `http://127.0.0.1:4300/`                 | Start page with links and a phone-frame preview                                             |
| `http://127.0.0.1:4300/mobile/`          | The app mockup (open on a phone, or use the browser's device mode)                          |
| `http://127.0.0.1:4300/web/`             | The web login mockup                                                                        |
| `http://127.0.0.1:4300/web/voice-agent/` | The voice agent page, reached from the login page's help panel                              |
| `http://127.0.0.1:4300/element/`         | The same voice agent page outside the web mockup (its close button leads to the start page) |

Add `?lang=de`, `fr`, `it` or `en` to choose the language. `npm run build` only builds (`dist/site`); `npm run serve` only serves.

## Use the element in another page

```html
<script type="module" src="css-voicebot.js"></script>
<css-voicebot locale="de" style="height: 100dvh"></css-voicebot>
```

| Attribute         | Values                                                                                                   | Default |
| ----------------- | -------------------------------------------------------------------------------------------------------- | ------- |
| `locale`          | `de`, `fr`, `it`, `en`                                                                                   | `en`    |
| `language-switch` | `on`, `off`: `off` hides the language buttons, for hosts that set the language themselves (the app does) | `on`    |

| Event             | When                                                                                                                               | `detail`          |
| ----------------- | ---------------------------------------------------------------------------------------------------------------------------------- | ----------------- |
| `voicebot-close`  | The close button was pressed. The host decides what closing means: the page goes back to the login page, the app closes its modal. | none              |
| `voicebot-locale` | A language was picked in the element.                                                                                              | the new locale    |
| `voicebot-mute`   | The mute button was pressed.                                                                                                       | `true` when muted |

When the element appears it plays a short intro: the logo is drawn as if by a pen, the orb builds up from single dots, and the controls fade in. Both hosts lead into it with a white wave that spreads from the exact point that was pressed until it covers the screen (`projects/shared/bubble.ts`). Where and when the white reaches an edge of the screen, that edge starts to glow in the logo blue: a thin, soft light that hugs the frame and then fades. Visitors who ask for reduced motion get none of this.

The round button in the bottom right corner mutes the microphone. In this prototype it only changes its own look, because no microphone is used. Legal and cookie links are not repeated here: they are on the page that leads to the assistant.

Theming is done with CSS custom properties on the element: `--css-voicebot-brand` (logo, orb), `--css-voicebot-navy`, `--css-voicebot-background`, `--css-voicebot-font`, `--css-voicebot-orb-size`.

In an Angular or Ionic template, add `CUSTOM_ELEMENTS_SCHEMA` to the component and write `<css-voicebot [attr.locale]="locale()" (voicebot-close)="close()"></css-voicebot>`.

## What is real and what is not

- The layouts were rebuilt from the public myCSS login page (`id.css.ch`) and a screenshot of the app's start screen. Sizes and colours were measured there; see [`css-brand-style-guide.md`](../../hackathon/partners/css/css-brand-style-guide.md).
- The login fields are drawn, not real inputs. Nothing can be typed, stored or sent.
- The app's "Login" and "Register" buttons and its loading screen are our estimate: the real ones were not visible in our reference.
- The CSS logo and name are trademarks and the CSS font is commercial: see [`NOTICE.md`](NOTICE.md).

## Screenshots

Rendered from this code (font: Mulish, see the notice).

| App: start                                             | App: help sheet                                                          | App: assistant                                                 |
| ------------------------------------------------------ | ------------------------------------------------------------------------ | -------------------------------------------------------------- |
| ![App start screen](docs/screenshots/mobile-start.png) | ![App help sheet with the third entry](docs/screenshots/mobile-help.png) | ![Assistant in the app](docs/screenshots/mobile-assistant.png) |

| Web: login                                            | Web: help panel                                                               | Web: voice agent page                                                      |
| ----------------------------------------------------- | ----------------------------------------------------------------------------- | -------------------------------------------------------------------------- |
| ![Web login mockup](docs/screenshots/web-desktop.png) | ![Web help panel with the third entry](docs/screenshots/web-desktop-help.png) | ![Voice agent page on the web](docs/screenshots/web-desktop-assistant.png) |

More: [loading screen](docs/screenshots/mobile-splash.png), [web help panel at phone width](docs/screenshots/web-phone-help.png), [the orb over time](docs/screenshots/orb-contact-sheet.png): idle, building up from single dots, and speaking.

## Build order

The app copies `css-voicebot.js` from the element's build output, and the voice agent page under `web/voice-agent/` is the element's own build. `npm run build` builds in the right order and puts the page in place. If you run `ng build mycss-mobile` on its own, build `voicebot-element` first and copy `dist/voicebot-element/browser/main.js` to `dist/voicebot-element/css-voicebot.js`, as `scripts/build-site.mjs` does. `ng serve mycss-web` serves the login page without the voice agent page.
