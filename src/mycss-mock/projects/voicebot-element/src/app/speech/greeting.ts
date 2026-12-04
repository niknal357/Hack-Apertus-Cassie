// Written by scripts/make-greeting.py together with greeting.mp3. Do not edit by hand.
import type { SpokenLine } from './spoken-line';

/** The test greeting: Piper SwissDial, Zurich German. A stand-in for the real voice. */
export const GREETING: SpokenLine = {
  lang: 'gsw-CH',
  text: 'Grüezi, ich bin Cassy, Ihri KI-Assistäntin vo de CSS. Wie chan ich Ihne hälfe?',
  seconds: 4.79,
  cues: [
    { at: 0.06, text: 'Grüezi,' },
    { at: 0.72, text: 'ich bin Cassy,' },
    { at: 1.44, text: 'Ihri KI-Assistäntin' },
    { at: 2.66, text: 'vo de CSS.' },
    { at: 3.68, text: 'Wie chan ich' },
    { at: 4.03, text: 'Ihne hälfe?' },
  ],
};
