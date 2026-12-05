import {
  ChangeDetectionStrategy,
  Component,
  DestroyRef,
  type OnInit,
  ElementRef,
  ViewEncapsulation,
  afterNextRender,
  computed,
  effect,
  inject,
  input,
  linkedSignal,
  output,
  signal,
  untracked,
  viewChild,
} from '@angular/core';

import {
  type Assistant,
  type Turn,
  GenUi,
  SOURCE_LINKS,
  TEXTS as SAID,
  httpAssistant,
  lastingStep,
} from './genui';
import {
  type OrbFigure,
  type OrbFigureSpec,
  buildFigure,
  exampleStory,
  figureFromCue,
} from './orb/figures';
import { ORB_MOVE_SECONDS, VoicebotOrb } from './orb/orb';
import { pacedLine } from './speech/paced';
import {
  type Speaker,
  type Spoken,
  VOICE_MS,
  fitting,
  httpSpeaker,
  timedLine,
} from './speech/live-voice';
import {
  type Cue,
  type SpokenLine,
  cueAt,
  markAt,
  CAPTION_LINGER_SECONDS,
} from './speech/spoken-line';
import { LIVE_CAPTION_WORDS, spokenCaption } from './live/captions';
import { wordAt } from './live/word-times';
import {
  type FigureClock,
  type ShownSource,
  contactCards,
  figureAfterwards,
  figureSequence,
  figuresForCards,
  sourcesOf,
  sourcesWord,
  tickFigures,
} from './live/cards';
import { CONTACT } from './live/contact';
import { VoiceSessionService } from './live/voice-session.service';
import { serviceAddress } from './live/service-address';
import { WELCOME } from './speech/welcome';
import welcomeSound from './speech/welcome.mp3';
import { WELCOME_FIGURES, welcomeFigure } from './speech/welcome-figures';
import { type SayOptions, type Voice, say, sayWithoutSound } from './speech/voice-player';

const LOCALES = ['de', 'fr', 'it', 'en'] as const;
type Locale = (typeof LOCALES)[number];

interface Texts {
  orb: string;
  close: string;
  mute: string;
  /** Live: shown when the browser needs a press before it lets the page use the microphone and sound. */
  start: string;
  /** Live: the link to the voice service is down. */
  offline: string;
  /** Live: the microphone could not be used. */
  noMic: string;
  /** Live: something went wrong with an answer. */
  failed: string;
  /** Live: the speech was not understood (server code "stt_failed", unless the server sends its own text). */
  notHeard: string;
  /** Live: the service takes no more calls just now (code "busy"). */
  busy: string;
  /** Live: the answering engine could not start (code "engine_unavailable"). */
  unavailable: string;
  /** Live: the link broke during a turn; the service starts a new conversation. */
  restarted: string;
  /** Live: the caller spoke longer than 60 s; only the beginning is answered. */
  tooLong: string;
  /** Live: the name of the group of first questions, for screen readers. Not shown. */
  invite: string;
  /** Live: first questions to press instead of saying one. Each can be answered as it stands. */
  starters: readonly string[];
}

/** Live: how long the check for a voice service may take before the recorded welcome plays instead. */
const LIVE_PROBE_MS = 1200;

/**
 * The assistant greets this long after the orb began to form: most of it is there, and
 * its last blobs fall into place during her first words.
 */
const GREETS_AT_MS = 850;
/** Live: how long each picture of an answer is shown before the next one. */
const LIVE_FIGURE_MS = 5000;
/** Live: how often the time a picture has been on is counted. */
const LIVE_TICK_MS = 200;
/** Live: this long after her last word the answer counts as said. */
const LIVE_SETTLE_MS = 1200;
/** Live: after a handover, how long she is silent before CSS's contact options come up. */
const CONTACT_AFTER_MS = 400;
/** Seconds the orb has to get to its upper place before the first word (see orb.ts). */
const RISE_SECONDS = ORB_MOVE_SECONDS;
/** A greeting that has not come by then is not waited for: the orb goes to its resting place. */
const GREETING_WAIT_MS = 6000;
/** A host uncovers the screen in at most this long. */
const MOST_REVEAL_MS = 3000;

/**
 * Milliseconds from `from` until a moment on the page's clock, as an attribute such as
 * `reveal-orb-at="5230.5"` names it; a moment before `from`, or none: 0.
 */
function millisecondsUntil(value: string | number | null | undefined, from: number): number {
  const at = value === '' || value === null || value === undefined ? NaN : Number(value);
  return Number.isFinite(at) ? Math.round(Math.min(MOST_REVEAL_MS, Math.max(0, at - from))) : 0;
}
/** An example story waits this long as the plain orb before it starts again. */
const STORY_PAUSE_MS = 2400;
/** Longer than this, what the customer said is cut. */
const MOST_SAID = 600;

/** A line the assistant says, with what the orb turns into while it does. */
interface Act {
  line: SpokenLine;
  /** The recording of the line. Without one the captions follow the clock. */
  sound?: Uint8Array;
  /** The figure for a mark of the line, in the language of the screen; `null` is the orb itself. */
  figure: (name: string, locale: Locale) => OrbFigureSpec | null;
  /** The marks of the line, to lay their figures out ahead. */
  names: readonly string[];
  /**
   * What happens once the line is over. An answer stays: `caption` (the question the
   * assistant asked), and above it the last figure that was up, or the one `figure` picks
   * of the figures that were (`null`: none is worth keeping, the orb returns). Without
   * `stays` the orb returns.
   */
  stays?: { caption: string; figure?: (shown: readonly string[]) => string | null };
  /** Whether the figure that was up before stays until the first one of this line. */
  keeps?: boolean;
  /** Called when the line is over (`true`) or was called off (`false`). */
  done?: (said: boolean) => void;
}

/** A recording to say instead of the words the element would show by the clock. */
export interface RecordedVoice {
  line: SpokenLine;
  sound: Uint8Array;
}

/** How a question is answered, when not by the backend. */
export interface AskOptions {
  /** What the language model answered to this question at an earlier time. */
  recorded?: { answer: string; panel: string };
  /** A recording of the answer. Its marks name the steps of the figures. */
  voice?: RecordedVoice;
}

