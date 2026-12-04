import {
  ChangeDetectionStrategy,
  Component,
  ViewEncapsulation,
  computed,
  input,
} from '@angular/core';

type Locale = 'en' | 'de' | 'fr' | 'it';

const GREETINGS: Record<Locale, { hello: string; question: string; orb: string }> = {
  en: {
    hello: 'Hey, I’m the CSS AI assistant.',
    question: 'How can I help you?',
    orb: 'CSS AI assistant',
  },
  de: {
    hello: 'Hallo, ich bin der KI-Assistent der CSS.',
    question: 'Wie kann ich Ihnen helfen?',
    orb: 'KI-Assistent der CSS',
  },
  fr: {
    hello: 'Bonjour, je suis l’assistant IA de la CSS.',
    question: 'Comment puis-je vous aider\u202f?',
    orb: 'Assistant IA de la CSS',
  },
  it: {
    hello: 'Buongiorno, sono l’assistente IA della CSS.',
    question: 'Come posso aiutarla?',
    orb: 'Assistente IA della CSS',
  },
};

/**
 * <css-voicebot> — the voice assistant surface as one framework-neutral custom element.
 *
 * Static design prototype: it shows the orb and the greeting only. No microphone,
 * no network and no storage are used. The element is themed through CSS custom
 * properties (see voicebot.css) and takes a single attribute, `locale` (en | de | fr | it).
 */
@Component({
  selector: 'css-voicebot-view',
  templateUrl: './voicebot.html',
  styleUrl: './voicebot.css',
  encapsulation: ViewEncapsulation.ShadowDom,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class Voicebot {
  readonly locale = input<string>('en');

  protected readonly text = computed(() => {
    const key = (this.locale() ?? 'en').slice(0, 2).toLowerCase() as Locale;
    return GREETINGS[key] ?? GREETINGS.en;
  });
}
