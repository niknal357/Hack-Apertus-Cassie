// Written by scripts/make-greeting.py together with greeting.mp3. Do not edit by hand.
import type { SpokenLine } from './spoken-line';

/** The test greeting: Piper SwissDial, Zurich German. A stand-in for the real voice. */
export const GREETING: SpokenLine = {
  lang: 'gsw-CH',
  text: 'Grüezi, ich bin Cassie, Ihri KI-Assistäntin vo de CSS. Wie chan ich Ihne hälfe?',
  seconds: 4.97,
  cues: [
    { at: 0.06, text: 'Grüezi,' },
    { at: 0.92, text: 'ich bin Cassie,' },
    { at: 1.7, text: 'Ihri KI-Assistäntin' },
    { at: 2.84, text: 'vo de CSS.' },
    { at: 3.88, text: 'Wie chan ich' },
    { at: 4.3, text: 'Ihne hälfe?' },
  ],
};
