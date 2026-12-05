// Written by scripts/make-welcome.py together with welcome.mp3. Do not edit by hand.
import type { SpokenLine } from './spoken-line';

/**
 * Cassie's welcome: a greeting and one worked example. The project's voice (css-tts), Zurich German.
 * A stand-in for the real voice and the real answers.
 */
export const WELCOME: SpokenLine = {
  lang: 'gsw-CH',
  text: 'Grüezi, ich bin Cassie, Ihri KI-Assistäntin vo de CSS. Ich zeig Ihne churz, wie ich öppis erkläre. Nämed mer aa, Ihri Franchise isch drühundert Franke, und Si überchömed e Arztrechnig über tuusig Franke. Zerscht zahled Si d Franchise, also drühundert Franke. Vom Räscht zahled Si zäh Prozänt Selbstbehalt. Das sind sibezg Franke. Di übrige sächshundertdriissg Franke übernimmt d CSS. Si zahled also drühundertsibezg Franke sälber. De Selbstbehalt isch für Erwachseni begränzt, uf höchschtens sibehundert Franke pro Jahr. Wie chan ich Ihne hälfe?',
  seconds: 40.95,
  cues: [
    { at: 0, text: 'Grüezi,' },
    { at: 0.58, text: 'ich bin Cassie,' },
    { at: 1.81, text: 'Ihri KI-Assistäntin' },
    { at: 3.38, text: 'vo de CSS.' },
    { at: 4.75, text: 'Ich zeig' },
    { at: 5.35, text: 'Ihne churz,' },
    { at: 6.08, text: 'wie ich' },
    { at: 6.61, text: 'öppis erkläre.' },
    { at: 8.09, text: 'Nämed mer aa,' },
    { at: 8.99, text: 'Ihri Franchise isch' },
    { at: 10.39, text: 'drühundert Franke,' },
    { at: 12.07, text: 'und Si überchömed' },
    { at: 13.42, text: 'e Arztrechnig' },
    { at: 14.47, text: 'über tuusig Franke.' },
    { at: 16.44, text: 'Zerscht zahled' },
    { at: 17.48, text: 'Si d Franchise,' },
    { at: 18.52, text: 'also drühundert Franke.' },
    { at: 20.66, text: 'Vom Räscht zahled' },
    { at: 21.66, text: 'Si zäh Prozänt' },
    { at: 22.5, text: 'Selbstbehalt.' },
    { at: 23.77, text: 'Das sind' },
    { at: 24.56, text: 'sibezg Franke.' },
    { at: 26.33, text: 'Di übrige' },
    { at: 26.95, text: 'sächshundertdriissg Franke' },
    { at: 28.64, text: 'übernimmt d CSS.' },
    { at: 30.19, text: 'Si zahled also' },
    { at: 31.16, text: 'drühundertsibezg Franke sälber.' },
    { at: 33.7, text: 'De Selbstbehalt isch' },
    { at: 34.84, text: 'für Erwachseni begränzt,' },
    { at: 36.35, text: 'uf höchschtens sibehundert' },
    { at: 37.9, text: 'Franke pro Jahr.' },
    { at: 39.36, text: 'Wie chan ich' },
    { at: 40.22, text: 'Ihne hälfe?' },
  ],
  marks: [
    { at: 8.64, figure: 'deductible' },
    { at: 13.07, figure: 'bill' },
    { at: 16.09, figure: 'first' },
    { at: 21.48, figure: 'share' },
    { at: 23.42, figure: 'second' },
    { at: 25.98, figure: 'third' },
    { at: 29.84, figure: 'total' },
    { at: 33.35, figure: 'limit' },
    { at: 39.01, figure: 'orb' },
  ],
};
