export type AssistantMode = 'claude' | 'apertus';

/** Protocol v2: which backend engine answers. `legacy` = 8B phrase + 70B answer (Standard German, ElevenLabs);
 *  `harness` = css_harness + dialect voice (bridge.py). */
export type EngineName = 'legacy' | 'harness';
export type Dialect = 'ag' | 'be' | 'bs' | 'gr' | 'lu' | 'sg' | 'vs' | 'zh';
export const DIALECTS: Dialect[] = ['ag', 'be', 'bs', 'gr', 'lu', 'sg', 'vs', 'zh'];

export type VoiceOrbState = 'idle' | 'listening' | 'thinking' | 'speaking';

export interface HelloMessage {
  type: 'hello';
}

export interface IntroMessage {
  type: 'intro';
  text: string;
  /** Every sentence the sound says, where that is more than `text`. */
  spoken?: string;
  audio: string | null;
}

export type IntroPhase = 'idle' | 'centered' | 'docked';

export interface ReadyModeInfo {
  fast?: string;
  deep?: string;
}

export interface ReadyMessage {
  type: 'ready';
  modes?: {
    claude?: ReadyModeInfo;
    apertus?: ReadyModeInfo;
    [key: string]: ReadyModeInfo | undefined;
  };
  stt?: string;
  tts?: string;
  mode?: string;
  engine?: EngineName;
  engines?: EngineName[];
  dialect?: Dialect;
}

export interface TranscriptMessage {
  type: 'transcript';
  turn: number;
  text: string;
  lang?: string;
}

export interface StatusMessage {
  type: 'status';
  turn: number;
  step?: string;
  text: string;
}

export interface SayMessage {
  type: 'say';
  turn: number;
  layer?: 'fast' | 'deep' | string;
  seq?: number;
  /** what is spoken (dialect with the harness engine) */
  text: string;
  /** Standard German of the same sentence (harness engine), the authoritative wording */
  text_de?: string;
  /** 'audio/wav' (dialect voice) or 'audio/mpeg' (ElevenLabs) */
  mime?: string;
  audio: string | null;
  last?: boolean;
}

export interface FillerClip {
  id: string;
  text: string;
  mime?: string;
  audio: string;
}

/** Sent once after `ready` and after a dialect change. Kinds: ack, think, calc, handover. */
export interface FillersMessage {
  type: 'fillers';
  dialect?: string;
  clips: Record<string, FillerClip[]>;
}

/** Suggested commit hold after a snapshot's transcript. */
export interface EndpointMessage {
  type: 'endpoint';
  turn: number;
  hold_ms: number;
}

/** Play a filler of this kind now, if nothing is playing and no `say` of the turn has arrived. */
export interface FillerMessage {
  type: 'filler';
  turn: number;
  kind: string;
}

/** Stop the turn's audio now. */
export interface CancelMessage {
  type: 'cancel';
  turn: number;
  /** with reason "late_guard": queued sentences with seq >= from_seq are dropped */
  from_seq?: number;
  /** "late_guard" = later sentences of the turn (the handover) still play; "" = drop the whole turn */
  reason?: string;
}

export interface CostSplitPart {
  label: string;
  amount: number;
  kind?: 'franchise' | 'copay' | 'insurer' | 'other' | string;
}

export interface CostSplitCard {
  type: 'cost_split';
  title?: string;
  total: number;
  currency?: string;
  parts: CostSplitPart[];
  note?: string;
  [key: string]: unknown;
}

export interface ProgressItem {
  label: string;
  value: number;
  max: number;
  unit?: string;
}

export interface ProgressCard {
  type: 'progress';
  title?: string;
  items: ProgressItem[];
  [key: string]: unknown;
}

export interface KeyFactItem {
  label: string;
  value: string | number;
}

export interface KeyFactsCard {
  type: 'key_facts';
  title?: string;
  /** The pictogram that goes with the facts (a name of the orb's pictograms). */
  icon?: string;
  facts: KeyFactItem[];
  [key: string]: unknown;
}

export interface StepItem {
  title: string;
  text?: string;
}

export interface StepsCard {
  type: 'steps';
  title?: string;
  steps: StepItem[];
  [key: string]: unknown;
}

