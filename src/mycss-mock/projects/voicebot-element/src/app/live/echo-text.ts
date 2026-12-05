/**
 * Last check before the caller's words cut Cassie's answer (see VoiceSessionService.holdForCaller): were the
 * "words" her own, coming back through the loudspeaker? Speech recognition turns her echo into text too, so a
 * transcript alone proves only that someone spoke. If most of its words are words she said in the last seconds
 * (spoken dialect or the Standard German behind it, fillers included), it was her echo and the answer goes on.
 *
 * Words are compared by their first five letters, without accents and case, so "Franchise"/"Franchisen" or a
 * dialect spelling close to the Standard German one still match, and in pairs, so her words in another order (a
 * caller asking back) are not her echo. Short transcripts (fewer than three words) are
 * never taken for echo: a caller who says "Stopp" or "Nein, die Franchise" must always get through.
 */

/** Words of at most this many letters are ignored (der, die, und, ja ...): they are in every sentence. */
const MIN_LETTERS = 3;
/** At least this many words in the transcript before it can be taken for echo. */
const MIN_WORDS = 3;
/** Share of the transcript's neighbouring word pairs that must be pairs she said. */
const ECHO_SHARE = 0.6;
const STEM = 5;

export function echoWords(text: string): string[] {
  return text
    .toLowerCase()
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')
    .replace(/[^a-z0-9äöüß]+/g, ' ')
    .split(' ')
    .filter((w) => w.length > MIN_LETTERS)
    .map((w) => w.slice(0, STEM));
}

/**
 * True if `transcript` is mostly her own recent words in her order: at least ECHO_SHARE of its neighbouring word
 * pairs are pairs she said. A caller who asks back with her words ("Beträgt die Franchise wirklich 300 Franken?")
 * puts them in another order and gets through; her echo repeats her phrases.
 */
export function looksLikeEcho(transcript: string, spoken: readonly string[]): boolean {
  const words = echoWords(transcript);
  if (words.length < MIN_WORDS) {
    return false;
  }
  const pairs = new Set<string>();
  for (const text of spoken) {
    const hers = echoWords(text);
    for (let i = 1; i < hers.length; i++) {
      pairs.add(hers[i - 1] + ' ' + hers[i]);
    }
  }
  let matched = 0;
  for (let i = 1; i < words.length; i++) {
    if (pairs.has(words[i - 1] + ' ' + words[i])) {
      matched++;
    }
  }
  return matched / (words.length - 1) >= ECHO_SHARE;
}
