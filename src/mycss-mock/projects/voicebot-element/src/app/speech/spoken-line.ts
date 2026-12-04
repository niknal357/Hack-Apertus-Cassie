/** A few words of a spoken line, shown as one caption from second `at` on. */
export interface Cue {
  at: number;
  text: string;
}

/** From second `at` on, the orb shows the figure of this name (see welcome-figures.ts). */
export interface FigureMark {
  at: number;
  figure: string;
}

/** Something the assistant says: the audio's words, its length and its captions in order. */
export interface SpokenLine {
  /** Language of the words, as a BCP 47 tag. */
  lang: string;
  text: string;
  seconds: number;
  cues: readonly Cue[];
  /** What the orb turns into while the line is spoken, in order. None: it stays the orb. */
  marks?: readonly FigureMark[];
}

/** Seconds the last caption stays up after the voice has stopped. */
export const CAPTION_LINGER_SECONDS = 0.9;

/**
 * The caption to show `seconds` into the line: the last one that has started.
 * Null before the first one and once the line and its linger time are over.
 */
export function cueAt(line: SpokenLine, seconds: number): Cue | null {
  if (!(seconds >= 0) || seconds > line.seconds + CAPTION_LINGER_SECONDS) {
    return null;
  }
  let current: Cue | null = null;
  for (const cue of line.cues) {
    if (cue.at > seconds) break;
    current = cue;
  }
  return current;
}

/**
 * The name of the figure to show `seconds` into the line: that of the last mark that is
 * due. Null before the first one and once the line is over.
 */
export function markAt(line: SpokenLine, seconds: number): string | null {
  if (!(seconds >= 0) || seconds > line.seconds) return null;
  let current: string | null = null;
  for (const mark of line.marks ?? []) {
    if (mark.at > seconds) break;
    current = mark.figure;
  }
  return current;
}