const TEXTS: Record<Locale, Texts> = {
  en: {
    orb: 'Cassie, the CSS AI assistant',
    close: 'Close assistant',
    mute: 'Mute microphone',
    start: 'Tap to start talking',
    offline: 'Reconnecting…',
    noMic: 'No microphone. Tap to try again',
    failed: 'That did not work. Please ask again',
    notHeard: 'I did not understand you, please say it again',
    busy: 'All lines are busy. Please try again shortly',
    unavailable: 'The assistant is not available just now',
    restarted: 'Connection lost. A new conversation has started',
    tooLong: 'That was long. I answer the first minute; please ask shorter questions',
    invite: 'Just ask, in your own words',
    starters: [
      'What is the deductible?',
      'Deductible 300, a bill of 850 francs: what do I pay?',
      'What is the co-payment?',
    ],
  },
  de: {
    orb: 'Cassie, die KI-Assistentin der CSS',
    close: 'Assistent schliessen',
    mute: 'Mikrofon stummschalten',
    start: 'Zum Starten tippen',
    offline: 'Verbindung wird wiederhergestellt…',
    noMic: 'Kein Mikrofon. Zum Wiederholen tippen',
    failed: 'Das hat nicht geklappt. Bitte nochmals fragen',
    notHeard: 'Ich habe Sie nicht verstanden, bitte wiederholen Sie.',
    busy: 'Gerade sind alle Leitungen besetzt. Bitte gleich nochmals versuchen',
    unavailable: 'Die Assistentin ist gerade nicht verfügbar',
    restarted: 'Verbindung unterbrochen. Ein neues Gespräch hat begonnen',
    tooLong: 'Das war lang. Ich beantworte die erste Minute, bitte fragen Sie kürzer',
    invite: 'Fragen Sie einfach, so wie Sie reden',
    starters: [
      'Was ist die Franchise?',
      'Franchise 300, Rechnung 850 Franken: Was zahle ich?',
      'Was ist der Selbstbehalt?',
    ],
  },
  fr: {
    orb: 'Cassie, l’assistante IA de la CSS',
    close: 'Fermer l’assistant',
    mute: 'Couper le micro',
    start: 'Touchez pour commencer',
    offline: 'Reconnexion…',
    noMic: 'Pas de micro. Touchez pour réessayer',
    failed: 'Cela n’a pas marché. Veuillez redemander',
    notHeard: 'Je ne vous ai pas compris, veuillez répéter',
    busy: 'Toutes les lignes sont occupées. Veuillez réessayer bientôt',
    unavailable: 'L’assistante n’est pas disponible pour le moment',
    restarted: 'Connexion perdue. Une nouvelle conversation a commencé',
    tooLong: 'C’était long. Je réponds à la première minute, posez des questions plus courtes',
    invite: 'Posez votre question, tout simplement',
    starters: [
      'C’est quoi, la franchise\u202f?',
      'Franchise 300, facture de 850 francs\u202f: combien je paie\u202f?',
      'C’est quoi, la quote-part\u202f?',
    ],
  },
  it: {
    orb: 'Cassie, l’assistente IA della CSS',
    close: 'Chiudi l’assistente',
    mute: 'Disattiva il microfono',
    start: 'Tocca per iniziare',
    offline: 'Riconnessione…',
    noMic: 'Nessun microfono. Tocca per riprovare',
    failed: 'Non ha funzionato. Chiedi di nuovo',
    notHeard: 'Non l’ho capita, per favore ripeta',
    busy: 'Tutte le linee sono occupate. Riprovi tra poco',
    unavailable: 'L’assistente non è disponibile al momento',
    restarted: 'Connessione persa. È iniziata una nuova conversazione',
    tooLong: 'Era lungo. Rispondo al primo minuto, faccia domande più brevi',
    invite: 'Chieda pure, con parole sue',
    starters: [
      'Che cos’è la franchigia?',
      'Franchigia 300, fattura di 850 franchi: quanto pago?',
      'Che cos’è l’aliquota percentuale?',
    ],
  },
};

const isOff = (value: string | null | undefined): boolean =>
  ['off', 'false', 'no'].includes((value ?? '').trim().toLowerCase());

function toLocale(value: string | null | undefined): Locale {
  const short = (value ?? '').slice(0, 2).toLowerCase() as Locale;
  return LOCALES.includes(short) ? short : 'en';
}

/**
 * <css-voicebot> — the whole voice agent screen as one framework-neutral custom element:
 * logo, language switch and close button at the top, the orb, captions below it
 * while it speaks, and the microphone's mute button in the bottom right corner.
 *
 * Design prototype: no microphone and no storage are used, and the mute button only
 * changes its own look. The network is used only if the host names a backend
 * (`assistant-url`) and passes on what the customer said (`ask`).
 *
 * When it appears it plays a short intro: the logo is drawn as if by a pen, the orb
 * builds up from single dots, and the controls fade in. Hosts lead into it with their
 * own opening transition.
 *
 * Then the assistant, Cassie, says its welcome: a greeting and one worked example of
 * about half a minute (speech/welcome.ts). It is a recording, always in Swiss German
 * whatever the `locale`: it is there to show how the orb moves to a real voice, how the
 * captions read and how the orb turns into figures, and is not the final voice. The orb
 * follows the loudness of the sound; the captions show only the few words being said.
 * While it only listens the orb rests in the exact middle of the screen. As the assistant
 * begins to answer the orb flows up to a third of the way down, like a drop, and the captions
 * follow below.
 *
 * The orb turns into figures that show what is being said (see orb/figures). Which
 * figures, and with which amounts, is decided by the generative UI (see genui): the
 * language model writes a few lines that pick a graphic and pass on the customer's
 * numbers, and the element works out every amount itself. `ask(text)` takes what the
 * customer said. A short reply to the assistant's own question ("drühundert") is read in
 * the element; anything else goes to the backend at `assistant-url`.
 *
 * A host can also set the `figure` property to a cue, a small JSON object such as
 * `{ "kind": "amount", "text": "CHF 300", "icon": "health" }`, and to `null` for the
 * orb. The `demo` attribute plays one of the built-in example stories.
 *
 * Live: with `live="auto"` the element checks for the voice service on its own site, or at
 * `service-url` (`/api/health`; the Java backend, src/voicebot-api, with the Python pipeline
 * behind it) and, where it answers, talks for real: microphone, speech recognition, the
 * answers of Apertus and its voice, over the WebSocket `/ws` (protocol in
 * demo-one/docs/protocol.md). The service's greeting replaces the recorded
 * welcome, its pictures become figures of the orb (live/cards.ts), and the mute button
 * mutes the microphone. Without a service it stays the recorded prototype. `live="on"`
 * skips the check.
 *
 * Attributes: `locale` (de | fr | it | en), `language-switch` (on | off), `welcome`
 * (on | off), `live` (auto | on), `service-url` (where the voice service is, if not on the
 * page's own site), `assistant-url` (where the backend is), `voice-url` (where the speech
 * service is; without one an answer is shown in captions alone), `figure` (a cue as JSON
 * text; as a property also an object) and `demo` (name of an example story).
 * Properties: `assistant` (an object that answers instead of the backend) and `speaker`
 * (an object that reads the answers instead of the speech service).
 * Methods: `ask(text, options?)` for what the customer said, `speak(voice)` for a
 * recorded line, `reset()` to forget the conversation.
 * Events: `voicebot-close` when the close button is pressed, `voicebot-locale`
 * (detail: the new locale) when the visitor picks a language, `voicebot-mute`
 * (detail: true when muted) when the mute button is pressed, and `voicebot-turn`
 * (detail: what the assistant says, asks and shows) for every answer.
 * Theming: CSS custom properties, see voicebot.css.
 */
