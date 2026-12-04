# myCSS voice assistant: integration mockups

A static prototype that shows **where** a voice-first AI assistant would live in myCSS and **what** it looks like: a third entry in the existing help panel, next to the Customer Service Centre and the 24/7 medical advice line. Choosing it opens the voice agent full screen: the CSS logo top left, the four languages (web only) and a close button top right, an orb made of flowing dots, captions below it while it speaks, and the microphone's mute button bottom right. The orb can turn into a simple figure that shows what is being said: a pictogram, an amount such as CHF 300, a few bars, a line or a ring (see [Figures](#figures-what-the-orb-can-turn-into)). The assistant is called **Cassie**. When it opens it says a recorded welcome of about 35 seconds: a greeting, then one worked example during which the orb turns into figures. It does not listen or answer yet.

On the web the voice agent is **a page of its own** at `voice-agent/`, below the login page, so it can be added to the site separately. The help panel links to that page, and a plain click on the link opens the same element right on the login page instead, full screen: the assistant greets aloud, and Safari and Firefox only let a page make sound if the visitor pressed something on that very page. In the app it opens as a full-screen modal. All of them show the same `<css-voicebot>` element.

It uses only the CSS frontend stack from the challenge cheat sheet: **Angular** for the web portal and **Ionic with Angular** for the app, in TypeScript.

| Project                     | What it is                                                                                                                                                   | Stack                            |
| --------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------- |
| `projects/voicebot-element` | The whole voice agent screen as one custom element, `<css-voicebot>`, compiled to a single file `css-voicebot.js`, plus the standalone page that shows it.   | Angular 22 + `@angular/elements` |
| `projects/mycss-mobile`     | Mockup of the myCSS app: loading screen, "Welcome back" screen, the "?" help sheet with the new third entry, which opens the element in a full-screen modal. | Ionic 9 + Angular 22             |
| `projects/mycss-web`        | Mockup of the myCSS web login page with the "Do you need assistance?" panel and the new third entry, a link to the voice agent page.                         | Angular 22                       |
| `projects/shared`           | Design tokens, texts (de, fr, it, en), the logo, the loading screen and the opening transition.                                                              | CSS, TypeScript                  |
| `site/`                     | Start page that links the three builds and shows the app in a phone frame.                                                                                   | HTML                             |

The app and the web login page load the **compiled** `css-voicebot.js` with a script tag and place `<css-voicebot locale="de">`, which is exactly what the real app and site would do. The voice agent page is the element's own build: the same code under its build name, `main.js`.

## Run it

Needs Node.js 22 or newer.

```bash
cd src/mycss-mock
npm ci
npm start          # builds everything, then serves http://127.0.0.1:4300/
```

