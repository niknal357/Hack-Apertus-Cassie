/**
 * Where the answers come from: the backend that asks the language model.
 *
 * For one question the element asks twice, in parallel: for the short spoken answer and
 * for the panel in UIDL. Both arrive as a stream of text. The protocol is that of the
 * generative UI demo (gen-ui/demo/server.mjs on the branch gen-ui-demo): a POST with
 * `{ text, history, lang }` to `api/answer` and `api/panel`, answered line by line with
 * `{"t":"d","c":"…"}` for a piece of text, `{"t":"done"}` at the end and
 * `{"t":"err","msg":"…"}` for a failure. A Java backend offers the same two addresses.
 */
import { type ModelRequest, twoSentences } from './engine';

export interface Assistant {
  /** The spoken answer: a sentence or two. */
  answer(request: ModelRequest, signal: AbortSignal): Promise<string>;
  /** The panel: UIDL lines. */
  panel(request: ModelRequest, signal: AbortSignal): Promise<string>;
}

/** More text than this is not read from one stream. */
const MOST = 20_000;
/** One event is a line of at most this many characters. A longer one is not from this protocol. */
const MOST_LINE = 65_536;
/** A backend that has not finished after this time is given up on. */
const MOST_MS = 30_000;

/** What a host adds to the requests, such as the headers of its login. */
export interface AssistantOptions {
  headers?: Record<string, string>;
  credentials?: RequestCredentials;
}

/**
 * Reads a stream of text events to its end, or until `enough` says so.
 * Fails if the backend reports a failure, answers with anything but success, or takes too long.
 */
async function read(
  address: string,
  request: ModelRequest,
  signal: AbortSignal,
  options: AssistantOptions,
  enough?: (text: string) => boolean,
): Promise<string> {
  const stop = new AbortController();
  const off = () => stop.abort();
  signal.addEventListener('abort', off, { once: true });
  if (signal.aborted) stop.abort();
  const late = setTimeout(off, MOST_MS);
  try {
    const response = await fetch(address, {
      method: 'POST',
      headers: { ...options.headers, 'content-type': 'application/json' },
      ...(options.credentials ? { credentials: options.credentials } : {}),
      body: JSON.stringify(request),
      signal: stop.signal,
    });
    if (!response.ok || !response.body)
      throw new Error(`The assistant answered ${response.status}.`);
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';
    let text = '';
    /** Takes one event. True once nothing more is needed. */
    const take = (line: string): boolean => {
      if (!line) return false;
      let event: { t?: unknown; c?: unknown; msg?: unknown };
      try {
        event = JSON.parse(line);
      } catch {
        return false;
      }
      if (event.t === 'err') throw new Error(String(event.msg ?? 'The assistant failed.'));
      if (event.t === 'done') return true;
      if (event.t === 'd' && typeof event.c === 'string') {
        text = (text + event.c).slice(0, MOST);
        return text.length >= MOST || !!enough?.(text);
      }
      return false;
    };
    for (;;) {
      const { value, done } = await reader.read();
      buffer += decoder.decode(value, { stream: !done });
      let end: number;
      while ((end = buffer.indexOf('\n')) >= 0) {
        const line = buffer.slice(0, end).trim();
        buffer = buffer.slice(end + 1);
        if (take(line)) return text;
      }
      if (buffer.length > MOST_LINE) throw new Error('The assistant sent a line that is too long.');
      if (done) {
        // The last event may come without a line break after it.
        take(buffer.trim());
        return text;
      }
    }
  } finally {
    clearTimeout(late);
    signal.removeEventListener('abort', off);
    // Nothing more is needed from this stream, whether it was read to its end or not.
    stop.abort();
  }
}

/** The assistant behind a web address, such as `/` for the same site or `https://…/voicebot/`. */
export function httpAssistant(base: string, options: AssistantOptions = {}): Assistant {
  const root = base.endsWith('/') ? base : `${base}/`;
  return {
    // The answer is cut after its second sentence: no need to wait for more.
    answer: (request, signal) =>
      read(`${root}api/answer`, request, signal, options, (text) => twoSentences(text).cut),
    panel: (request, signal) => read(`${root}api/panel`, request, signal, options),
  };
}
