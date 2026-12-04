import type { Cue, FigureMark, SpokenLine } from './spoken-line';

/**
 * A line for which there is no recording: its captions and figures follow the clock at
 * the pace of calm speech, as they would follow a voice.
 */

/** Seconds a word takes: a base, and a little for every letter. */
const WORD_SECONDS = 0.16;
const LETTER_SECONDS = 0.045;
/** A number is said as several words. */
const DIGIT_SECONDS = 0.28;
/** Silence after a comma and after a sentence. */
const CLAUSE_PAUSE = 0.18;
const SENTENCE_PAUSE = 0.5;
/** The most words shown at once. */
const MAX_WORDS = 3;
/** A figure stays at least this long before the next one. */
export const STEP_SECONDS = 2.4;

/** A clause and the signs and space after it. */
const CLAUSE = /(?:[^,.;:?!]|[,.;:?!]+(?=[^\s,.;:?!]))+[,.;:?!]*\s*|[,.;:?!]+\s*/g;

const round = (seconds: number): number => Math.round(seconds * 100) / 100;

/**
 * The line for `text`, with the figures named in `steps` shown one after the other,
 * spread over the time the first `spokenWith` characters take (the rest is said once the
 * last figure is up, such as a question that follows the answer).
 */
export function pacedLine(
  text: string,
  lang: string,
  steps: readonly string[] = [],
  spokenWith = text.length,
): SpokenLine {
  const cues: Cue[] = [];
  let at = 0;
  let shownUntil = 0;
  let position = 0;
  // A clause ends with a comma or a full stop; captions never reach across one. A sign
  // followed by a letter or digit ends nothing: "CHF 12.50" is one word, not two sentences.
  for (const clause of text.match(CLAUSE) ?? []) {
    const words = clause.trim().split(/\s+/).filter(Boolean);
    if (words.some((word) => /[\p{L}\d]/u.test(word))) {
      const groups = Math.ceil(words.length / MAX_WORDS);
      const size = Math.ceil(words.length / groups);
      for (let i = 0; i < words.length; i += size) {
        const group = words.slice(i, i + size);
        cues.push({ at: round(at), text: group.join(' ') });
        for (const word of group) {
          const digits = (word.match(/\d/g) ?? []).length;
          at += WORD_SECONDS + LETTER_SECONDS * (word.length - digits) + DIGIT_SECONDS * digits;
        }
      }
      at += /[.!?]\s*$/.test(clause) ? SENTENCE_PAUSE : CLAUSE_PAUSE;
    }
    position += clause.length;
    // The space that joins the clause to what follows is not part of it.
    if (position - (clause.length - clause.trimEnd().length) <= spokenWith) shownUntil = at;
  }
  const spoken = Math.max(0, at - SENTENCE_PAUSE);
  const each = steps.length ? Math.max(STEP_SECONDS, shownUntil / steps.length) : 0;
  const marks: FigureMark[] = steps.map((figure, i) => ({ at: round(i * each), figure }));
  return {
    lang,
    text,
    seconds: round(Math.max(spoken, steps.length ? (steps.length - 1) * each + STEP_SECONDS : 0)),
    cues,
    marks,
  };
}