| URL                                      | Shows                                                                                          |
| ---------------------------------------- | ---------------------------------------------------------------------------------------------- |
| `http://127.0.0.1:4300/`                 | Start page with links and a phone-frame preview                                                |
| `http://127.0.0.1:4300/mobile/`          | The app mockup (open on a phone, or use the browser's device mode)                             |
| `http://127.0.0.1:4300/web/`             | The web login mockup                                                                           |
| `http://127.0.0.1:4300/web/voice-agent/` | The voice agent page on its own (the help panel links to it and opens the same thing in place) |
| `http://127.0.0.1:4300/element/`         | The same voice agent page outside the web mockup (its close button leads to the start page)    |
| `http://127.0.0.1:4300/figures/`         | Gallery of everything the orb can turn into, with the cue for each figure                      |

Add `?lang=de`, `fr`, `it` or `en` to choose the language. `npm run build` only builds (`dist/site`); `npm run serve` only serves; `npm test` runs the tests of the orb's figure library and of the welcome.

## Use the element in another page

```html
<script type="module" src="css-voicebot.js"></script>
<css-voicebot locale="de" style="height: 100dvh"></css-voicebot>
```

| Attribute         | Values                                                                                                   | Default |
| ----------------- | -------------------------------------------------------------------------------------------------------- | ------- |
| `locale`          | `de`, `fr`, `it`, `en`                                                                                   | `en`    |
| `language-switch` | `on`, `off`: `off` hides the language buttons, for hosts that set the language themselves (the app does) | `on`    |
| `figure`          | A figure cue as JSON text (as a property: an object, or `null` for the orb). See below.                  | none    |
| `demo`            | Name of a built-in example story, played in a loop. For demonstrations only.                             | none    |
| `welcome`         | `on`, `off`: `off` keeps Cassie from saying its welcome when the element appears                         | `on`    |

| Event             | When                                                                                                                               | `detail`          |
| ----------------- | ---------------------------------------------------------------------------------------------------------------------------------- | ----------------- |
| `voicebot-close`  | The close button was pressed. The host decides what closing means: the page goes back to the login page, the app closes its modal. | none              |
| `voicebot-locale` | A language was picked in the element.                                                                                              | the new locale    |
| `voicebot-mute`   | The mute button was pressed.                                                                                                       | `true` when muted |

When the element appears it plays a short intro: the logo is drawn as if by a pen, the orb builds up from single dots, the controls fade in, and the assistant greets. Both hosts lead into it with a white wave that spreads from the exact point that was pressed until it covers the screen (`projects/shared/bubble.ts`). Where and when the white reaches an edge of the screen, that edge starts to glow in the logo blue: a thin, soft light that hugs the frame and then fades. Visitors who ask for reduced motion get none of this motion: for them the orb is a still picture that changes its place without travelling, and the welcome, its captions and its figures come without animation.

### Cassie's welcome: voice, captions and figures

Once the orb has formed, Cassie says its welcome in Swiss German, every time it is opened. First the greeting: _«Grüezi, ich bin Cassie, Ihri KI-Assistäntin vo de CSS.»_ (Hello, I am Cassie, your AI assistant from CSS.) Then it shows how it explains things, with test question 2 of the challenge as the example: a deductible of CHF 300 and a doctor's bill of CHF 1'000. While it speaks, the orb turns into what is being said:

| Cassie says (in Zurich German)                                                | The orb becomes                                           |
| ----------------------------------------------------------------------------- | --------------------------------------------------------- |
| "Let's assume your deductible is three hundred francs"                        | a heart and the written amount CHF 300                    |
| "and you receive a doctor's bill of a thousand francs."                       | a bill and CHF 1'000                                      |
| "First you pay the deductible, so three hundred francs."                      | the bill as one bar in three parts, the first pointed out |
| "Of the rest you pay ten per cent co-payment. That is seventy francs."        | the same bar, the narrow second part pointed out          |
| "The remaining six hundred and thirty francs are paid by CSS."                | the same bar, the third part pointed out                  |
| "So you pay three hundred and seventy francs yourself."                       | two bars: you CHF 370, CSS CHF 630                        |
| "The co-payment of adults is limited to at most seven hundred francs a year." | a ring: CHF 70 of 700                                     |
| "How can I help you?"                                                         | the orb again                                             |

![The welcome on the web, frame by frame](docs/screenshots/welcome-web.png)

The same in the app: [frames](docs/screenshots/welcome-app.png).

Then the orb returns to the middle of the screen. The welcome is there to show how the orb moves to a real voice, how the captions read and what the figures can do. It is **not** the final voice or wording, and it is the same recording in every language setting; only the few words on the figures follow the language of the screen. The attribute `welcome="off"` keeps the element silent.

- **Orb.** It follows the loudness of the sound as it plays, measured about 60 times a second: it throws its dots out on loud syllables and settles in the pauses.
- **Captions.** Below the orb, in the CSS type, only the two or three words being said right now are shown, never a whole sentence. Screen readers get the whole line once instead.
- **Layout.** While the assistant only listens the orb is all there is, and rests in the exact middle of the screen, in the app and on the web. Just before it answers, the orb moves a third of the way down the screen and the captions appear below it. It flows there like a drop of something thick, in a good half second: its leading end sets off first, the rest is drawn out long and thin behind it, and it gathers itself round again as its trailing end comes in. Nothing swings or bounces. When the answer is over it flows back to the middle the same way.
- **Sound needs one press.** Browsers allow sound only after the visitor has pressed or typed something on the page. Opening the assistant from the help panel is such a press, in the app and on the web. Only the voice agent page opened directly by its address is a fresh page: there Safari and Firefox start the welcome with the first press or key. With an iPhone's ring switch on silent, the element asks iOS to play the voice anyway (Safari 16.4 and later; not yet tried on a device). If no sound comes, the orb and the captions still run.

The recording is made with [Piper](https://github.com/OHF-Voice/piper1-gpl) and the SwissDial voice for Zurich German (there is no Zug voice), see [`NOTICE.md`](NOTICE.md). The script writes the sound, the caption timings and the moment each figure is due; the timings come from the voice itself:

```bash
pip install "piper-tts[alignment]" huggingface_hub   # and ffmpeg
python scripts/make-welcome.py   # writes projects/voicebot-element/src/app/speech/welcome.{mp3,ts}
```

Change `SCRIPT` or `DIALECT` at the top of the script to try another text or one of the other seven dialect voices. A mark such as `[bill]` in the script names the figure the orb turns into just before the next word; what each name shows is in [`welcome-figures.ts`](projects/voicebot-element/src/app/speech/welcome-figures.ts). The sound is built into `css-voicebot.js`, so the element stays one file; the recording is about 170 kB of it.

The round button in the bottom right corner mutes the microphone. In this prototype it only changes its own look, because no microphone is used. Legal and cookie links are not repeated here: they are on the page that leads to the assistant.

Theming is done with CSS custom properties on the element: `--css-voicebot-brand` (logo, orb), `--css-voicebot-navy`, `--css-voicebot-background`, `--css-voicebot-font`, `--css-voicebot-orb-size`, `--css-voicebot-caption-size`.

In an Angular or Ionic template, add `CUSTOM_ELEMENTS_SCHEMA` to the component and write `<css-voicebot [attr.locale]="locale()" (voicebot-close)="close()"></css-voicebot>`.

## Figures: what the orb can turn into

While the assistant speaks, the orb can show what it is saying. Its dots fly together and melt into one solid, simple shape, and return to the ball afterwards. A figure is described by a **cue**, a small JSON object. The answer pipeline would send a cue together with the sentence it belongs to; the host sets it on the element and sets `null` when the sentence is over:

```js
const agent = document.querySelector('css-voicebot');
agent.figure = { kind: 'amount', text: 'CHF 300', icon: 'health', caption: 'Your deductible' };
agent.figure = null; // back to the orb
```

| `kind`      | Shows                                                        | Main fields                                                                    |
| ----------- | ------------------------------------------------------------ | ------------------------------------------------------------------------------ |
| `icon`      | One pictogram, optionally with an amount and a status mark   | `name`, `amount`, `mark`                                                       |
| `amount`    | A number or short text written large, optionally a pictogram | `text` (up to 12 signs), `icon`                                                |
| `row`       | Up to four pictograms side by side: choices, or a sequence   | `items: [{ icon, label, mark, amount }]`, `arrows`, `arrowLabels`, `highlight` |
| `bars`      | Up to eight bars to compare amounts                          | `bars: [{ value, label, valueLabel }]`, `highlight`                            |
| `line`      | A development over time                                      | `values`, `labels: [first, last]`, `endLabel`                                  |
| `donut`     | Shares of a whole as a ring                                  | `parts: [{ value, label }]`, `centre`, `highlight`                             |
| `split`     | One bar divided into parts: who pays what                    | `parts: [{ value, label, emphasis }]`, `highlight`                             |
| `meter`     | Progress towards a limit as a ring                           | `value`, `max`, `centre`                                                       |
| `timeline`  | 2–6 dates, ages or stages                                    | `points`, `highlight` or inclusive `span`                                      |
| `checklist` | Up to four labelled status marks                             | `items: [{ mark, label }]`                                                     |
| `layers`    | Up to four levels of cover, base first                       | `layers`, `highlight`                                                          |
| `units`     | Up to ten copies of a pictogram, some pointed out            | `icon`, `total`, `active`                                                      |

Marks on icons, row items and checklists use `yes`, `no`, `partly` or `question`.
Row amounts use the same stroke alphabet as the large numbers. Arrow labels sit between the items.

During the welcome the recording decides which figure is shown when. A cue set by the host takes its place.

Every cue may also carry a `caption` (one line below the figure) and an `alt` text for screen readers; without `alt` the element describes the figure from its texts. `highlight` is the index of the part to point out; `emphasis` is `accent`, `normal` or `faint`. The full types and limits are in [`figures/spec.ts`](projects/voicebot-element/src/app/orb/figures/spec.ts).

Rules of the format:

- **The element does no insurance maths and knows no prices.** The cue carries finished numbers and finished texts in the customer's language, computed by the backend. The element only draws them.
- **A cue is checked before it is drawn.** Unknown kinds or pictograms, missing numbers and oversized lists are refused or cut to the limits; a cue that cannot be shown is ignored and the orb stays.
- **Three tones only:** the logo blue, the dark blue for the part that matters, and a pale blue for the rest. Pictograms come from Ionicons, the icon set of Ionic (116 in the gallery, under insurance names such as `insurance`, `health`, `hospital`, `bill`, `family`).
- **Reduced motion:** the figure appears as a still picture without the flight.

The library is plain TypeScript in [`projects/voicebot-element/src/app/orb/figures/`](projects/voicebot-element/src/app/orb/figures/) and has no dependencies besides Angular for the component around it. `examples.ts` holds eight example stories in four languages (`bill`, `copayment`, `deductibles`, `year`, `hospital`, `models`, `cover`, `advice`); they use only amounts fixed by law or a named worked example, and recommend nothing. `npm run icons` regenerates the pictogram data from the installed Ionicons package.

The gallery also loads a separate `element/orb-faq.js` module with 100 localized questions
in ten topic files. Select a question to loop through its steps, or open
`/figures/?lang=fr#faq=costshare-03` directly. The bill and switching deadline are the two
reference stories. The remaining 98 questions have placeholders for authors to fill.
[Writing an FAQ story](docs/orb-faq-authoring.md) covers cues, pictograms, tests and recording.

![The example stories as figures](docs/screenshots/orb-figures.png)

## What is real and what is not

- The layouts were rebuilt from the public myCSS login page (`id.css.ch`) and a screenshot of the app's start screen. Sizes and colours were measured there; see [`css-brand-style-guide.md`](../../hackathon/partners/css/css-brand-style-guide.md).
- The login fields are drawn, not real inputs. Nothing can be typed, stored or sent.
- The app's "Login" and "Register" buttons and its loading screen are our estimate: the real ones were not visible in our reference.
- The welcome, the figures and their texts are examples. No answer pipeline is connected, so nothing decides yet which figure fits which sentence.
- The CSS logo and name are trademarks and the CSS font is commercial: see [`NOTICE.md`](NOTICE.md).

## Screenshots

Rendered from this code (font: Mulish, see the notice).

| App: start                                             | App: help sheet                                                          | App: assistant                                                 |
| ------------------------------------------------------ | ------------------------------------------------------------------------ | -------------------------------------------------------------- |
| ![App start screen](docs/screenshots/mobile-start.png) | ![App help sheet with the third entry](docs/screenshots/mobile-help.png) | ![Assistant in the app](docs/screenshots/mobile-assistant.png) |

| Web: login                                            | Web: help panel                                                               | Web: voice agent page                                                      |
| ----------------------------------------------------- | ----------------------------------------------------------------------------- | -------------------------------------------------------------------------- |
| ![Web login mockup](docs/screenshots/web-desktop.png) | ![Web help panel with the third entry](docs/screenshots/web-desktop-help.png) | ![Voice agent page on the web](docs/screenshots/web-desktop-assistant.png) |

More: [loading screen](docs/screenshots/mobile-splash.png), [web help panel at phone width](docs/screenshots/web-phone-help.png), [the orb over time](docs/screenshots/orb-contact-sheet.png): idle, building up from single dots, and speaking (taken before the greeting was added, with a calmer orb); [figures at phone sizes](docs/screenshots/orb-figures-phone.png).

## Build order

The app and the web login page copy `css-voicebot.js` from the element's build output, and the voice agent page under `web/voice-agent/` is the element's own build. `npm run build` builds in the right order and puts the page in place. If you run `ng build mycss-mobile` or `ng build mycss-web` on its own, build `voicebot-element` first and copy `dist/voicebot-element/browser/main.js` to `dist/voicebot-element/css-voicebot.js`, as `scripts/build-site.mjs` does. `ng serve mycss-web` serves the login page without the voice agent page, and without the element too unless it was built before: the help entry then just follows its link.