@Component({
  selector: 'css-voicebot-view',
  imports: [VoicebotOrb],
  templateUrl: './voicebot.html',
  styleUrl: './voicebot.css',
  encapsulation: ViewEncapsulation.ShadowDom,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class Voicebot implements OnInit {
  readonly locale = input<string>('en');
  /** Attribute `language-switch`: "off" hides the language buttons, for hosts with their own. */
  readonly languageSwitch = input<string>('on');
  /**
   * What the orb shows: a cue (an object, or JSON text when set as an attribute), or
   * nothing for the orb itself. A cue that cannot be shown is ignored.
   */
  readonly figure = input<unknown>(null);
  /** Attribute `welcome`: "off" keeps the assistant from saying its welcome when it appears. */
  readonly welcome = input<string>('on');
  /** Name of an example story to play in a loop, such as "bill". For demonstrations only. */
  readonly demo = input<string>('');
  /** Attribute `assistant-url`: the backend that asks the language model (see genui/assistant.ts). */
  readonly assistantUrl = input<string>('', { alias: 'assistant-url' });
  /** Answers instead of the backend, for hosts that reach the model another way. */
  readonly assistant = input<Assistant | null>(null);
  /** Attribute `voice-url`: the speech service that reads the answers (see speech/live-voice.ts). */
  readonly voiceUrl = input<string>('', { alias: 'voice-url' });
  /** Reads the answers instead of the speech service, for hosts that reach a voice another way. */
  readonly speaker = input<Speaker | null>(null);
  /** Attribute `live`: "auto" talks for real where the site has a voice service, "on" always, else never. */
  readonly live = input<string>('');
  /**
   * Attribute `service-url`: where the voice service is, for a host whose page does not come from
   * the service's own site (the myCSS app). Without it: the page's own site.
   */
  readonly serviceUrl = input<string>('', { alias: 'service-url' });
  /**
   * Attributes `reveal-orb-at` and `reveal-edges-at`, for a host that uncovers the element bit
   * by bit (the mockups do, with white that spreads from the point that was pressed): the
   * moment, on the page's clock (`performance.now()`), from which the orb's upper place can
   * be seen, and from which the bars at the top and bottom can. The orb and the greeting,
   * and the logo and the buttons, start then and not before.
   */
  readonly revealOrbAt = input<string | number>('', { alias: 'reveal-orb-at' });
  readonly revealEdgesAt = input<string | number>('', { alias: 'reveal-edges-at' });
  readonly closed = output<void>({ alias: 'voicebot-close' });
  readonly localePicked = output<Locale>({ alias: 'voicebot-locale' });
  readonly muteChanged = output<boolean>({ alias: 'voicebot-mute' });
  readonly turned = output<Turn>({ alias: 'voicebot-turn' });

  protected readonly locales = LOCALES;
  /** Follows the `locale` attribute, and changes at once when a language is picked here. */
  protected readonly current = linkedSignal(() => toLocale(this.locale()));
  protected readonly text = computed(() => TEXTS[this.current()]);
  protected readonly showLanguages = computed(() => !isOff(this.languageSwitch()));
  /** When the element appeared, on the page's clock. */
  private readonly bornAt = performance.now();
  /** Milliseconds from then until the host has uncovered the orb's place, and the bars. */
  protected readonly orbDelayMs = computed(() =>
    millisecondsUntil(this.revealOrbAt(), this.bornAt),
  );
  protected readonly edgesDelay = computed(
    () => `${millisecondsUntil(this.revealEdgesAt(), this.bornAt)}ms`,
  );
  protected readonly muted = signal(false);
  /** The orb is lively without a voice to follow: during an example story, an answer without a recording, and while the answer is fetched. */
  protected readonly speaking = signal(false);
  /** The line being said, with its figures. */
  private readonly act = signal<Act | null>(null);
  /** The figure the line is at, by name; `null` before its first one. */
  private readonly mark = signal<string | null>(null);
  /** The figure that stays while nothing is said: the last one of the answer before. */
  private readonly held = signal<OrbFigure | null>(null);
  /** The step of the example story being played: a cue, `null` for the orb, `undefined` when none plays. */
  private readonly storyCue = signal<OrbFigureSpec | null | undefined>(undefined);
  /**
   * The figure for the orb: from the example story if one plays, else from the host's
   * `figure` cue, else the one the spoken line is at, else the one that stayed.
   */
  protected readonly shown = computed<OrbFigure | null>(() => {
    if (this.isLive()) return this.liveFigure();
    const step = this.storyCue();
    if (step !== undefined) return step ? buildFigure(step) : null;
    const cue = this.figure();
    if (cue === null || cue === undefined || cue === '') {
      const act = this.act();
      const mark = this.mark();
      return act && mark ? this.shape(act, mark, this.current()) : this.held();
    }
    const figure = figureFromCue(cue);
    if (!figure) console.warn('css-voicebot: this figure cue cannot be shown and was ignored.');
    return figure;
  });
  /** A figure is larger than the orb: the captions make room for it. */
  protected readonly figured = computed(() => this.shown() !== null);

  /** The words of the line being said, for those who cannot see the captions pass. */
  protected readonly line = computed(() => this.act()?.line ?? WELCOME);
  /** The language of the words on the screen: of the line being said, else of the answer that stays. */
  protected readonly captionLang = computed(
    () => this.act()?.line.lang ?? this.answer()?.lang ?? WELCOME.lang,
  );
  protected readonly greeted = signal(false);
  /**
   * True while the assistant is answering: from just before its first word until its last
   * caption has gone, and for as long as an answer stays on the screen. The orb rests in
   * the middle of the screen and is higher up for this time, to make room for the captions.
   */
  protected readonly answering = signal(false);
  /**
   * True from the start until the greeting begins: the orb forms where it will be while she
   * greets, in its upper place, so it does not have to move for her first words. Without a
   * greeting to come (see `ngOnInit`) the orb forms in the middle.
   */
  private readonly greetingAhead = signal(true);
  private greetingWait?: ReturnType<typeof setTimeout>;
  /**
   * The orb is in its upper place: for an answer, for the greeting that is about to come, and
   * while the first questions are offered, which take the captions' place below it. So the
   * orb stays where it was for the greeting and does not come down in between.
   */
  protected readonly raised = computed(
    () => this.answering() || this.greetingAhead() || this.invites(),
  );
  /** The words being said right now, as a list of none or one so the template can swap them. */
  private readonly cue = signal<Cue | null>(null);
  /** The question that stays below the figure once it has been asked. */
  private readonly asked = signal<string>('');
  protected readonly captions = computed(() => {
    if (this.isLive()) return this.liveCaptions();
    const cue = this.cue() ?? (this.asked() ? { at: -1, text: this.asked() } : null);
    return cue ? [cue] : [];
  });
  /** Answers to press for a question of the assistant's. */
  protected readonly chips = signal<{ question: string; options: string[] } | null>(null);
  /** What the amounts on the screen assume, where the customer has not said it. */
  protected readonly note = signal('');
  /** The sources of the answer that was said last, by name. */
  private readonly named = signal<readonly string[]>([]);
  /** Where the answer on the screen comes from: each source by name, with its page to open. */
  protected readonly sources = computed<ShownSource[]>(() =>
    this.isLive()
      ? sourcesOf(this.session.visibleCards())
      : this.named().map((name) => {
          const url = SOURCE_LINKS[name];
          return url ? { name, url } : { name };
        }),
  );
  /** The word before them: live, the one the service sends in the language of the conversation. */
  protected readonly sourceWord = computed(
    () =>
      (this.isLive() && sourcesWord(this.session.visibleCards())) || SAID[this.current()].source,
  );
  /**
   * Live: CSS's contact options are up. Cassie never says a phone number: after a handover she
   * says where to look, and once she has finished speaking this sheet offers the same entries
   * as the myCSS help panel, each a link that calls.
   */
  protected readonly contactOpen = signal(false);
  protected readonly contact = computed(() => CONTACT[this.current()]);
  /** The cards the sheet came up for already: closed, it does not come back for them. */
  private readonly contactSeen = new WeakSet<object>();
  /** The whole answer in words, announced to screen readers. */
  protected readonly answer = signal<{ text: string; lang: string; again?: boolean } | null>(null);
  /** Where the words are shown: the focus goes here when the button that had it is taken away. */
  private readonly words = viewChild<ElementRef<HTMLElement>>('words');

  private voice: Voice | undefined;
  /** The figures of the line that are laid out already, by name and language. */
  private laidOut = new Map<string, OrbFigure | null>();
  /** For the orb: how loud the voice is at this moment (live: the answer's voice, else the microphone). */
  protected readonly loudness = (): number =>
    this.isLive() ? this.session.getAudioLevel() : (this.voice?.level() ?? 0);

  /** The live conversation with the voice service (see `live`). */
  private readonly session = inject(VoiceSessionService);
  /** True once the element talks for real. */
  protected readonly isLive = signal(false);
  /** Live: called off when the element goes, so a late answer of the check starts nothing. */
  private readonly probing = new AbortController();
  /** Live: the browser wants a press before the microphone and sound may start. */
  protected readonly needsTap = signal(false);
  /** Live: the customer has asked something in this conversation, by voice or by a press. */
  private readonly conversed = signal(false);
  /** Live: the microphone hears the customer right now. The mute button shows it. */
  protected readonly hearing = computed(
    () => this.isLive() && !this.muted() && this.session.isUserSpeaking(),
  );
  /**
   * Live: it is the customer's turn for the first time. The greeting is over, nothing has been
   * asked and nothing is on the screen: a few first questions can be pressed, and the pressed
   * one is asked. No line of text with them. Gone for good with the first question.
   */
  protected readonly invites = computed(
    () =>
      this.isLive() &&
      !this.needsTap() &&
      !this.conversed() &&
      this.session.started() &&
      this.session.connected() &&
      this.session.introPhase() === 'docked' &&
      this.session.orbState() === 'idle' &&
      !this.session.lastError() &&
      !this.session.notice() &&
      this.liveFigure() === null &&
      this.liveCaptions().length === 0,
  );
  /**
   * Live: the pictures of the answer, in the order they are shown while it is said. (The
   * service sends an answer's cards more than once: the same pictures are the same list.)
   */
  private readonly liveFigures = computed<OrbFigureSpec[]>(
    () => figureSequence(figuresForCards(this.session.visibleCards())),
    { equal: (a, b) => JSON.stringify(a) === JSON.stringify(b) },
  );
  /** Live: which of the answer's pictures is on. */
  private readonly liveStep = signal(0);
  /** Live: how long the picture that is on has been on, in speaking time (see `tickFigures`). */
  private liveClock: FigureClock = { step: 0, shown: 0, of: '' };
  /** Live: the first of the pictures being shown; another first one is another answer. */
  private liveFirst = '';
  /** Live: Cassie has begun to say the answer these pictures belong to. */
  private readonly liveSpoken = signal(false);
  /** Live: the answer has been said. A picture that only went with the words is gone. */
  private readonly liveSettled = signal(false);
  /** Live: the figure for the pictures of the answer, `null` for the orb. */
  private readonly liveFigure = computed<OrbFigure | null>(() => {
    const figures = this.liveFigures();
    const spec = this.liveSettled()
      ? figureAfterwards(figures)
      : figures[Math.min(this.liveStep(), figures.length - 1)];
    return spec ? figureFromCue(spec) : null;
  });
  /** Live: which word of the service's greeting is being said; -1 before its first. */
  private readonly introWord = signal(-1);
  /**
   * Live: the assistant's words being said right now, at most three. Never what the customer
   * said, and never a word about the connection or the microphone (see `notice`).
   */
  private readonly liveCaptions = computed<Cue[]>(() => {
    const spoken = spokenCaption(
      this.session.captionState(),
      this.session.orbState() === 'speaking',
    );
    if (spoken) return [spoken];
    // Her greeting, once its sound has started.
    if (this.session.introPhase() === 'centered' && this.session.introAudioMs() !== null) {
      const words = this.session.introText().split(/\s+/).filter(Boolean);
      const said = Math.min(this.introWord(), words.length - 1);
      if (said >= 0) {
        // As with an answer: three words at a time, each as it is said.
        const chunk = Math.floor(said / LIVE_CAPTION_WORDS);
        const start = chunk * LIVE_CAPTION_WORDS;
        return [{ at: 1e6 + chunk, text: words.slice(start, said + 1).join(' ') }];
      }
    }
    return [];
  });
  /**
   * Live: a word from the screen that is not Cassie's speech: no connection, no microphone,
   * the service's short line (not understood, busy, a new conversation), or something went wrong. It is shown lower than the captions, below the orb in its
   * resting place, and the orb stays where it is. Not while Cassie is speaking: her words
   * come first.
   */
  protected readonly notice = computed<string>(() => {
    if (!this.isLive() || this.liveCaptions().length) return '';
    // Nor while the orb moves up for her greeting: it would show for a moment and go again.
    if (this.session.introPhase() === 'centered') return '';
    // A short line of the service's (not understood, busy, a new conversation); while the link is down
    // only "busy" and "not available" stay, the rest gives way to "reconnecting".
    const told = this.session.notice();
    const lasting = told?.code === 'busy' || told?.code === 'engine_unavailable';
    if (told && (this.session.connected() || lasting)) {
      const texts = this.text();
      const own: Record<string, string> = {
        stt_failed: texts.notHeard,
        busy: texts.busy,
        engine_unavailable: texts.unavailable,
        restarted: texts.restarted,
        too_long: texts.tooLong,
      };
      return told.text ?? own[told.code] ?? texts.failed;
    }
    if (this.session.started() && !this.session.connected()) return this.text().offline;
    // The service's own error texts are long and in German: the screen says it short.
    if (this.session.lastError()) {
      const noMic = this.session.started() && !this.session.micAvailable();
      return noMic ? this.text().noMic : this.text().failed;
    }
    return '';
  });

  private readonly genui = new GenUi(toLocale(this.locale()));
  /** Counts the questions, so that an answer that comes late is not shown over a newer one. */
  private question = 0;
  private fetching: AbortController | undefined;
  private timer: ReturnType<typeof setTimeout> | undefined;
  private ahead: ReturnType<typeof setTimeout> | undefined;
  private frame = 0;

  constructor() {
    inject(DestroyRef).onDestroy(() => {
      clearTimeout(this.greetingWait);
      // An answer still on its way is not shown once the element has gone.
      ++this.question;
      this.probing.abort();
      if (this.isLive()) this.session.stopSession();
      this.silence();
    });
    // The host page calls these on the element itself: document.querySelector('css-voicebot').ask('…').
    const host = inject<ElementRef<HTMLElement>>(ElementRef).nativeElement as HTMLElement & {
      ask?: Voicebot['ask'];
      speak?: Voicebot['speak'];
      reset?: Voicebot['reset'];
    };
    host.ask = (said, options) => this.ask(said, options);
    host.speak = (voice) => this.speak(voice);
    host.reset = () => this.reset();

    afterNextRender(() => {
      void this.liveOrWelcome();
    });

    // Live: the orb and the figures follow the conversation with the voice service.
    effect(() => {
      if (!this.isLive()) return;
      const state = this.session.orbState();
      // Thinking: the orb stirs by itself. Speaking and listening: it follows the sound.
      this.speaking.set(state === 'thinking');
      // The orb rises to make room whenever Cassie's words or a figure are shown below it.
      // Before the greeting it rises first: the greeting is announced a moment before it is said.
      // For a word that is not hers (the press that starts her, no microphone, no connection)
      // it stays in the middle: that word is shown lower down. The first questions keep it
      // up too (see `raised`).
      this.answering.set(
        state === 'speaking' ||
          this.session.introPhase() === 'centered' ||
          this.liveFigure() !== null ||
          this.liveCaptions().length > 0,
      );
      this.muted.set(this.session.muted());
    });
    // Live: an answer's pictures come one after the other while it is said. Another first
    // picture is another answer and starts from the beginning; pictures that are added to an
    // answer (they come with its sentences) are shown in their turn.
    effect(() => {
      const [first] = this.liveFigures();
      const key = first ? JSON.stringify(first) : '';
      if (key === this.liveFirst) return;
      this.liveFirst = key;
      this.liveClock = { step: 0, shown: 0, of: '' };
      this.liveStep.set(0);
      this.liveSpoken.set(false);
      this.liveSettled.set(false);
    });
    effect((onCleanup) => {
      if (!this.isLive() || !this.liveFigures().length) return;
      const state = this.session.orbState();
      if (state === 'speaking') {
        this.liveSpoken.set(true);
        this.liveSettled.set(false);
      } else if (state !== 'thinking' && untracked(this.liveSpoken)) {
        // Thinking after she spoke: the next sentence is on its way, the answer is not over.
        // Else it is, once she has been silent for longer than a breath.
        const timer = setTimeout(() => this.liveSettled.set(true), LIVE_SETTLE_MS);
        onCleanup(() => clearTimeout(timer));
      }
    });
    effect((onCleanup) => {
      const figures = this.liveFigures();
      if (!this.isLive() || figures.length < 2 || this.session.orbState() !== 'speaking') return;
      // Only her speaking time counts: a breath, or an answer cut off, moves nothing on.
      let before = performance.now();
      const timer = setInterval(() => {
        const now = performance.now();
        this.liveClock = tickFigures(this.liveClock, figures, now - before, LIVE_FIGURE_MS);
        before = now;
        this.liveStep.set(this.liveClock.step);
      }, LIVE_TICK_MS);
      onCleanup(() => clearInterval(timer));
    });
    // Live: a handover (not 144) or a pointer to the screen opens CSS's contact options, once
    // she has said her last word of the turn and is silent. A caller who speaks first keeps it shut.
    effect((onCleanup) => {
      if (!this.isLive()) return;
      const fresh = contactCards(this.session.visibleCards()).filter(
        (card) => !this.contactSeen.has(card),
      );
      // Not over a lost connection: that turn is gone, and the notice says so.
      if (!fresh.length || this.session.orbState() !== 'idle' || this.session.notice()) return;
      const timer = setTimeout(() => {
        for (const card of fresh) this.contactSeen.add(card);
        this.contactOpen.set(true);
      }, CONTACT_AFTER_MS);
      onCleanup(() => clearTimeout(timer));
    });
    // Live: the caller speaks again, or the next answer is on its way: the sheet makes room for it,
    // and a handover the caller talked over does not open it afterwards.
    effect(() => {
      const state = this.session.orbState();
      if (state === 'listening' || state === 'thinking') {
        untracked(() => {
          this.contactOpen.set(false);
          if (state === 'listening') this.forgetContact();
        });
      }
    });
    // Live: the greeting waits for the orb to be in its upper place. Formed up there, the orb
    // has no way to go; from the middle it moves up first. The service reads this the moment
    // it announces the greeting, so it is right however late the greeting comes.
    effect(() => {
      this.session.introLeadMs = this.raised() ? 0 : RISE_SECONDS * 1000;
    });
    // Live: the wait for the greeting is over once it begins, and also when it cannot come
    // yet (a press is needed, something failed) or the customer was faster. A microphone
    // that cannot be used does not count: she greets all the same.
    effect(() => {
      if (!this.isLive() || !this.greetingAhead()) return;
      const state = this.session.orbState();
      if (
        this.needsTap() ||
        (this.session.lastError() && this.session.micAvailable()) ||
        this.session.introPhase() !== 'idle' ||
        state === 'thinking' ||
        state === 'speaking'
      ) {
        this.greetingAhead.set(false);
      }
    });
    // Live: once something was understood or is being answered, the first questions are not offered again.
    effect(() => {
      if (!this.isLive()) return;
      if (this.session.captionState().role !== 'empty' || this.session.isThinking()) {
        this.conversed.set(true);
      }
    });
    // Live: the captions of the service's greeting are paced by its sound, frame by frame.
    effect((onCleanup) => {
      if (!this.isLive() || this.session.introPhase() !== 'centered') return;
      const ms = this.session.introAudioMs();
      if (ms === null) return;
      const times = untracked(this.session.introWordTimes);
      const began = performance.now();
      let frame = 0;
      // Only the step to the next word changes the screen, not every frame.
      const tick = () => {
        this.introWord.set(wordAt(times, performance.now() - began));
        frame = requestAnimationFrame(tick);
      };
      tick();
      onCleanup(() => {
        cancelAnimationFrame(frame);
        // The next greeting starts before its first word.
        this.introWord.set(-1);
      });
    });

    // The assistant answers in the language of the screen unless the question tells another.
    effect(() => this.genui.use(this.current()));

    // Plays the example story named by `demo`, in the current language, over and over.
    effect((onCleanup) => {
      const steps = exampleStory((this.demo() ?? '').trim(), this.current());
      if (!steps || this.isLive()) return;
      let timer: ReturnType<typeof setTimeout>;
      let at = -1;
      const next = () => {
        at = (at + 1) % (steps.length + 1);
        const step = steps[at]; // one past the last step is the pause as the plain orb
        this.storyCue.set(step ? step.cue : null);
        this.speaking.set(!!step);
        timer = setTimeout(next, step ? step.seconds * 1000 : STORY_PAUSE_MS);
      };
      this.storyCue.set(null);
      timer = setTimeout(next, STORY_PAUSE_MS);
      onCleanup(() => {
        clearTimeout(timer);
        this.storyCue.set(undefined);
        this.speaking.set(false);
      });
    });
  }

  ngOnInit(): void {
    this.greetingAhead.set(this.expectsGreeting());
  }

  /** Is there a greeting to come, for which the orb forms higher up? */
  private expectsGreeting(): boolean {
    const mode = (this.live() ?? '').trim().toLowerCase();
    const wantsLive = mode === 'on' || mode === 'auto';
    const pressed = (navigator as Navigator & { userActivation?: { hasBeenActive: boolean } })
      .userActivation?.hasBeenActive;
    const welcomes = !isOff(this.welcome()) && !(this.demo() ?? '').trim();
    // On a page that was opened directly, a press has to come first, for the microphone and
    // for any sound: the orb waits in the middle.
    return pressed === false ? false : wantsLive || welcomes;
  }

  /**
   * Live where the site has a voice service and `live` asks for it, else the recorded
   * welcome after its usual pause.
   */
  private async liveOrWelcome(): Promise<void> {
    const mode = (this.live() ?? '').trim().toLowerCase();
    const began = this.bornAt;
    // A host may set its attributes a moment after the element appeared: they are known now.
    this.greetingAhead.set(this.expectsGreeting());
    // The orb starts to form once the host has uncovered its place; she greets soon after.
    // (Read when it is needed: a host may name the moment a little after the element appeared.)
    const greetsAt = () => untracked(this.orbDelayMs) + GREETS_AT_MS;
    // No greeting after all: the orb is not left waiting in its upper place.
    this.greetingWait = setTimeout(
      () => this.greetingAhead.set(false),
      MOST_REVEAL_MS + GREETS_AT_MS + GREETING_WAIT_MS,
    );
    // Closing, a reset or a question while the check runs: this opening is over.
    const opening = this.question;
    const service = serviceAddress(this.serviceUrl(), location);
    if (
      mode === 'on' ||
      (mode === 'auto' && (await hasVoiceService(service.health, this.probing.signal)))
    ) {
      if (opening !== this.question || this.probing.signal.aborted) return;
      this.session.serviceUrl = this.serviceUrl();
      // As with the recorded welcome: the orb forms, and only then Cassie greets.
      this.session.introNotBefore = began + greetsAt();
      this.goLive();
      return;
    }
    if (this.probing.signal.aborted) return;
    // No voice service and no welcome either: nothing to wait for in the upper place.
    if (isOff(this.welcome()) || this.question > 0) this.greetingAhead.set(false);
    const wait = Math.max(0, greetsAt() - (performance.now() - began));
    this.timer = setTimeout(() => {
      // A host that asked or spoke first is not talked over by the welcome.
      if (isOff(this.welcome()) || this.question > 0) {
        this.greetingAhead.set(false);
        return;
      }
      // The words are there to be read from now on, also where no sound can be made.
      this.greeted.set(true);
      this.perform({
        line: WELCOME,
        sound: welcomeSound,
        figure: welcomeFigure,
        names: WELCOME_FIGURES,
      });
    }, wait);
  }

  /** Talks for real from now on: microphone and voice service (see `live`). */
  private goLive(): void {
    this.silence();
    this.settle();
    this.isLive.set(true);
    this.conversed.set(false);
    this.greeted.set(true);
    // Browsers let a page use sound only after a press on it. Opening the element was one
    // where a host opened it from a button; a page opened directly asks for a press first.
    const pressed = (navigator as Navigator & { userActivation?: { hasBeenActive: boolean } })
      .userActivation?.hasBeenActive;
    if (pressed === false || !this.session.canStartWithoutTap()) {
      this.needsTap.set(true);
      return;
    }
    void this.session.startSession();
  }

  /**
   * Live: a press on the screen, but not on one of its buttons, starts the conversation or
   * cuts the answer off. (The stage lets presses through to the screen below it.)
   */
  protected tapStage(event: Event): void {
    if (!this.isLive()) return;
    // A press on a button is that control's own; so is one on the line of sources, where a
    // finger that just misses a small link must not cut the answer off.
    if (
      event
        .composedPath()
        .some(
          (node) =>
            node instanceof HTMLButtonElement ||
            node instanceof HTMLAnchorElement ||
            (node instanceof HTMLElement && node.classList.contains('sources')),
        )
    ) {
      return;
    }
    if (this.needsTap()) {
      this.startLive();
      return;
    }
    if (this.session.started() && !this.session.micAvailable()) {
      // The microphone was refused or failed: a tap asks for it again.
      void this.session.toggleMute();
      return;
    }
    this.forgetContact();
    this.session.interruptByTap();
  }

  /** Live: the start button, or a press on the screen while it is offered. */
  protected startLive(): void {
    if (!this.needsTap()) return;
    this.needsTap.set(false);
    void this.session.startSession();
  }

  /**
   * Takes what the customer said, as text from speech recognition. The assistant answers:
   * it says a sentence, asks for a number that is missing, and the orb shows the case.
   * Resolves with the turn once it has been said, or with `null` if another question or
   * the close button came first.
   */
  async ask(said: string, options: AskOptions = {}): Promise<Turn | null> {
    const text = String(said ?? '')
      .trim()
      .slice(0, MOST_SAID);
    if (!text) return null;
    if (this.isLive()) {
      // Live, the voice service answers: the question goes to it as if it had been said.
      this.session.sendTypedMessage(text);
      return null;
    }
    this.silence();
    const mine = ++this.question;
    // The question before and the answers offered for it no longer apply.
    this.chips.set(null);
    this.asked.set('');
    let turn = this.genui.fromReply(text);
    if (!turn) {
      const request = this.genui.request(text);
      const recorded = options.recorded;
      const url = this.assistantUrl().trim();
      const source: Assistant | null = recorded
        ? { answer: async () => recorded.answer, panel: async () => recorded.panel }
        : (this.assistant() ?? (url ? httpAssistant(url) : null));
      if (!source) {
        turn = this.genui.failed(request);
      } else {
        const off = new AbortController();
        this.fetching = off;
        // The orb stirs while the answer is on its way.
        this.speaking.set(true);
        try {
          // The two answers are asked for at the same time. Without a panel the answer is still said.
          const [answer, panel] = await Promise.all([
            source.answer(request, off.signal),
            source.panel(request, off.signal).catch(() => ''),
          ]);
          if (mine !== this.question) return null;
          turn = this.genui.fromModel(request, answer, panel);
        } catch {
          // The panel is not waited for once the answer has failed.
          off.abort();
          if (mine !== this.question) return null;
          turn = this.genui.failed(request);
        }
        if (this.fetching === off) this.fetching = undefined;
        this.speaking.set(false);
      }
    }
    this.turned.emit(turn);
    // A listener may have called the turn off, with reset() or a new question.
    if (mine !== this.question) return null;
    let spoken: Spoken | null = null;
    const words = [turn.say, turn.question].filter(Boolean).join(' ');
    const voiceUrl = this.voiceUrl().trim();
    const speaker = this.speaker() ?? (voiceUrl ? httpSpeaker(voiceUrl) : null);
    if (!options.voice && speaker && words) {
      const off = new AbortController();
      this.fetching = off;
      // The orb stirs on until the voice is there.
      this.speaking.set(true);
      spoken = await this.voiced(speaker, words, turn.lang, off);
      if (mine !== this.question) return null;
      if (this.fetching === off) this.fetching = undefined;
      this.speaking.set(false);
    }
    await this.present(turn, options.voice, spoken);
    return mine === this.question ? turn : null;
  }

  /** Says a recorded line that answers nothing, such as an introduction. The orb returns when it is over. */
  speak(voice: RecordedVoice): Promise<void> {
    this.silence();
    ++this.question;
    this.settle();
    this.announce(voice.line.text, voice.line.lang);
    return new Promise((done) =>
      this.perform({
        line: voice.line,
        sound: voice.sound,
        figure: () => null,
        names: [],
        done: () => done(),
      }),
    );
  }

  /** Forgets the conversation and returns to the orb. */
  reset(): void {
    this.contactOpen.set(false);
    this.silence();
    this.greetingAhead.set(false);
    ++this.question;
    if (this.isLive() && this.session.started()) this.session.resetConversation();
    this.genui.reset(this.current());
    this.settle();
  }

  /**
   * The voice for an answer, or `null` where there is none in time: the speaker failed,
   * took too long, was called off, or gave something that does not fit the answer.
   * Never fails and never waits for longer than VOICE_MS, whatever the speaker does.
   */
  private voiced(
    speaker: Speaker,
    text: string,
    lang: string,
    off: AbortController,
  ): Promise<Spoken | null> {
    return new Promise((resolve) => {
      const give = (spoken: Spoken | null) => {
        clearTimeout(late);
        off.signal.removeEventListener('abort', none);
        resolve(spoken);
      };
      const none = () => give(null);
      const late = setTimeout(() => {
        none();
        off.abort();
      }, VOICE_MS);
      off.signal.addEventListener('abort', none, { once: true });
      try {
        speaker
          .say(text, lang, off.signal)
          .then((spoken) => give(fitting(spoken, text, lang)), none);
      } catch {
        none();
      }
    });
  }

  /** Says a turn and shows its figures. Resolves when it has been said or was called off. */
  private present(turn: Turn, voice?: RecordedVoice, spoken?: Spoken | null): Promise<void> {
    const question = turn.question ?? '';
    const words = [turn.say, question].filter(Boolean).join(' ');
    const scene = turn.scene ?? [];
    const cues = new Map(scene.map((step) => [step.name, step.cue]));
    const steps = scene.filter((step) => !step.extra).map((step) => step.name);
    // Where the answer tells which sentence speaks of which figure, the figures follow that.
    // A step no sentence speaks of, such as a handover, comes up once the answer is said.
    const told = turn.marks?.filter((mark) => cues.has(mark.step)) ?? [];
    const anchors = told.length
      ? [
          ...told,
          ...steps
            .filter((step) => !told.some((mark) => mark.step === step))
            .map((step) => ({ step, at: turn.say.length })),
        ]
      : undefined;
    const line =
      voice?.line ??
      (spoken
        ? timedLine(spoken, steps, turn.say.split(/\s+/).filter(Boolean).length, anchors)
        : pacedLine(words, turn.lang, steps, turn.say.length, anchors));
    this.chips.set(null);
    this.note.set(turn.note ?? '');
    this.named.set(turn.sources ?? []);
    // Announced is what is said: the recording's words where a recording speaks.
    if (voice) this.announce(voice.line.text, voice.line.lang);
    else if (words) this.announce(words, turn.lang);
    else this.answer.set(null);
    return new Promise((done) =>
      this.perform({
        line,
        sound: voice?.sound ?? spoken?.sound,
        figure: (name) => cues.get(name) ?? null,
        names: [...cues.keys()],
        // The question stays to be read. After a recording it is the recording's last sentence.
        // Of the figures, a graph or an amount stays; a pictogram that only went with the words does not.
        stays: {
          caption: question && voice ? lastSentence(voice.line.text) : question,
          figure: (shown) => lastingStep(scene, shown),
        },
        keeps: turn.scene === null,
        done: (said) => {
          if (said) this.chips.set(turn.chips ?? null);
          done();
        },
      }),
    );
  }

  /** Says a line: the captions and the figures follow the voice, frame by frame, until it is over. */
  private perform(act: Act): void {
    this.laidOut = new Map();
    this.act.set(act);
    this.mark.set(null);
    this.asked.set('');
    if (!act.keeps) this.held.set(null);
    // Laying out a figure takes a moment. A line leaves time to do it ahead, one figure
    // at a time, so that none of them holds up the frame in which it is due.
    const names = [...act.names];
    const prepare = () => {
      const name = names.shift();
      if (!name) return;
      this.shape(act, name, this.current());
      this.ahead = setTimeout(prepare, 200);
    };
    this.ahead = setTimeout(prepare, act.sound ? 600 : 0);

    const over = act.line.seconds + CAPTION_LINGER_SECONDS;
    const follow = () => {
      const seconds = this.voice?.position() ?? Infinity;
      this.cue.set(cueAt(act.line, seconds));
      // An answer keeps its last figure once the voice has stopped.
      const name = markAt(act.line, act.stays ? Math.min(seconds, act.line.seconds) : seconds);
      if (name || !act.stays) this.mark.set(name);
      if (seconds <= over) {
        this.frame = requestAnimationFrame(follow);
        return;
      }
      // Said and read.
      this.speaking.set(false);
      if (act.stays) {
        this.held.set(this.lasting(act, act.line.seconds));
        this.asked.set(act.stays.caption);
      }
      this.act.set(null);
      this.mark.set(null);
      // A sound that is longer than it said it was ends with its line.
      this.voice?.stop();
      this.voice = undefined;
      // Back to listening, unless an answer stays to be looked at.
      this.answering.set(!!act.stays && (this.held() !== null || !!act.stays.caption));
      act.done?.(true);
    };
    let soundless = !act.sound;
    // Where the browser still holds the sound back, this waits for the first press or key.
    const options: SayOptions = {
      // The orb that is in its upper place already has no way to go. Asked when the line is
      // about to sound: the browser may hold it back for a long time, and the orb may have
      // gone back to the middle by then.
      lead: () => (untracked(this.raised) ? 0 : RISE_SECONDS),
      onSoon: () => {
        this.answering.set(true);
        this.greetingAhead.set(false);
      },
      onStart: () => {
        // Without a voice to follow, the orb is lively by itself.
        if (soundless) this.speaking.set(true);
        follow();
      },
    };
    // No recording, no audio output, or a sound the browser cannot read: the captions and figures run without it.
    const quietly = () => {
      soundless = true;
      return (this.voice = sayWithoutSound(options));
    };
    this.voice = act.sound
      ? (say(act.sound, { ...options, onFail: quietly }) ?? quietly())
      : quietly();
  }

  /** Calls off whatever is being said or fetched. What stayed on the screen from an earlier answer remains. */
  private silence(): void {
    clearTimeout(this.timer);
    clearTimeout(this.ahead);
    cancelAnimationFrame(this.frame);
    this.fetching?.abort();
    this.fetching = undefined;
    const act = this.act();
    if (act?.stays) this.held.set(this.lasting(act, this.voice?.position() ?? 0));
    this.voice?.stop();
    // With no voice left, the orb settles and the caption goes.
    this.voice = undefined;
    this.act.set(null);
    this.cue.set(null);
    this.mark.set(null);
    this.speaking.set(false);
    this.answering.set(this.held() !== null);
    act?.done?.(false);
  }

  /**
   * The figure that stays of an answer, `seconds` into its line: the last one that was up,
   * if it is worth looking at. Before the line's first figure, what was there stays.
   */
  private lasting(act: Act, seconds: number): OrbFigure | null {
    const shown = (act.line.marks ?? [])
      .filter((mark) => mark.at <= seconds)
      .map((mark) => mark.figure);
    if (!shown.length || !act.stays?.figure) return untracked(this.shown);
    const name = act.stays.figure(shown);
    return name ? this.shape(act, name, this.current()) : null;
  }

  /** Clears what stayed on the screen: the orb is the orb again. */
  private settle(): void {
    this.held.set(null);
    this.asked.set('');
    this.chips.set(null);
    this.note.set('');
    this.named.set([]);
    this.answer.set(null);
    this.answering.set(false);
  }

  /** The figure of the line with this name, laid out once per language. */
  private shape(act: Act, name: string, locale: Locale): OrbFigure | null {
    const key = `${locale} ${name}`;
    let figure = this.laidOut.get(key);
    if (figure === undefined) {
      const spec = act.figure(name, locale);
      // Checked like a cue from outside: its texts are cut to what fits.
      figure = spec ? figureFromCue(spec) : null;
      this.laidOut.set(key, figure);
    }
    return figure;
  }

  /** Live: a first question was pressed. It is asked as if it had been said. */
  protected pickStarter(option: string): void {
    this.words()?.nativeElement.focus({ preventScroll: true });
    this.conversed.set(true);
    void this.ask(option);
  }

  /** A chip was pressed: it answers the assistant's question as if it had been said. */
  protected pickChip(option: string): void {
    const chips = this.chips();
    if (!chips) return;
    // The pressed button goes away with the others: the focus stays where the answer will be.
    this.words()?.nativeElement.focus({ preventScroll: true });
    void this.ask(`${chips.question} → ${option}`);
  }

  /**
   * Gives the words of an answer to screen readers. The same words twice in a row are
   * told apart by a space at the end, or the second time would not be announced.
   */
  private announce(text: string, lang: string): void {
    const before = this.answer();
    this.answer.set({ text, lang, again: before?.text === text && !before.again });
  }

  /** The close button: the voice falls silent at once, then the host decides what closing means. */
  /** The handover on the screen now does not open CSS's contact options (the caller cut it off). */
  private forgetContact(): void {
    for (const card of contactCards(this.session.visibleCards())) this.contactSeen.add(card);
  }

  /** Closes CSS's contact options. The press is the sheet's own: it does not cut Cassie off. */
  protected closeContact(event?: Event): void {
    event?.stopPropagation();
    this.contactOpen.set(false);
  }

  protected close(): void {
    this.contactOpen.set(false);
    if (this.isLive()) {
      this.session.stopSession();
      // A host that keeps the element: a tap starts a new conversation.
      this.needsTap.set(true);
      this.conversed.set(false);
    }
    this.reset();
    this.closed.emit();
  }

  protected pickLocale(value: Locale): void {
    this.current.set(value);
    this.localePicked.emit(value);
  }

  protected toggleMute(): void {
    if (this.isLive()) {
      // The effect above shows the microphone's state once it has changed.
      void this.session.toggleMute();
      return;
    }
    this.muted.update((value) => !value);
    this.muteChanged.emit(this.muted());
  }
}

/** The last sentence of a text. */
function lastSentence(text: string): string {
  const sentences = text.match(/[^.!?]+[.!?]+/g) ?? [text];
  return sentences[sentences.length - 1].trim();
}

/** Whether the voice service (the Java backend, src/voicebot-api) that the live element talks to answers. */
async function hasVoiceService(address: string, gone: AbortSignal): Promise<boolean> {
  const off = new AbortController();
  const late = setTimeout(() => off.abort(), LIVE_PROBE_MS);
  gone.addEventListener('abort', () => off.abort(), { once: true });
  try {
    const response = await fetch(address, { signal: off.signal, cache: 'no-store' });
    if (!response.ok) return false;
    const health = (await response.json()) as { status?: string };
    return health.status === 'ok';
  } catch {
    return false;
  } finally {
    clearTimeout(late);
  }
}