export interface ComparisonCard {
  type: 'comparison';
  title?: string;
  columns: string[];
  rows: (string | number)[][];
  [key: string]: unknown;
}

export interface InfoCard {
  type: 'info';
  title?: string;
  body?: string;
  [key: string]: unknown;
}

export interface SourceItem {
  title: string;
  snippet?: string;
  /** The page where the source can be read. */
  url?: string;
}

export interface FlowNode {
  label: string;
  value: string;
  kind?: 'franchise' | 'copay' | 'insurer' | 'other' | string;
  /** The node's pictogram (a name of the orb's pictograms); without it the `kind` picks one. */
  icon?: string;
}

export interface FlowCard {
  type: 'flow';
  title?: string;
  /** `false`: the nodes stand side by side, they are not steps one after the other. */
  arrows?: boolean;
  nodes: FlowNode[];
  [key: string]: unknown;
}

export interface SourcesCard {
  type: 'sources';
  title?: string;
  items: SourceItem[];
  [key: string]: unknown;
}

export interface LineChartSeries {
  label: string;
  /** one value per entry of LineChartCard.x */
  values: number[];
}

export interface LineChartMarker {
  x: number;
  label?: string;
}

/** Lines over a numeric x axis (x is ascending but not evenly spaced). All numbers come from the backend. */
export interface LineChartCard {
  type: 'line_chart';
  title?: string;
  x_label?: string;
  y_label?: string;
  unit?: string;
  x: number[];
  series: LineChartSeries[];
  markers?: LineChartMarker[];
  note?: string;
  [key: string]: unknown;
}

/** The call goes to a person. `reason` "emergency" means 144, "medical" a doctor or the medical line. */
export interface HandoverCard {
  type: 'handover';
  title?: string;
  reason?: 'emergency' | 'medical' | string;
  [key: string]: unknown;
}

/** CSS's phone numbers are never said: the screen opens CSS's own contact options instead. */
export interface ContactCard {
  type: 'contact';
  [key: string]: unknown;
}

export interface GenericCard {
  type: string;
  title?: string;
  body?: string;
  [key: string]: unknown;
}

export type StageCard =
  | CostSplitCard
  | ProgressCard
  | KeyFactsCard
  | FlowCard
  | StepsCard
  | ComparisonCard
  | InfoCard
  | SourcesCard
  | LineChartCard
  | HandoverCard
  | ContactCard
  | GenericCard;

export interface UiMessage {
  type: 'ui';
  turn: number;
  replace?: boolean;
  cards: StageCard[];
}

export interface DoneMessage {
  type: 'done';
  turn: number;
}

/**
 * Only with DIALECT_ID=1: the voice now speaks `dialect`, the dialect heard most in the caller's German turns so
 * far (`previous` was the one in use). Already switched on the server, in the same conversation: nothing to ask.
 */
export interface DialectHeardMessage {
  type: 'dialect_heard';
  turn: number;
  dialect: Dialect;
  previous: Dialect;
  confidence: number;
  switch: 'auto';
}

export interface ErrorMessage {
  type: 'error';
  turn: number | null;
  /** What went wrong, for the element: "stt_failed", "busy", "engine_unavailable" (others are possible). */
  code?: string;
  message: string;
}

export type ServerMessage =
  | ReadyMessage
  | IntroMessage
  | TranscriptMessage
  | StatusMessage
  | SayMessage
  | FillersMessage
  | EndpointMessage
  | FillerMessage
  | CancelMessage
  | UiMessage
  | DoneMessage
  | DialectHeardMessage
  | ErrorMessage;

export interface CaptionWord {
  id: number;
  text: string;
  layer?: 'fast' | 'deep' | string;
}

export interface CaptionStripState {
  resetKey: number;
  role: 'empty' | 'assistant';
  words: CaptionWord[];
  activeWordId: number | null;
}

export interface CaptionEntry {
  id: number;
  role: 'user' | 'assistant';
  text: string;
  layer?: 'fast' | 'deep' | string;
}

// ------------------------------------------------------------------ rules of the link

