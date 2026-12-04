import {
  ChangeDetectionStrategy,
  Component,
  DestroyRef,
  ViewEncapsulation,
  afterNextRender,
  computed,
  effect,
  inject,
  input,
  linkedSignal,
  output,
  signal,
} from '@angular/core';

import {
  type OrbFigure,
  type OrbFigureSpec,
  buildFigure,
  exampleStory,
  figureFromCue,
} from './orb/figures';
import { VoicebotOrb } from './orb/orb';
import { type Cue, cueAt, markAt, CAPTION_LINGER_SECONDS } from './speech/spoken-line';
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
}

/** Intro timing, in step with the CSS animations in voicebot.css. */
const ORB_DELAY_MS = 350;
/** The assistant greets as the orb's last dots fall into place. */
const GREETS_AT_MS = 1500;
/** Seconds the orb has to get to its upper place before the first word (see orb.ts). */
const RISE_SECONDS = 0.6;
/** An example story waits this long as the plain orb before it starts again. */
const STORY_PAUSE_MS = 2400;

const TEXTS: Record<Locale, Texts> = {
  en: {
    orb: 'Cassie, the CSS AI assistant',
    close: 'Close assistant',
    mute: 'Mute microphone',
  },
  de: {
    orb: 'Cassie, die KI-Assistentin der CSS',
    close: 'Assistent schliessen',
    mute: 'Mikrofon stummschalten',
  },
  fr: {
    orb: 'Cassie, l’assistante IA de la CSS',
    close: 'Fermer l’assistant',
    mute: 'Couper le micro',
  },
  it: {
    orb: 'Cassie, l’assistente IA della CSS',
    close: 'Chiudi l’assistente',
    mute: 'Disattiva il microfono',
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
 * Design prototype: no microphone, no network and no storage are used. The mute
 * button only changes its own look.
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
 * The orb can turn into a figure that shows what is being said: a pictogram, an amount,
 * a few bars, a line or a ring (see orb/figures). During the welcome the recording says
 * which figure is due when. A host sets the `figure` property to a cue, a small JSON
 * object such as `{ "kind": "amount", "text": "CHF 300", "icon": "health" }`, and to
 * `null` for the orb. The `demo` attribute plays one of the built-in example stories.
 *
 * Attributes: `locale` (de | fr | it | en), `language-switch` (on | off), `welcome`
 * (on | off), `figure` (a cue as JSON text; as a property also an object) and `demo`
 * (name of an example story).
 * Events: `voicebot-close` when the close button is pressed, `voicebot-locale`
 * (detail: the new locale) when the visitor picks a language, and `voicebot-mute`
 * (detail: true when muted) when the mute button is pressed.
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
export class Voicebot {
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
  readonly closed = output<void>({ alias: 'voicebot-close' });
  readonly localePicked = output<Locale>({ alias: 'voicebot-locale' });
  readonly muteChanged = output<boolean>({ alias: 'voicebot-mute' });

  protected readonly locales = LOCALES;
  /** Follows the `locale` attribute, and changes at once when a language is picked here. */
  protected readonly current = linkedSignal(() => toLocale(this.locale()));
  protected readonly text = computed(() => TEXTS[this.current()]);
  protected readonly showLanguages = computed(() => !isOff(this.languageSwitch()));
  protected readonly orbDelayMs = ORB_DELAY_MS;
  protected readonly muted = signal(false);
  /** An example story has no voice: the orb is lively while one of its figures is up. */
  protected readonly speaking = signal(false);
  /** The figure the welcome is at, by name; `null` for the orb. */
  private readonly mark = signal<string | null>(null);
  /** The step of the example story being played: a cue, `null` for the orb, `undefined` when none plays. */
  private readonly storyCue = signal<OrbFigureSpec | null | undefined>(undefined);
  /**
   * The figure for the orb: from the example story if one plays, else from the host's
   * `figure` cue, else the one the welcome is at.
   */
  protected readonly shown = computed<OrbFigure | null>(() => {
    const step = this.storyCue();
    if (step !== undefined) return step ? buildFigure(step) : null;
    const cue = this.figure();
    if (cue === null || cue === undefined || cue === '') {
      return this.welcomeShape(this.mark(), this.current());
    }
    const figure = figureFromCue(cue);
    if (!figure) console.warn('css-voicebot: this figure cue cannot be shown and was ignored.');
    return figure;
  });
  /** A figure is larger than the orb: the captions make room for it. */
  protected readonly figured = computed(() => this.shown() !== null);

  /** What the assistant says, and whether the moment to say it has come. */
  protected readonly line = WELCOME;
  protected readonly greeted = signal(false);
  /**
   * True while the assistant is answering: from just before its first word until its last
   * caption has gone. The orb rests in the middle of the screen and is higher up for this
   * time, to make room for the captions.
   */
  protected readonly answering = signal(false);
  /** The words being said right now, as a list of none or one so the template can swap them. */
  private readonly cue = signal<Cue | null>(null);
  protected readonly captions = computed(() => {
    const cue = this.cue();
    return cue ? [cue] : [];
  });
  private voice: Voice | undefined;
  /** The figures of the welcome that are laid out already, by name and language. */
  private readonly laidOut = new Map<string, OrbFigure | null>();
  /** For the orb: how loud the voice is at this moment. */
  protected readonly loudness = (): number => this.voice?.level() ?? 0;

  /** Calls the greeting off, whether it is still to come or already sounding. */
  private silence: () => void = () => {};

  constructor() {
    let timer: ReturnType<typeof setTimeout> | undefined;
    let ahead: ReturnType<typeof setTimeout> | undefined;
    let frame = 0;
    this.silence = () => {
      clearTimeout(timer);
      clearTimeout(ahead);
      cancelAnimationFrame(frame);
      this.voice?.stop();
      // With no voice left, the orb settles and the caption goes.
      this.voice = undefined;
      this.cue.set(null);
      this.mark.set(null);
      this.answering.set(false);
    };
    inject(DestroyRef).onDestroy(() => this.silence());
    afterNextRender(() => {
      timer = setTimeout(() => {
        if (isOff(this.welcome())) return;
        /** Keeps the caption and the figure in step with the voice, frame by frame, until the line is over. */
        const follow = () => {
          const seconds = this.voice?.position() ?? Infinity;
          this.cue.set(cueAt(this.line, seconds));
          this.mark.set(markAt(this.line, seconds));
          if (seconds <= this.line.seconds + CAPTION_LINGER_SECONDS) {
            frame = requestAnimationFrame(follow);
          } else {
            // Said and read: back to listening.
            this.answering.set(false);
          }
        };
        // The words are there to be read from now on, also where no sound can be made.
        this.greeted.set(true);
        // Laying out a figure takes a moment. The greeting leaves time to do it ahead, one
        // figure at a time, so that none of them holds up the frame in which it is due.
        const names = [...WELCOME_FIGURES];
        const prepare = () => {
          const name = names.shift();
          if (!name) return;
          this.welcomeShape(name, this.current());
          ahead = setTimeout(prepare, 200);
        };
        ahead = setTimeout(prepare, 600);
        // Where the browser still holds the sound back, this waits for the first press or key.
        const options: SayOptions = {
          lead: RISE_SECONDS,
          onSoon: () => this.answering.set(true),
          onStart: follow,
        };
        // No audio output, or a sound the browser cannot read: the captions and figures run without it.
        const quietly = () => (this.voice = sayWithoutSound(options));
        this.voice = say(welcomeSound, { ...options, onFail: quietly }) ?? quietly();
      }, GREETS_AT_MS);
    });

    // Plays the example story named by `demo`, in the current language, over and over.
    effect((onCleanup) => {
      const steps = exampleStory((this.demo() ?? '').trim(), this.current());
      if (!steps) return;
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

  /** The figure of the welcome with this name, laid out once per language. */
  private welcomeShape(name: string | null, locale: Locale): OrbFigure | null {
    if (!name) return null;
    const key = `${locale} ${name}`;
    let figure = this.laidOut.get(key);
    if (figure === undefined) {
      const spec = welcomeFigure(name, locale);
      figure = spec ? buildFigure(spec) : null;
      this.laidOut.set(key, figure);
    }
    return figure;
  }

  /** The close button: the voice falls silent at once, then the host decides what closing means. */
  protected close(): void {
    this.silence();
    this.closed.emit();
  }

  protected pickLocale(value: Locale): void {
    this.current.set(value);
    this.localePicked.emit(value);
  }

  protected toggleMute(): void {
    this.muted.update((value) => !value);
    this.muteChanged.emit(this.muted());
  }
}
