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

const LOCALES = ['de', 'fr', 'it', 'en'] as const;
type Locale = (typeof LOCALES)[number];

interface Texts {
  orb: string;
  close: string;
  mute: string;
}

/** Intro timing, in step with the CSS animations in voicebot.css. */
const ORB_DELAY_MS = 350;
/** There is no voice yet: once the orb has formed it "speaks" briefly, as a sign of life. */
const SPEAKS_AT_MS = 2000;
const SPEAKS_FOR_MS = 2200;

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
 * logo, language switch and close button at the top, the orb in the middle, and the
 * microphone's mute button in the bottom right corner.
 *
 * Static design prototype: no microphone, no network and no storage are used. The mute
 * button only changes its own look.
 *
 * When it appears it plays a short intro: the logo is drawn as if by a pen, the orb
 * builds up from single dots, and the controls fade in. Hosts lead into it with their
 * own opening transition.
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
  protected readonly speaking = signal(false);
  protected readonly muted = signal(false);

  constructor() {
    const timers: ReturnType<typeof setTimeout>[] = [];
    inject(DestroyRef).onDestroy(() => timers.forEach(clearTimeout));
    afterNextRender(() => {
      if (globalThis.matchMedia?.('(prefers-reduced-motion: reduce)').matches) {
        return;
      }
      timers.push(
        setTimeout(() => this.speaking.set(true), SPEAKS_AT_MS),
        setTimeout(() => this.speaking.set(false), SPEAKS_AT_MS + SPEAKS_FOR_MS),
      );
    });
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