/** The server takes at most 60 s of audio per utterance (demo-one/backend/main.py, decode_wav). */
export const MAX_UTTERANCE_SECONDS = 60;
/** That limit in microphone frames: 16 kHz, 512 samples (32 ms) a frame. */
export const MAX_UTTERANCE_FRAMES = Math.floor((MAX_UTTERANCE_SECONDS * 16000) / 512);

/** Adds a frame unless the utterance is full. False when it is full: the frame was not added. */
export function appendFrame(frames: Float32Array[], frame: Float32Array, max = MAX_UTTERANCE_FRAMES): boolean {
  if (frames.length >= max) {
    return false;
  }
  frames.push(frame);
  return true;
}

/**
 * One utterance made of two (the caller went on after a commit): the earlier frames, then the later ones, up to
 * `max`. As for a single utterance the beginning is kept and the rest dropped. `full`: something was dropped.
 * A later utterance starts with the microphone's last ~300 ms (its pre-roll), which may be frames the earlier one
 * already holds (the very same objects): those are taken once, so no sound is heard twice at the seam.
 */
export function mergeFrames<T>(earlier: T[], later: T[], max = MAX_UTTERANCE_FRAMES): { frames: T[]; full: boolean } {
  const held = new Set(earlier);
  const all = [...earlier, ...later.filter((f) => !held.has(f))];
  return { frames: all.slice(0, max), full: all.length > max };
}

export const RECONNECT_FIRST_MS = 1000;
export const RECONNECT_MAX_MS = 15000;
export const RECONNECT_JITTER = 0.3;

/**
 * Cassie is in the middle of her answer: a sentence plays, or the next one is still coming (the play queue can run
 * dry between two sentences while the server translates and voices the next). Speech then gets the talk-over check
 * (duck, cut only on real speech); outside an answer it cuts at once.
 */
export function midAnswer(playingAnswer: boolean, answerStarted: boolean, moreToCome: boolean): boolean {
  return playingAnswer || (answerStarted && moreToCome);
}

/**
 * How long to wait before the next try to reach the voice service: 1 s, 2 s, 4 s ... at most 15 s,
 * each spread by up to 30 % either way (never above 15 s) so that many browsers do not come back at the same moment.
 * `attempt` counts the tries since the last time the service answered (0 = the first).
 */
export function reconnectDelayMs(attempt: number, random: () => number = Math.random): number {
  const base = Math.min(RECONNECT_MAX_MS, RECONNECT_FIRST_MS * 2 ** Math.max(0, Math.min(attempt, 10)));
  const spread = 1 + RECONNECT_JITTER * (2 * random() - 1);
  // never longer than the cap: at the cap the spread only shortens the wait
  return Math.round(Math.min(RECONNECT_MAX_MS, base * spread));
}

/**
 * The `config` message. Mode, engine and dialect go only when chosen in this browser; otherwise the
 * server's own settings apply (a fresh browser must not switch the server's model or engine).
 * `playback: true`: this element reports when each `say` really starts and ends (`playback` messages), so the
 * server must not guess it from the time it sent the sentence: a sentence may wait here while the caller goes on.
 */
export function configMessage(chosen: {
  mode?: AssistantMode;
  engine?: EngineName;
  dialect?: Dialect;
  profile?: string;
}): Record<string, string | boolean> {
  const msg: Record<string, string | boolean> = { type: 'config', playback: true };
  if (chosen.mode) {
    msg['mode'] = chosen.mode;
  }
  if (chosen.engine) {
    msg['engine'] = chosen.engine;
  }
  if (chosen.dialect) {
    msg['dialect'] = chosen.dialect;
  }
  if (chosen.profile) {
    msg['profile_token'] = chosen.profile;
  }
  return msg;
}

/**
 * The filler clip to play: one not used among the last `recent` ids, else the one used longest ago.
 * A kind with a single clip (the ack is only "Mhm") always gives that clip.
 */
export function pickFiller<T extends { id: string }>(clips: readonly T[], recent: readonly string[]): T | null {
  if (!clips.length) {
    return null;
  }
  return (
    clips.find((c) => !recent.includes(c.id)) ??
    [...clips].sort((a, b) => recent.indexOf(a.id) - recent.indexOf(b.id))[0]
  );
}
