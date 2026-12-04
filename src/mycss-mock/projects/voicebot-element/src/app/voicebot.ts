import {
  ChangeDetectionStrategy,
  Component,
  DestroyRef,
  ViewEncapsulation,
  afterNextRender,
  computed,
  inject,
  input,
  linkedSignal,
  output,
  signal,
} from '@angular/core';

import { VoicebotOrb } from './orb/orb';
import { GREETING } from './speech/greeting';
import greetingSound from './speech/greeting.mp3';
import { type Cue, cueAt, CAPTION_LINGER_SECONDS } from './speech/spoken-line';
import { type Voice, say } from './speech/voice-player';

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

const TEXTS: Record<Locale, Texts> = {
  en: {
    orb: 'CSS AI assistant',
    close: 'Close assistant',
    mute: 'Mute microphone',
  },
  de: {
    orb: 'KI-Assistent der CSS',
    close: 'Assistent schliessen',
    mute: 'Mikrofon stummschalten',
  },
  fr: {
    orb: 'Assistant IA de la CSS',
    close: 'Fermer l’assistant',
    mute: 'Couper le micro',
  },
  it: {
    orb: 'Assistente IA della CSS',
    close: 'Chiudi l’assistente',
    mute: 'Disattiva il microfono',
  },
};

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
 * Then it greets. The greeting is a recorded test line (speech/greeting.ts), always in
 * Swiss German whatever the `locale`: it is there to try out how the orb moves to a
 * real voice and how the captions read, and is not the final voice. The orb follows
 * the loudness of the sound; the captions show only the few words being said. While it
 * only listens the orb rests in the exact middle of the screen. As the assistant begins
 * to answer the orb flows up to a third of the way down, like a drop.
 *
 * Attributes: `locale` (de | fr | it | en) and `language-switch` (on | off).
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
  readonly closed = output<void>({ alias: 'voicebot-close' });
  readonly localePicked = output<Locale>({ alias: 'voicebot-locale' });
  readonly muteChanged = output<boolean>({ alias: 'voicebot-mute' });

  protected readonly locales = LOCALES;
  /** Follows the `locale` attribute, and changes at once when a language is picked here. */
  protected readonly current = linkedSignal(() => toLocale(this.locale()));
  protected readonly text = computed(() => TEXTS[this.current()]);
  protected readonly showLanguages = computed(
    () => !['off', 'false', 'no'].includes((this.languageSwitch() ?? '').trim().toLowerCase()),
  );
  protected readonly orbDelayMs = ORB_DELAY_MS;
  protected readonly muted = signal(false);

  /** What the assistant says, and whether the moment to say it has come. */
  protected readonly line = GREETING;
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
  /** For the orb: how loud the voice is at this moment. */
  protected readonly loudness = (): number => this.voice?.level() ?? 0;

  /** Calls the greeting off, whether it is still to come or already sounding. */
  private silence: () => void = () => {};

  constructor() {
    let timer: ReturnType<typeof setTimeout> | undefined;
    let frame = 0;
    this.silence = () => {
      clearTimeout(timer);
      cancelAnimationFrame(frame);
      this.voice?.stop();
      // With no voice left, the orb settles and the caption goes.
      this.voice = undefined;
      this.cue.set(null);
      this.answering.set(false);
    };
    inject(DestroyRef).onDestroy(() => this.silence());
    afterNextRender(() => {
      timer = setTimeout(() => {
        /** Keeps the caption in step with the voice, frame by frame, until the line is over. */
        const follow = () => {
          const seconds = this.voice?.position() ?? Infinity;
          this.cue.set(cueAt(this.line, seconds));
          if (seconds <= this.line.seconds + CAPTION_LINGER_SECONDS) {
            frame = requestAnimationFrame(follow);
          } else {
            // Said and read: back to listening.
            this.answering.set(false);
          }
        };
        // The words are there to be read from now on, also where no sound can be made.
        this.greeted.set(true);
        // Where the browser still holds the sound back, this waits for the first press or key.
        this.voice = say(greetingSound, {
          lead: RISE_SECONDS,
          onSoon: () => this.answering.set(true),
          onStart: follow,
        });
      }, GREETS_AT_MS);
    });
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
