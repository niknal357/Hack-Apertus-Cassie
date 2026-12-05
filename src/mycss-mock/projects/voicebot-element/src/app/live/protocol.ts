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

export interface ErrorMessage {
  type: 'error';
  turn: number | null;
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
