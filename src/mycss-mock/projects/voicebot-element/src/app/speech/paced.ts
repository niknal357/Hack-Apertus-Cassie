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

/** A figure step and the place in the text, in characters, where the sentence about it starts. */
export interface Anchor {
  step: string;
  at: number;
}

/** The orb needs a moment to change: a figure sets off this long before its sentence. */
const MARK_LEAD = 0.35;
/** A figure stays at least this long where its sentence is shorter. */
const LEAST_SECONDS = 1.2;

/** The marks for anchored steps, given the second at which the text at a place is spoken. */
export function anchoredMarks(
  anchors: readonly Anchor[],
  secondAt: (position: number) => number,
): FigureMark[] {
  const marks: FigureMark[] = [];
  for (const anchor of anchors) {
    const before = marks[marks.length - 1];
    const due = Math.max(0, secondAt(anchor.at) - MARK_LEAD);
    marks.push({
      at: round(before ? Math.max(due, before.at + LEAST_SECONDS) : due),
      figure: anchor.step,
    });
  }
  return marks;
}

/** The second until which a line lasts so that its last figure is seen for a moment. */
export const lastSeen = (marks: readonly FigureMark[]): number =>
  marks.length ? marks[marks.length - 1].at + LEAST_SECONDS : 0;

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
  anchors?: readonly Anchor[],
): SpokenLine {
  const cues: Cue[] = [];
  /** The second each word starts, and where it stands in the text. */
  const starts: { at: number; position: number }[] = [];
  let found = 0;
  let at = 0;
  let shownUntil = 0;
  let position = 0;
  // A clause ends with a comma or a full stop; captions never reach across one. A sign
  // followed by a letter or digit ends nothing: "CHF 12.50" is one word, not two sentences.
  for (const clause of text.match(CLAUSE) ?? []) {
    // A run of signs without a space is cut, so that a caption always fits on the screen.
    const words = clause
      .trim()
      .split(/\s+/)
      .filter(Boolean)
      .flatMap((word) => word.match(/.{1,30}/gu) ?? []);
    if (words.some((word) => /[\p{L}\d]/u.test(word))) {
      const groups = Math.ceil(words.length / MAX_WORDS);
      const size = Math.ceil(words.length / groups);
      for (let i = 0; i < words.length; i += size) {
        const group = words.slice(i, i + size);
        cues.push({ at: round(at), text: group.join(' ') });
        for (const word of group) {
          found = text.indexOf(word, found);
          starts.push({ at, position: found });
          found += word.length;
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
  if (anchors?.length) {
    // Each figure comes up just before the sentence that speaks of it.
    const marks = anchoredMarks(anchors, (position) => {
      const word = starts.find((start) => start.position >= position);
      return word ? word.at : spoken;
    });
    return { lang, text, seconds: round(Math.max(spoken, lastSeen(marks))), cues, marks };
  }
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
