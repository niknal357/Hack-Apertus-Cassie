// Written by scripts/make-welcome.py together with welcome.mp3. Do not edit by hand.
import type { SpokenLine } from './spoken-line';

/**
 * Cassie's welcome: a greeting and one worked example. The project's voice (css-tts), Zurich German.
 * A stand-in for the real voice and the real answers.
 */
export const WELCOME: SpokenLine = {
  lang: 'gsw-CH',
  text: 'Grüezi, ich bin Cassie, Ihri KI-Assistäntin vo de CSS. Ich zeig Ihne churz, wie ich öppis erkläre. Nämed mer aa, Ihri Franchise isch drühundert Franke, und Si überchömed e Arztrechnig über tuusig Franke. Zerscht zahled Si d Franchise, also drühundert Franke. Vom Räscht zahled Si zäh Prozänt Selbstbehalt. Das sind sibezg Franke. Di übrige sächshundertdriissg Franke übernimmt d CSS. Si zahled also drühundertsibezg Franke sälber. De Selbstbehalt isch für Erwachseni begränzt, uf höchschtens sibehundert Franke pro Jahr. Wie chan ich Ihne hälfe?',
  seconds: 39.58,
  cues: [
    { at: 0, text: 'Grüezi,' },
    { at: 0.84, text: 'ich bin Cassie,' },
    { at: 1.6, text: 'Ihri KI-Assistäntin' },
    { at: 3.42, text: 'vo de CSS.' },
    { at: 4.92, text: 'Ich zeig' },
    { at: 5.46, text: 'Ihne churz,' },
    { at: 6.12, text: 'wie ich' },
    { at: 6.61, text: 'öppis erkläre.' },
    { at: 8, text: 'Nämed mer aa,' },
    { at: 8.91, text: 'Ihri Franchise isch' },
    { at: 10.3, text: 'drühundert Franke,' },
    { at: 11.68, text: 'und Si überchömed' },
    { at: 12.79, text: 'e Arztrechnig' },
    { at: 13.66, text: 'über tuusig Franke.' },
    { at: 15.39, text: 'Zerscht zahled' },
    { at: 16.43, text: 'Si d Franchise,' },
    { at: 17.47, text: 'also drühundert Franke.' },
    { at: 19.61, text: 'Vom Räscht zahled' },
    { at: 20.61, text: 'Si zäh Prozänt' },
    { at: 21.45, text: 'Selbstbehalt.' },
    { at: 22.72, text: 'Das sind' },
    { at: 23.51, text: 'sibezg Franke.' },
    { at: 25.28, text: 'Di übrige' },
    { at: 25.91, text: 'sächshundertdriissg Franke' },
    { at: 27.59, text: 'übernimmt d CSS.' },
    { at: 29.14, text: 'Si zahled also' },
    { at: 30.11, text: 'drühundertsibezg Franke sälber.' },
    { at: 32.65, text: 'De Selbstbehalt isch' },
    { at: 33.84, text: 'für Erwachseni begränzt,' },
    { at: 35.2, text: 'uf höchschtens sibehundert' },
    { at: 36.73, text: 'Franke pro Jahr.' },
    { at: 38.19, text: 'Wie chan ich' },
    { at: 38.94, text: 'Ihne hälfe?' },
  ],
  marks: [
    { at: 8.56, figure: 'deductible' },
    { at: 12.45, figure: 'bill' },
    { at: 15.04, figure: 'first' },
    { at: 20.43, figure: 'share' },
    { at: 22.37, figure: 'second' },
    { at: 24.93, figure: 'third' },
    { at: 28.79, figure: 'total' },
    { at: 32.3, figure: 'limit' },
    { at: 37.84, figure: 'orb' },
  ],
};
