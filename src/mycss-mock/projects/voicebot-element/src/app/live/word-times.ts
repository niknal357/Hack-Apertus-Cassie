/**
 * When each word of a spoken sentence is said, so that the captions keep step with the voice.
 *
 * The voice service sends a sentence's text and its sound, but not when each word falls. Two
 * things in the sound tell a lot: where the voice starts and stops (a clip begins and ends
 * with silence), and where it pauses. A pause belongs to a comma or a full stop, so the
 * longest pauses divide the sound into the same phrases as the punctuation divides the text.
 * Inside a phrase the words share the time by how long they take to say.
 */

/** A stretch of the sound, in seconds. */
export interface Stretch {
  from: number;
  to: number;
}

/** Where the voice is in a clip: from its first to its last sound, and the pauses in between. */
export interface Speech {
  from: number;
  to: number;
  pauses: Stretch[];
}

/** The sound is looked at in steps of this many seconds. */
const STEP_SECONDS = 0.01;
/** Silence shorter than this is part of speaking (a "t", a "k"), not a pause. */
const PAUSE_SECONDS = 0.16;
/** A caption that is a little early reads better than one that is late. */
const EARLY_MS = 60;

/** How long a word takes to say, in letters: digits and capitals are said as whole words. */
export function spokenLength(word: string): number {
  let length = 1; // the gap to the next word
  for (const letter of word) {
    if (/\d/.test(letter)) length += 4.5;
    else if (/\p{L}/u.test(letter)) length += 1;
  }
  // An abbreviation in capitals is spelled out: "CSS" is "ce es es".
  const capitals = word.replace(/[^\p{Lu}]/gu, '');
  if (capitals.length >= 2 && capitals.length === word.replace(/[^\p{L}]/gu, '').length) {
    length += capitals.length * 1.5;
  }
  return length;
}

/** The word ends a phrase: a comma, a full stop or the like follows it. */
function endsPhrase(word: string): boolean {
  return /[,.;:!?…]["'»)]*$/u.test(word);
}

/** Finds the voice in a clip: its first and last sound, and its pauses. `null`: no sound in it. */
export function findSpeech(samples: Float32Array, sampleRate: number): Speech | null {
  const step = Math.max(1, Math.round(sampleRate * STEP_SECONDS));
  const count = Math.floor(samples.length / step);
  if (count < 3) return null;
  const loud = new Float32Array(count);
  let peak = 0;
  for (let n = 0; n < count; n++) {
    let sum = 0;
    for (let i = n * step, end = i + step; i < end; i++) sum += samples[i] * samples[i];
    loud[n] = Math.sqrt(sum / step);
    if (loud[n] > peak) peak = loud[n];
  }
  if (peak < 1e-4) return null;
  // Quieter than a twelfth of the loudest moment is silence: breath and room noise are.
  const quiet = peak / 12;
  let first = 0;
  while (first < count && loud[first] < quiet) first++;
  let last = count - 1;
  while (last > first && loud[last] < quiet) last--;
  const pauses: Stretch[] = [];
  const seconds = step / sampleRate;
  let since = -1;
  for (let n = first; n <= last; n++) {
    if (loud[n] < quiet) {
      if (since < 0) since = n;
    } else if (since >= 0) {
      if ((n - since) * seconds >= PAUSE_SECONDS)
        pauses.push({ from: since * seconds, to: n * seconds });
      since = -1;
    }
  }
  return { from: first * seconds, to: (last + 1) * seconds, pauses };
}

/** Shares a stretch of time among words by how long each takes to say. */
function share(words: readonly string[], from: number, to: number, times: number[]): void {
  const lengths = words.map(spokenLength);
  const whole = lengths.reduce((sum, length) => sum + length, 0) || 1;
  let before = 0;
  for (const length of lengths) {
    times.push(from + ((to - from) * before) / whole);
    before += length;
  }
}

/**
 * The moment each word starts, in milliseconds from the start of the clip.
 * `seconds` is the length of the clip; `speech` is where the voice is in it (see `findSpeech`),
 * without it the words share the whole clip.
 */
export function wordTimes(
  words: readonly string[],
  seconds: number,
  speech?: Speech | null,
): number[] {
  if (!words.length) return [];
  const from = speech ? speech.from : 0;
  const to = speech ? Math.max(speech.to, speech.from + 0.05) : seconds;
  const times: number[] = [];

  // The text in phrases, as its punctuation divides it.
  const phrases: string[][] = [[]];
  words.forEach((word, at) => {
    phrases[phrases.length - 1].push(word);
    if (endsPhrase(word) && at < words.length - 1) phrases.push([]);
  });

  // The sound in as many parts: at its longest pauses.
  const cuts = speech
    ? [...speech.pauses]
        .sort((a, b) => b.to - b.from - (a.to - a.from))
        .slice(0, phrases.length - 1)
        .sort((a, b) => a.from - b.from)
    : [];
  let fits = cuts.length === phrases.length - 1 && phrases.length > 1;
  if (fits) {
    // Each phrase must be said at a believable speed, or the pauses are not the punctuation's.
    const all = words.reduce((sum, word) => sum + spokenLength(word), 0);
    const voiced = to - from - cuts.reduce((sum, cut) => sum + (cut.to - cut.from), 0);
    phrases.forEach((phrase, at) => {
      const start = at ? cuts[at - 1].to : from;
      const end = at < cuts.length ? cuts[at].from : to;
      const length = phrase.reduce((sum, word) => sum + spokenLength(word), 0);
      const speed = (end - start) / voiced / (length / all);
      if (!(speed > 0.5 && speed < 2)) fits = false;
    });
  }
  if (fits) {
    phrases.forEach((phrase, at) => {
      share(phrase, at ? cuts[at - 1].to : from, at < cuts.length ? cuts[at].from : to, times);
    });
  } else {
    share(words, from, to, times);
  }
  return times.map((time) => Math.max(0, Math.round(time * 1000 - EARLY_MS)));
}

/** The word being said `ms` into the clip: its place in `times`, or -1 before the first. */
export function wordAt(times: readonly number[], ms: number): number {
  let at = -1;
  while (at + 1 < times.length && times[at + 1] <= ms) at++;
  return at;
}
