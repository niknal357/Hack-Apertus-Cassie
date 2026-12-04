/** A few words of a spoken line, shown as one caption from second `at` on. */
export interface Cue {
  at: number;
  text: string;
}

/** Something the assistant says: the audio's words, its length and its captions in order. */
export interface SpokenLine {
  /** Language of the words, as a BCP 47 tag. */
  lang: string;
  text: string;
  seconds: number;
  cues: readonly Cue[];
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
