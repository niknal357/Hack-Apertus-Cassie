export type AssistantMode = 'claude' | 'apertus';

export type VoiceOrbState = 'idle' | 'listening' | 'thinking' | 'speaking';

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

export interface SourcesCard {
  type: 'sources';
  title?: string;
  items: SourceItem[];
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
  | StepsCard
  | ComparisonCard
  | InfoCard
  | SourcesCard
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
  | TranscriptMessage
  | StatusMessage
  | SayMessage
  | UiMessage
  | DoneMessage
  | ErrorMessage;

export interface CaptionEntry {
  id: number;
  role: 'user' | 'assistant';
  text: string;
  layer?: 'fast' | 'deep' | string;
}
