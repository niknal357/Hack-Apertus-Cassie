/**
 * The captions of the live conversation. They show what the assistant says, a few words at a
 * time, and nothing else: what the customer said is never put on the screen.
 */
import type { CaptionStripState } from './protocol';

/** The most words of a caption, as with the recorded voice. */
export const LIVE_CAPTION_WORDS = 3;

/** A caption: its words, and a number that changes whenever the words do. */
export interface LiveCaption {
  at: number;
  text: string;
}

/** The words the assistant is saying right now, at most three; `null` while it says none. */
export function spokenCaption(state: CaptionStripState, speaking: boolean): LiveCaption | null {
  if (state.role !== 'assistant' || !speaking) return null;
  const at = state.words.findIndex((word) => word.id === state.activeWordId);
  if (at < 0) return null;
  const chunk = Math.floor(at / LIVE_CAPTION_WORDS);
  const start = chunk * LIVE_CAPTION_WORDS;
  return {
    at: state.resetKey * 1000 + chunk,
    text: state.words
      .slice(start, start + LIVE_CAPTION_WORDS)
      .map((word) => word.text)
      .join(' '),
  };
}
