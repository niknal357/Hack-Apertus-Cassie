# myCSS voice assistant: integration mockups

A static prototype that shows **where** a voice-first AI assistant would live in myCSS and **what** it looks like: a third entry in the existing help panel, next to the Customer Service Centre and the 24/7 medical advice line. Choosing it opens the voice agent full screen: the CSS logo top left, the four languages (web only) and a close button top right, an orb made of flowing dots, captions below it while it speaks, and the microphone's mute button bottom right. The orb can turn into a simple figure that shows what is being said: a pictogram, an amount such as CHF 300, a few bars, a line or a ring (see [Figures](#figures-what-the-orb-can-turn-into)). The assistant is called **Cassie**. When it opens it says a recorded welcome of about 40 seconds: a greeting, then one worked example during which the orb turns into figures. On its own it does not listen: typed text stands in for speech. Started with [`./start.sh`](../../start.sh) at the repo root, the same screens talk for real (see [Live](#live-talking-for-real-with-the-voice-backend)). Given a backend that asks the language model, Cassie answers a typed question and the orb shows the customer's own case, with every amount worked out in the element (see [Generative UI](#generative-ui-the-model-picks-the-graphic-the-element-does-the-sums) and the [showcase](#showcase-a-conversation-with-cassie)).

On the web the voice agent is **a page of its own** at `voice-agent/`, below the login page, so it can be added to the site separately. The help panel links to that page, and a plain click on the link opens the same element right on the login page instead, full screen: the assistant greets aloud, and Safari and Firefox only let a page make sound if the visitor pressed something on that very page. In the app it opens as a full-screen modal. All of them show the same `<css-voicebot>` element.

It uses only the CSS frontend stack from the challenge cheat sheet: **Angular** for the web portal and **Ionic with Angular** for the app, in TypeScript.

| Project                     | What it is                                                                                                                                                   | Stack                            |
| --------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------- |
| `projects/voicebot-element` | The whole voice agent screen as one custom element, `<css-voicebot>`, compiled to a single file `css-voicebot.js`, plus the standalone page that shows it.   | Angular 22 + `@angular/elements` |
| `projects/mycss-mobile`     | Mockup of the myCSS app: loading screen, "Welcome back" screen, the "?" help sheet with the new third entry, which opens the element in a full-screen modal. | Ionic 9 + Angular 22             |
| `projects/mycss-web`        | Mockup of the myCSS web login page with the "Do you need assistance?" panel and the new third entry, a link to the voice agent page.                         | Angular 22                       |
| `projects/shared`           | Design tokens, texts (de, fr, it, en), the logo, the loading screen and the opening transition.                                                              | CSS, TypeScript                  |
| `site/`                     | Start page that links the three builds and shows the app in a phone frame; the figure gallery; the showcase page with its recorded voice and answers.        | HTML                             |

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
| `http://127.0.0.1:4300/showcase/`        | A conversation of about 90 seconds with Cassie, then your own typed questions                  |

Add `?lang=de`, `fr`, `it` or `en` to choose the language. `npm run build` only builds (`dist/site`); `npm run serve` only serves; `npm test` runs the tests of the orb's figure library and of the welcome (`scripts/test-orb.mjs`) and of the generative UI logic (`scripts/test-genui.mjs`): the sums, spoken numbers, the UIDL reader, the conversation logic, the recorded answers, and that the showcase voice names the same amounts as the logic.

| Script                       | What it does                                                                                                             |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| `scripts/build-site.mjs`     | `npm run build`: builds the three projects and puts the site together in `dist/site`                                     |
| `scripts/serve-site.mjs`     | `npm run serve`: serves `dist/site`, forwards `/api/*` to the generative UI backend and `/api/say` to the speech service |
| `scripts/say-server.py`      | The speech service of the showcase: asks css-tts for an answer's sound and works out when each word is said              |
| `scripts/make-orb-icons.mjs` | `npm run icons`: regenerates the pictogram data from the installed Ionicons package                                      |
| `scripts/make-welcome.py`    | Records Cassie's welcome with css-tts (see [the welcome](#cassies-welcome-voice-captions-and-figures))                   |
| `scripts/make-showcase.py`   | Records Cassie's voice for the showcase with css-tts                                                                     |
| `scripts/css_voice.py`       | What the three scripts above share: asks css-tts for a sentence and works out the time of each word                      |
| `scripts/test_css_voice.py`  | Checks those word times on sounds made on the spot (no css-tts needed)                                                   |
| `scripts/record-genui.mjs`   | Records Apertus's answers to the showcase's questions from a running backend                                             |

## Use the element in another page

```html
<script type="module" src="css-voicebot.js"></script>
<css-voicebot locale="de" style="height: 100dvh"></css-voicebot>
```

| Attribute         | Values                                                                                                                                                                                                        | Default  |
| ----------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- |
| `locale`          | `de`, `fr`, `it`, `en`                                                                                                                                                                                        | `en`     |
| `language-switch` | `on`, `off`: `off` hides the language buttons, for hosts that set the language themselves (the app does)                                                                                                      | `on`     |
| `figure`          | A figure cue as JSON text (as a property: an object, or `null` for the orb). See below.                                                                                                                       | none     |
| `demo`            | Name of a built-in example story, played in a loop. For demonstrations only.                                                                                                                                  | none     |
| `welcome`         | `on`, `off`: `off` keeps Cassie from saying its welcome when the element appears                                                                                                                              | `on`     |
| `live`            | `auto`: talk for real where the voice service answers; `on`: always. See Live below.                                                                                                                          | none     |
| `service-url`     | Where the voice service (the Java backend) is, for a host whose page is not served by it: the myCSS app. The health, the WebSocket and the speech detector's files are then asked there.                      | own site |
| `reveal-orb-at`   | For a host that uncovers the element bit by bit, as the mockups do: the moment, on the page's clock (`performance.now()`), from which the orb's upper place can be seen. The orb and the greeting start then. | at once  |
| `reveal-edges-at` | The same for the bar at the top: the logo and the buttons start then.                                                                                                                                         | at once  |
| `assistant-url`   | Address of the backend that asks the language model, such as `/`. See Generative UI below.                                                                                                                    | none     |
| `voice-url`       | Address of the speech service that reads the answers. Without one an answer is shown in captions alone.                                                                                                       | none     |

| Property or method    | What it does                                                                                                                                                            |
| --------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `assistant`           | An object with `answer(request, signal)` and `panel(request, signal)`, for a host that reaches the model another way. Used instead of `assistant-url`.                  |
| `speaker`             | An object with `say(text, lang, signal)` that gives the voice of an answer, for a host that reaches a voice another way. Used instead of `voice-url`.                   |
| `ask(text, options?)` | Takes what the customer said, as text. Cassie answers and the orb shows the case. Resolves with the turn, or `null` if a newer question or the close button came first. |
| `speak(voice)`        | Says a recorded line that answers nothing, such as an introduction.                                                                                                     |
| `reset()`             | Forgets the conversation; the orb is the orb again.                                                                                                                     |

| Event             | When                                                                                                                               | `detail`          |
| ----------------- | ---------------------------------------------------------------------------------------------------------------------------------- | ----------------- |
| `voicebot-close`  | The close button was pressed. The host decides what closing means: the page goes back to the login page, the app closes its modal. | none              |
| `voicebot-locale` | A language was picked in the element.                                                                                              | the new locale    |
| `voicebot-mute`   | The mute button was pressed.                                                                                                       | `true` when muted |
| `voicebot-turn`   | Cassie answers something the customer said, before she says it.                                                                    | the turn          |

When the element appears it plays a short intro: the logo is drawn as if by a pen, the orb builds up from single dots, the controls fade in, and the assistant greets. The orb forms where it will be while she greets, in its upper place, so it does not have to move for her first words; she starts about 0.85 s after its first dots. (Where no greeting is to come, or a press is needed first, it forms in the middle.) Both hosts lead into it with white that flows out from the exact point that was pressed until it fills the screen (`projects/shared/bubble.ts`). It moves like a liquid: its front sways a little, and where it meets an edge of the screen it creeps ahead along that edge in a meniscus. The element is there from the first moment and is seen through the white as it spreads, so nothing waits for the white to finish: the host tells the element when its parts can be seen (`reveal-orb-at`, `reveal-edges-at`), and the orb forms as soon as its place is white. The white itself is plain, with no rim and no shadow. It sets off the light of the frame: each point of an edge of the screen lights up softly in the logo blue the moment the white touches it, so the light runs along the frame with the white. It goes dark the same way: each point a moment after it lit up, so the frame clears from where the white started (the bottom of the screen in the mock-ups) round to where it arrived last, not all at once. Visitors who ask for reduced motion get none of this motion: for them the orb is a still picture that changes its place without travelling, and the welcome, its captions and its figures come without animation.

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
- **Layout.** While the assistant only listens the orb is all there is, and rests in the exact middle of the screen, in the app and on the web. Just before it answers, the orb moves a third of the way down the screen and the captions appear below it. It flows there like a drop of something thick, in a little under a second: its leading end sets off first, the rest is drawn out long and thin behind it, and it gathers itself round again as its trailing end comes in. Nothing swings or bounces. When the answer is over it flows back to the middle the same way.
- **Sound needs one press.** Browsers allow sound only after the visitor has pressed or typed something on the page. Opening the assistant from the help panel is such a press, in the app and on the web. Only the voice agent page opened directly by its address is a fresh page: there Safari and Firefox start the welcome with the first press or key. With an iPhone's ring switch on silent, the element asks iOS to play the voice anyway (Safari 16.4 and later; not yet tried on a device). If no sound comes, the orb and the captions still run.

The recording is made with the project's voice, [css-tts](../css-tts/README.md) (a Qwen3-TTS voice clone on a machine with an NVIDIA GPU), see [`NOTICE.md`](NOTICE.md). The script writes the sound, the caption timings and the moment each figure is due. Every sentence starts at a known second; within a sentence css-tts does not tell when a word is said, so the times are worked out from the voice's pauses and the words' length (within about 0.3 s on a check against speech recognition):

```bash
# needs ffmpeg, and css-tts running at TTS_URL (default http://127.0.0.1:8020)
TTS_URL=https://<address of css-tts> python scripts/make-welcome.py   # writes projects/voicebot-element/src/app/speech/welcome.{mp3,ts}
```

The script names the voice (`VOICE`, `css-lu`) and sends the text with the same spellings for the voice as the live prototype (`demo-one/backend/dialect.py`). Change `SCRIPT` at the top of the script to try another text, or `SEED` for another reading of the same text. A mark such as `[bill]` in the script names the figure the orb turns into right before the next word; what each name shows is in [`welcome-figures.ts`](projects/voicebot-element/src/app/speech/welcome-figures.ts). Only the two numbers of the example are set there: the amounts come from the same sums and the same figures as every answer of the assistant (`genui/maths.ts`, `genui/scenes.ts`). The sound is built into `css-voicebot.js`, so the element stays one file; the recording is about 200 kB of it.

The round button in the bottom right corner mutes the microphone. In this prototype it only changes its own look, because no microphone is used. Legal and cookie links are not repeated here: they are on the page that leads to the assistant.

Theming is done with CSS custom properties on the element: `--css-voicebot-brand` (logo, orb), `--css-voicebot-navy`, `--css-voicebot-background`, `--css-voicebot-font`, `--css-voicebot-orb-size`, `--css-voicebot-caption-size`.

In an Angular or Ionic template, add `CUSTOM_ELEMENTS_SCHEMA` to the component and write `<css-voicebot [attr.locale]="locale()" (voicebot-close)="close()"></css-voicebot>`.

## Figures: what the orb can turn into

While the assistant speaks, the orb can show what it is saying. Its dots fly together and melt into one solid, simple shape, and return to the ball afterwards. A figure is described by a **cue**, a small JSON object. In the prototype the cues of an answer are made in the element by the [generative UI](#generative-ui-the-model-picks-the-graphic-the-element-does-the-sums) from the computed amounts; that is the main path. A host can also set a cue itself, and `null` when the sentence is over:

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

During the welcome the recording decides which figure is shown when, and during an answer the generative UI does. A cue set by the host takes the place of both.

Every cue may also carry a `caption` (a one-line summary; it is not drawn, the screen shows the figure and the spoken words only, and screen readers get it in the figure's description) and an `alt` text for screen readers; without `alt` the element describes the figure from its texts. `highlight` is the index of the part to point out; `emphasis` is `accent`, `normal` or `faint`. The full types and limits are in [`figures/spec.ts`](projects/voicebot-element/src/app/orb/figures/spec.ts).

Rules of the format:

- **The figure library does no insurance maths and knows no prices.** The cue carries finished numbers and finished texts in the customer's language. The library only draws them. The sums are done one layer up, in `genui/maths.ts`, and never by the language model.
- **A cue is checked before it is drawn.** Unknown kinds or pictograms, missing numbers and oversized lists are refused or cut to the limits; a cue that cannot be shown is ignored and the orb stays.
- **Three tones only:** the logo blue, the dark blue for the part that matters, and a pale blue for the rest. Pictograms come from Ionicons, the icon set of Ionic (116 in the gallery, under insurance names such as `insurance`, `health`, `hospital`, `bill`, `family`).
- **Pace.** Every change (orb to figure, figure to figure, figure back to the orb) starts slowly, is fastest half-way and ends slowly, and so does each single blob on its own flight. The curve is `changeEase` in `orb/orb-field.ts` (6s⁵ − 15s⁴ + 10s³ over the 1.3 seconds of a change). Before a change begins the element goes through it once as a coarse picture, adds up how much of the picture differs from one moment to the next, and paces the change so that what is seen follows the curve, whatever the two pictures are. It follows it to within about a tenth of the change; it is kept from following it more closely, because single blobs would then have to race where little is to be seen. Where only a part of a figure changes, that part takes the whole time. A change that is cut short by the next one does not stop: the blobs carry on at the speed they have and turn towards their new places. The orb's move between its two places, the captions and the texts of a figure follow the same curve. `npm test` measures all of this on the pictures drawn.
- **Flow.** A picture never thins out while it changes. Each blob stands for the same area all the way: what leaves a shape is as much as the drop that flies and as much as what it adds where it lands, so a figure is poured from one place to the next and is never a cloud of specks in between. The blobs set off one after the other, each on a flight half as long as the change. What is already where the next figure needs it stays there, and only the difference flows: where just the emphasis changes, the colour moves across shapes that stand still. A blob the next figure has no dot for goes into the nearest part of it and adds nothing there.
- **Exact shapes.** Blobs that flow together only come near a shape: corners get round, joints swell, stroke ends fall short. So every figure also carries the exact shapes its dots stand for (`forms`: lines of a thickness, and outlines), and the fluid shows those. They are cast onto the fluid's grid once per figure; at every point a shape is as high as the share of its ink that has arrived around it, so it fills where blobs land, thins out where they leave, and is exactly what was drawn once all are in place. A settled figure still breathes: its outline sways as one body and its edge swells a little as a ripple passes. Boxes and ring parts have slightly rounded corners, as a liquid would. Dots laid out by hand without a form are shaped by the blobs alone, as before (`orb/fluid.ts`, `orb/figures/ink.ts`).
- **What stays.** Once an answer is said, its last figure stays only if it is worth looking at: a graph, an amount, the timeline, the case so far. A pictogram that only went with the words (a question, a handover) does not stay: the orb is the orb again. A scene step says so with `passing` (`genui/scenes.ts`).
- **Reduced motion:** the figure appears as a still picture without the flight.

The library is plain TypeScript in [`projects/voicebot-element/src/app/orb/figures/`](projects/voicebot-element/src/app/orb/figures/) and has no dependencies besides Angular for the component around it. `examples.ts` holds eight example stories in four languages (`bill`, `copayment`, `deductibles`, `year`, `hospital`, `models`, `cover`, `advice`); they use only amounts fixed by law or a named worked example, and recommend nothing. `npm run icons` regenerates the pictogram data from the installed Ionicons package.

The gallery also loads a separate `element/orb-faq.js` module with 100 localized questions
in ten topic files. Select a question to loop through its steps, or open
`/figures/?lang=fr#faq=costshare-03` directly. The bill and switching deadline are the two
reference stories. The remaining 98 questions have placeholders for authors to fill.
[Writing an FAQ story](docs/orb-faq-authoring.md) covers cues, pictograms, tests and recording.

![The example stories as figures](docs/screenshots/orb-figures.png)

## Generative UI: the model picks the graphic, the element does the sums

When the customer asks a question, the language model (Apertus) answers twice at the same time: one or two short sentences to say, and a few lines of **UIDL**, a small description language that picks one graphic and passes on the numbers the customer said. The element reads those lines, works out every amount itself and turns the orb into figures of the customer's own case. If a number is missing, Cassie asks for it with a fixed sentence, one number at a time, and reads the short reply ("drühundert", "nein", "weiss nicht") without asking the model again. The code is in [`projects/voicebot-element/src/app/genui/`](projects/voicebot-element/src/app/genui/).

| The model writes                                           | The orb shows                                                                                                                                                                                                                                             |
| ---------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `split bill=850 franchise=300`                             | One bill: the bill, then the split bar with the deductible, the co-payment and the insurer's part pointed out one after the other, then two bars, what you pay and what CSS pays.                                                                         |
| `year franchise=300 spent=4200`                            | The year so far: two rings (the deductible paid of the deductible chosen, the co-payment paid of CHF 700), then two bars, what was paid this year and the most that can still come.                                                                       |
| `need bill franchise`                                      | A pictogram for each number, with its amount or "?". The one Cassie asks for is pointed out.                                                                                                                                                              |
| `timeline` with `event "Arzt" date=2026-12 kind=treatment` | Up to four pictograms in a row with their dates. Treatments count, so those of the later calendar year are pointed out; bills are held back.                                                                                                              |
| `factors`                                                  | A fixed, neutral comparison of a deductible of CHF 300 and one of CHF 2'500: the premium, the most you pay in a year, and for whom each tends to fit. Neither side is pointed out.                                                                        |
| `ask "…"` with `chip "…"`                                  | A question mark, the question below it, and up to four answers to press instead of saying them.                                                                                                                                                           |
| `handover "Kundendienst" channel=phone`                    | The channel as a pictogram (phone, chat, myCSS, advisor or branch) with its few words.                                                                                                                                                                    |
| `source S1`                                                | The names of the sources of the answer: BAG, KVG Art. 64, priminfo.admin.ch or CSS Kundendienst. They are part of the turn (`sources`) and are shown as one line in the bottom left corner, each a link to its page (`SOURCE_LINKS` in `genui/texts.ts`). |

The reader is forgiving: other quotation marks, other names for the same element (`calc`, `chart`, `table`) and text around the lines are accepted, and what it cannot read is left out. Headings, text and lists are never shown: the spoken answer does the explaining.

Rules, enforced in the element and not only asked of the model:

- **The model never calculates.** Every amount comes from [`maths.ts`](projects/voicebot-element/src/app/genui/maths.ts): first the deductible, then 10 % of the rest up to CHF 700 a year, the insurer pays what remains. When Cassie names the amounts of a case, that sentence is built from the same numbers ([`texts.ts`](projects/voicebot-element/src/app/genui/texts.ts), four languages), so what is said and what is shown agree. The model's own sentences are told not to name computed amounts; the element does not check this yet.
- **The model never asks for numbers.** A missing number is asked for with a fixed sentence, one at a time. After a bill Cassie asks once whether other bills were paid this year.
- **Own numbers only.** A number in a UIDL line is used only if it appears in the conversation (the question, the turns before it, or the spoken answer to it), spelled-out numbers included. Otherwise it is treated as missing and Cassie asks for it.
- **One main graphic per answer.** If the model writes several, dates come first, then the comparison, then a bill or a year, then the question for numbers.
- **The comparison never points one side out**, and it appears only when the customer asks which deductible to choose. Otherwise the question is treated as one about their own bill.
- **The spoken answer is short.** It is cut after its second sentence, and sentences about "the graphic" are dropped.
- **A result is said by the sums, not by the model.** Once a bill or a year is complete, Cassie explains it in fixed sentences built from the same sums as the figure: the bill, the deductible, the co-payment, what CSS pays, what the customer pays. Each sentence names its figure step, so the figure changes with the sentence. The model's own sentence is said only while no result is shown (a general explanation, dates, the comparison, a handover).

How a host uses it: name the backend with `assistant-url` (or pass an `assistant` object), and give the element what the customer said with `ask()`. Every answer also comes out as the event `voicebot-turn`; its `detail` is the turn: `say` (what Cassie says), `question` (what she asks next), `scene` (the figures, step by step), `marks` (where in `say` each figure step is spoken of), `chips` (answers to press), `sources`, `note`, `lang`, and `local` (true if worked out without the model).

```html
<script type="module" src="css-voicebot.js"></script>
<css-voicebot locale="de" welcome="off" assistant-url="/"></css-voicebot>
<script type="module">
  await customElements.whenDefined('css-voicebot');
  const agent = document.querySelector('css-voicebot');
  agent.addEventListener('voicebot-turn', (event) =>
    console.log(event.detail.say, event.detail.question),
  );
  await agent.ask('Ich habe eine Arztrechnung über 850 Franken. Was muss ich selber zahlen?');
  await agent.ask('drühundert'); // the answer to "Wie hoch ist Ihre Franchise?", read in the element
</script>
```

The backend offers two addresses, `POST {assistant-url}api/answer` and `POST {assistant-url}api/panel`. Both take `{ text, lang, history }` and answer with newline-delimited JSON: `{"t":"d","c":"…"}` for a piece of text, `{"t":"done"}` at the end, `{"t":"err","msg":"…"}` for a failure ([`assistant.ts`](projects/voicebot-element/src/app/genui/assistant.ts)). If the panel fails, the answer is still said; if the answer fails, Cassie says that it did not work. In the hackathon the backend is the gen-ui demo server (below). In production a Java backend would offer the same two addresses and hold the prompts.

**The voice of an answer.** With `voice-url` (or a `speaker` object) the element asks for the voice of what it is about to say: `POST {voice-url}api/say` with `{ text, lang }`, answered with `{ lang, text, seconds, words, audio }`, where `words` holds the start and end second of every word and `audio` is the sound in base64 ([`live-voice.ts`](projects/voicebot-element/src/app/speech/live-voice.ts)). `204` means no voice for this language. The captions and the figures then follow the voice as they do for a recording. If the service does not answer within 8 seconds, the answer is shown in captions alone.

The logic is a TypeScript port of the team's generative UI demo by niknal, on the branch `gen-ui-demo` in the folder `gen-ui/`: its UIDL, its prompts, its server, and a benchmark of Apertus 8B and 70B on UIDL (`gen-ui/bench/REPORT.md`). New here is how it is shown: instead of a panel of boxes, each graphic is drawn by the orb's own figures ([`scenes.ts`](projects/voicebot-element/src/app/genui/scenes.ts)).

## Showcase: a conversation with Cassie

`/showcase/` plays a conversation of about 90 seconds. The customer's words are typed on the screen, as speech recognition would deliver them, and Cassie answers aloud in Zurich German words (the voice has a Lucerne speaker's accent) while the orb shows the customer's own case: the numbers she still needs as pictograms with "?", a bill of CHF 850 with a deductible of CHF 300 (you pay CHF 355, CSS CHF 495), the same bill once CHF 200 of the deductible were already paid this year, the year so far after CHF 4'200 of costs, a treatment in December with its bill in January, and the question which deductible to choose, answered with the neutral comparison and a handover. Afterwards the visitor can type questions.

What is worked out while the page plays: which figures appear and with which amounts, by the element's own logic. What is recorded: Cassie's voice in the showcase ([`reel/`](site/showcase/reel/), [`reel.json`](site/showcase/reel.json)), and the answers of Apertus 70B to the showcase's questions and to the sample questions in [`samples.json`](site/showcase/samples.json) ([`recorded.json`](site/showcase/recorded.json), recorded on 4 December 2026). The sample questions include Swiss German, French, Italian and English ones, a question with personal data and one without numbers.

**Live.** Start the gen-ui demo server from a checkout of the branch `gen-ui-demo`. It reads `LLM_BASE_URL`, `LLM_API_KEY` and `LLM_NAME` (default `apertus-v1-5-70b`) and listens on port 8790. `scripts/serve-site.mjs` forwards `/api/*` to `GENUI_URL` (default `http://127.0.0.1:8790`), so the showcase then answers any typed question:

```bash
node gen-ui/demo/server.mjs   # on the branch gen-ui-demo
cd src/mycss-mock && npm start
```

**Recorded.** Without the server the showcase plays the recorded answers and still reads short replies itself. Only the recorded questions get an answer from the model that way.

**A voice for typed questions.** Start the speech service next to it. `scripts/serve-site.mjs` forwards `/api/say` to `SAY_URL` (default `http://127.0.0.1:8791`), and the showcase then reads every German answer aloud with the project's voice, also the recorded ones:

```bash
TTS_URL=https://<address of css-tts> python scripts/say-server.py   # listens on 127.0.0.1:8791, asks css-tts for the sound
```

The voice reads the answer as it is written, in Standard German: css-tts writes the amounts out as words, nothing is translated into dialect yet. That is the job of the team's dialect translator once its trained adapter is there. French, Italian and English answers have no voice.

**Regenerate the voice.** Same needs as the welcome (css-tts at `TTS_URL`, ffmpeg). Change `REEL` at the top of the script to change what is said. The amounts Cassie names are written out as words; `npm test` checks them against what the element works out.

```bash
python scripts/make-showcase.py   # writes site/showcase/reel/*.mp3 and reel.json
```

**Regenerate the recorded answers.** With the gen-ui demo server running. The script asks the showcase's questions in order and with their history, as the page does, and stops if the model's panel no longer leads to the figures the recorded voice names; then run it again.

```bash
node scripts/record-genui.mjs [http://127.0.0.1:8790]   # writes site/showcase/recorded.json
```

## Live: talking for real with the voice backend

The Java backend in [`src/voicebot-api`](../voicebot-api/README.md) serves this site (`dist/site`) and answers on the same address: `/api/health` and the WebSocket `/ws` ([protocol](../demo-one/docs/protocol.md)), which it passes on to the Python pipeline in [`demo-one/backend`](../demo-one/README.md). `./start.sh` at the repo root starts both. A host whose page does not come from the backend's site, such as the myCSS app (an Ionic WebView), names the backend with `service-url="https://…"`; the health and the WebSocket are then asked there.

What a host ships for the live voice: `css-voicebot.js` and its `chunk-*.js` files next to each other (the two mockups' builds copy them, see `angular.json`). The speech detector's files, `assets/vad/` (model and worklet) and `assets/onnx/` (its WebAssembly runtime), are asked for where the voice service is: at `/assets/vad/` and `/assets/onnx/` of the page's own site, or under `service-url` where one is set, so a host built on its own (a packaged Ionic app) does not carry them; the backend serves them to the origins it allows. `scripts/build-site.mjs` puts the two folders into `dist/site/assets/`. Checked in desktop Chrome with a host page of another origin that has only the scripts; not yet tried in a packaged app. The element page (`/element/`, `/web/voice-agent/`), the web login mockup and the app mockup set `live="auto"` on `<css-voicebot>`: the element asks `/api/health`, and where the service answers it talks for real. Elsewhere, as with `npm start`, it stays the recorded prototype. The showcase does not set it. Two things can be named in the address of a live page, neither of which shows on the screen: `?dialect=zh` picks the dialect Cassie speaks (`ag be bs gr lu sg vs zh`), and `?profile=lea` logs in a synthetic myCSS customer, so that Cassie can answer from that customer's year so far.

Live, the element uses the voice session of the demo (`projects/voicebot-element/src/app/live/`, from `demo-one/frontend`): the microphone with the Silero speech detector (`@ricky0123/vad-web`, its model and runtime under `/assets/vad/` and `/assets/onnx/`), turn-taking, fillers, talking over the assistant. The look stays the element's:

- The service's spoken AI notice replaces the recorded welcome. A page opened directly asks for one tap first ("Zum Starten tippen", the one filled button of the screen), because browsers allow the microphone and sound only after a press; opened from a button of the mockups it starts at once.
- The captions show the words that are heard, as they are heard. The service sends each sentence's text and sound but not when a word falls, so the element looks at the sound (`live/word-times.ts`): no word appears during the silence at the start of a clip, the longest pauses are matched to the commas and full stops, and inside a phrase the words share the time by how long they take to say (a number counts as its spoken words). The greeting's captions are the dialect words of its sound (`spoken` in the `intro` message).
- While the microphone hears the customer, the mute button wears a ring in the logo blue.
- The orb follows the microphone while the customer speaks and the voice while Cassie answers, stirs while she thinks, and rises when there is something to show below it.
- Captions show two or three words at a time, in step with the voice. They carry Cassie's words only: what the customer said is never put on the screen ([`live/captions.ts`](projects/voicebot-element/src/app/live/captions.ts)). A word that is not her speech (the press that starts her, no microphone, no connection) is shown lower, below the orb, which then stays in the middle of the screen.
- The backend's pictures become figures of the orb ([`live/cards.ts`](projects/voicebot-element/src/app/live/cards.ts), tested in `scripts/test-live.mjs`): the bill split (`cost_split`) as a split bar, `progress` as a meter, `flow` as a row with arrows, `key_facts` as an amount, a franchise comparison (`line_chart`) as the amount where it tips (none without that point), a `handover` as who takes over: "144" with a phone for an emergency, a doctor for a medical question, a person otherwise. A handover replaces the pictures of the answer it replaces, and it shows also when its sentence has no sound. An answer with several pictures shows them one after the other while it is said, each for five seconds of her speaking, and its main (first) picture once more at the end; afterwards that main picture stays if it is a graph or an amount, a pictogram gives way to the orb. An answer that explains a rule gets the pictures of its topic from the backend (`topic_cards` in `demo-one/backend/bridge.py`), each with the sentence that says its number, so not only calculations are shown and nothing is shown that was not said. The sources (`sources` card) are one small line in the bottom left corner, never more than one line; each name is a link to the page the source can be read on where the backend sends its `url`.
- Trouble is one short line: speech that was not understood ("Ich habe Sie nicht verstanden, bitte wiederholen Sie.", or the service's own text in the caller's language), a full service ("busy") or an engine that could not start. When the link breaks, the turn in progress is dropped (nothing of it plays any more) and the element tries again after 1 s, 2 s, 4 s and so on up to 15 s, each spread by 30 %; if a turn was running, the caller is told that a new conversation began. An utterance keeps its first 60 s, the most audio the service takes; the turn still ends at the caller's pause, and a short line asks for a shorter question. The model (`mode`) is sent only when chosen in this browser.
- After a handover (not 144) or a pointer to the screen, a sheet with CSS's contact options (the same entries as the help panel, each a link that calls) opens once Cassie is silent. It never covers her or the caller speaking. A caller who cuts the answer off still gets it, once the answer to them is said; after an emergency they cut off, it shows 144 first, since the large 144 goes with the next answer ([`live/contact.ts`](projects/voicebot-element/src/app/live/contact.ts)).
- The mute button mutes the microphone; a tap on the screen cuts the answer off; closing ends the session.
- **On a loudspeaker** (laptop speakers, a phone on the table) Cassie's own voice must not reach the speech detector as the caller's. An echo canceller runs in the page in front of it ([`live/echo-canceller.ts`](projects/voicebot-element/src/app/live/echo-canceller.ts), an AudioWorklet built from that class by [`live/echo-worklet.ts`](projects/voicebot-element/src/app/live/echo-worklet.ts)). It compares the microphone with what the page plays: it finds the delay (up to 600 ms, Bluetooth included), subtracts her voice with an adaptive filter (about 20 dB) and turns down what is left of it (about 15 to 40 dB more), within about 2.5 s of her greeting. It runs in both microphone modes; on desktop Chrome the browser's own echo cancellation works in front of it. In `speaker` mode (the default on Android only; `?audio=speaker` or `?audio=call` in the address chooses) the talk-over detector ([`live/echo-detector.ts`](projects/voicebot-element/src/app/live/echo-detector.ts)) judges the cleaned signal. It learns her echo again once the canceller has settled, and before that it takes a band her voice has not reached yet for as loud as the loudest one.
- Only words cut her off. Speech over an answer first turns it down, then pauses it after about two words; the answer is cut only when speech recognition returns the caller's words and they are not her own coming back ([`live/echo-text.ts`](projects/voicebot-element/src/app/live/echo-text.ts): at least three words, 60 % of their neighbouring pairs as she said them in the last 20 s). A cough, a clap, music or her own echo give no words, and the answer goes on where it paused. Fillers are never talked over: speech during one is an ordinary turn. The "Mhm" after a turn waits for its transcript, so an empty turn gets no "Mhm"; a turn that turns out empty after a filler shows the "not understood" line instead of leaving silence. The log lines `echo-canceller:` (delay, how much echo it removed, CPU) and `talk-over:` show what happened.

## What is real and what is not

- The layouts were rebuilt from the public myCSS login page (`id.css.ch`) and a screenshot of the app's start screen. Sizes and colours were measured there; see [`css-brand-style-guide.md`](../../docs/hackathon/partners/css/css-brand-style-guide.md).
- The login fields are drawn, not real inputs. Nothing can be typed, stored or sent.
- The third entry of the help panel is our addition: the real panels have two entries.
- The app's "Login" and "Register" buttons and its loading screen are our estimate: the real ones were not visible in our reference.
- The welcome and the example stories are fixed examples. Answers to questions come from Apertus through the gen-ui demo server, or from its recorded answers in the showcase; the figures and amounts of an answer are worked out by the element.
- On its own (`npm start`) the prototype has no speech recognition: the customer's words are typed and the microphone is not used. Served by the Java backend ([`src/voicebot-api`](../voicebot-api/README.md), started with the pipeline by `./start.sh`), the element talks for real (see [Live](#live-talking-for-real-with-the-voice-backend)).
- Answers to typed questions are read aloud only where the speech service runs (`scripts/say-server.py`) and reaches css-tts, and only in German: the voice reads Standard German text. Without it their captions run by the clock. The voice needs about a third of the time it speaks, and the page waits 8 s for it: an answer of more than about three sentences is shown without sound. The times of the words are an estimate (see [the welcome](#cassies-welcome-voice-captions-and-figures)), least exact right after an amount. The welcome and the showcase are recordings of the same voice.
- The model does not always pass on a number the customer said in a long sentence. Cassie then asks for it again.
- The yearly limit on the co-payment is the adult one, CHF 700. The children's limit of CHF 350 is not handled.
- Amounts are rounded to the Rappen, not to 5 Rappen.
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
