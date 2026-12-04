// Written by scripts/make-welcome.py together with welcome.mp3. Do not edit by hand.
import type { SpokenLine } from './spoken-line';

/**
 * Cassie's welcome: a greeting and one worked example. Piper SwissDial, Zurich German.
 * A stand-in for the real voice and the real answers.
 */
export const WELCOME: SpokenLine = {
  lang: 'gsw-CH',
  text: 'Grüezi, ich bin Cassie, Ihri KI-Assistäntin vo de CSS. Ich zeig Ihne churz, wie ich öppis erkläre. Nämed mer aa, Ihri Franchise isch drühundert Franke, und Si überchömed e Arztrechnig über tuusig Franke. Zerscht zahled Si d Franchise, also drühundert Franke. Vom Räscht zahled Si zäh Prozänt Selbstbehalt. Das sind sibezg Franke. Di übrige sächshundertdriissg Franke übernimmt d CSS. Si zahled also drühundertsibezg Franke sälber. De Selbstbehalt isch für Erwachseni begränzt, uf höchschtens sibehundert Franke pro Jahr. Wie chan ich Ihne hälfe?',
  seconds: 35.57,
  cues: [
    { at: 0.07, text: 'Grüezi,' },
    { at: 0.79, text: 'ich bin Cassie,' },
    { at: 1.54, text: 'Ihri KI-Assistäntin' },
    { at: 2.83, text: 'vo de CSS.' },
    { at: 4.3, text: 'Ich zeig' },
    { at: 4.8, text: 'Ihne churz,' },
    { at: 5.4, text: 'wie ich öppis' },
    { at: 5.86, text: 'erkläre.' },
    { at: 7.03, text: 'Nämed mer aa,' },
    { at: 7.72, text: 'Ihri Franchise isch' },
    { at: 8.7, text: 'drühundert Franke,' },
    { at: 10.42, text: 'und Si überchömed' },
    { at: 11.08, text: 'e Arztrechnig' },
    { at: 11.92, text: 'über tuusig Franke.' },
    { at: 13.72, text: 'Zerscht zahled Si' },
    { at: 14.47, text: 'd Franchise,' },
    { at: 15.52, text: 'also drühundert Franke.' },
    { at: 17.43, text: 'Vom Räscht zahled' },
    { at: 18.3, text: 'Si zäh Prozänt' },
    { at: 19.1, text: 'Selbstbehalt.' },
    { at: 20.63, text: 'Das sind sibezg' },
    { at: 21.33, text: 'Franke.' },
    { at: 22.49, text: 'Di übrige sächshundertdriissg' },
    { at: 24.19, text: 'Franke übernimmt' },
    { at: 24.87, text: 'd CSS.' },
    { at: 26.15, text: 'Si zahled also' },
    { at: 27.04, text: 'drühundertsibezg Franke sälber.' },
    { at: 29.45, text: 'De Selbstbehalt isch' },
    { at: 30.43, text: 'für Erwachseni begränzt,' },
    { at: 31.85, text: 'uf höchschtens sibehundert' },
    { at: 32.94, text: 'Franke pro Jahr.' },
    { at: 34.47, text: 'Wie chan ich' },
    { at: 34.85, text: 'Ihne hälfe?' },
  ],
  marks: [
    { at: 7.37, figure: 'deductible' },
    { at: 10.73, figure: 'bill' },
    { at: 13.37, figure: 'first' },
    { at: 18.09, figure: 'share' },
    { at: 20.28, figure: 'second' },
    { at: 22.14, figure: 'third' },
    { at: 25.8, figure: 'total' },
    { at: 29.1, figure: 'limit' },
    { at: 34.12, figure: 'orb' },
  ],
};
