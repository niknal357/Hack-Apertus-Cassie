export type AssistantMode = 'claude' | 'apertus';

export type VoiceOrbState = 'idle' | 'listening' | 'thinking' | 'speaking';

export interface HelloMessage {
  type: 'hello';
}

export interface IntroMessage {
  type: 'intro';
  text: string;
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
  text: string;
  audio: string | null;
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
}

export interface FlowNode {
  label: string;
  value: string;
  kind?: 'franchise' | 'copay' | 'insurer' | 'other' | string;
}

export interface FlowCard {
  type: 'flow';
  title?: string;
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
  role: 'empty' | 'user' | 'assistant';
  userText: string;
  words: CaptionWord[];
  activeWordId: number | null;
}

export interface CaptionEntry {
  id: number;
  role: 'user' | 'assistant';
  text: string;
  layer?: 'fast' | 'deep' | string;
}
