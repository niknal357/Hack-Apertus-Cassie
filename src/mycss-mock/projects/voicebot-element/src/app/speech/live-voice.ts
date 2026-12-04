/**
 * A voice for answers that were not recorded: a speech service reads the answer and
 * tells when each word is said, so that the captions and the figures follow the voice.
 *
 * The protocol is that of scripts/say-server.py: a POST with `{ text, lang }` to
 * `api/say`, answered with `{ lang, text, seconds, words, audio }`, where `words` holds
 * the start and end second of every word of `text` and `audio` is the sound in base64.
 * `204` means there is no voice for this language. A Java backend offers the same address.
 */
import { type Anchor, STEP_SECONDS, anchoredMarks, lastSeen } from './paced';
import type { Cue, FigureMark, SpokenLine } from './spoken-line';

/** What was said: the words as they are shown, when each one is spoken, and the sound. */
export interface Spoken {
  lang: string;
  text: string;
  seconds: number;
  /** The start and end second of each word of `text`, in order. */
  words: readonly (readonly [number, number])[];
  sound: Uint8Array;
}

export interface Speaker {
  /** The voice for a text. `null` where there is none: the captions then run without sound. */
  say(text: string, lang: string, signal: AbortSignal): Promise<Spoken | null>;
}

/** A voice that has not come after this time is not waited for. */
export const VOICE_MS = 8_000;
/** A sound larger than this (in base64 characters) is not this protocol's. */
const MOST_SOUND = 12_000_000;
/** The most words shown at once. */
const MAX_WORDS = 3;

/** The speech service behind a web address, such as `/` for the same site. */
export function httpSpeaker(base: string): Speaker {
  const root = base.endsWith('/') ? base : `${base}/`;
  return {
    async say(text, lang, signal) {
      const response = await fetch(`${root}api/say`, {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ text, lang }),
        signal,
      });
      if (response.status !== 200) return null;
      return readSpoken(await response.json());
    },
  };
}

/** Checks an answer of the speech service. Null if it is not one that can be played. */
export function readSpoken(answer: unknown): Spoken | null {
  if (typeof answer !== 'object' || answer === null) return null;
  const { lang, text, seconds, words, audio } = answer as Record<string, unknown>;
  if (
    typeof lang !== 'string' ||
    typeof text !== 'string' ||
    typeof seconds !== 'number' ||
    !(seconds > 0 && seconds < 600) ||
    typeof audio !== 'string' ||
    audio.length > MOST_SOUND ||
    !Array.isArray(words)
  ) {
    return null;
  }
  const times: [number, number][] = [];
  for (const word of words) {
    if (!Array.isArray(word) || typeof word[0] !== 'number' || typeof word[1] !== 'number') {
      return null;
    }
    times.push([word[0], word[1]]);
  }
  let binary: string;
  try {
    binary = atob(audio);
  } catch {
    return null;
  }
  const sound = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) sound[i] = binary.charCodeAt(i);
  return { lang: lang.slice(0, 12), text, seconds, words: times, sound };
}

const wordsOf = (text: string): string[] => text.split(/\s+/).filter(Boolean);

/**
 * What a speaker gave, if it can be shown with the answer it was asked for: the same
 * words in the same language, and for every word a time that lies within the sound and
 * never before the word in front of it. Anything else is not played: the captions would
 * say one thing and the voice another, or stand still.
 */
export function fitting(spoken: Spoken | null, text: string, lang: string): Spoken | null {
  if (!spoken || !(spoken.seconds > 0 && spoken.seconds < 600)) return null;
  if (spoken.lang.slice(0, 2).toLowerCase() !== lang.slice(0, 2).toLowerCase()) return null;
  const asked = wordsOf(text);
  const said = wordsOf(spoken.text);
  if (said.length !== spoken.words.length || said.length !== asked.length) return null;
  if (said.some((word, i) => word !== asked[i])) return null;
  let before = 0;
  for (const [start, end] of spoken.words) {
    if (!Number.isFinite(start) || !Number.isFinite(end)) return null;
    if (start < before || end < start || end > spoken.seconds + 0.5) return null;
    before = start;
  }
  return { ...spoken, text: said.join(' ') };
}

const round = (seconds: number): number => Math.round(seconds * 100) / 100;

/**
 * The line for what was said: captions of two or three words that start with their first
 * word and never reach across a comma or a full stop, and the figures named in `steps`
 * one after the other, spread over the time the first `answerWords` words take (the
 * rest, such as a question after the answer, is said once the last figure is up).
 */
export function timedLine(
  spoken: Spoken,
  steps: readonly string[] = [],
  answerWords = spoken.words.length,
  anchors?: readonly Anchor[],
): SpokenLine {
  const words = spoken.text.split(' ').filter(Boolean);
  const cues: Cue[] = [];
  let group: string[] = [];
  let startedAt = 0;
  words.forEach((word, i) => {
    if (!group.length) startedAt = spoken.words[i][0];
    group.push(word);
    const ends = /[,.;:?!]$/.test(word) && !/^[\d.,’']+$/.test(words[i + 1] ?? 'x');
    if (group.length === MAX_WORDS || ends || i === words.length - 1) {
      cues.push({ at: round(Math.max(0, startedAt)), text: group.join(' ') });
      group = [];
    }
  });
  if (anchors?.length) {
    // Each figure comes up just before the sentence that speaks of it. A place in the text
    // is the word that starts there: the service keeps the words and their order.
    const marks = anchoredMarks(anchors, (position) => {
      const index = spoken.text.slice(0, position).split(' ').filter(Boolean).length;
      // A place after the last word is the end of the sound.
      return spoken.words[index]?.[0] ?? spoken.seconds;
    });
    return {
      lang: spoken.lang,
      text: spoken.text,
      seconds: round(Math.max(spoken.seconds, lastSeen(marks))),
      cues,
      marks,
    };
  }
  const last = Math.min(answerWords, spoken.words.length) - 1;
  const answered = last >= 0 ? spoken.words[last][1] : 0;
  const each = steps.length ? Math.max(STEP_SECONDS, answered / steps.length) : 0;
  const marks: FigureMark[] = steps.map((figure, i) => ({ at: round(i * each), figure }));
  return {
    lang: spoken.lang,
    text: spoken.text,
    // The last figure is seen for a moment, also where the voice is done before it.
    seconds: round(
      Math.max(spoken.seconds, steps.length ? (steps.length - 1) * each + STEP_SECONDS : 0),
    ),
    cues,
    marks,
  };
}
