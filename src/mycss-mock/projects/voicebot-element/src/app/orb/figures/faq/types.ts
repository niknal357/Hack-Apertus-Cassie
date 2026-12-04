import type { ExampleLocale, StoryStep } from '../examples';

export type { ExampleLocale, StoryStep };
export type Localized = Record<ExampleLocale, string>;
export type TopicId =
  | 'deductible'
  | 'costshare'
  | 'premiums'
  | 'switching'
  | 'models'
  | 'coverage'
  | 'supplementary'
  | 'bills'
  | 'life'
  | 'travel';

export interface FaqEntry {
  id: string;
  question: Localized;
  steps(locale: ExampleLocale): StoryStep[];
}

export interface FaqTopic {
  id: TopicId;
  title: Localized;
  entries: FaqEntry[];
}

export function localized(de: string, fr: string, it: string, en: string): Localized {
  return { de, fr, it, en };
}

export function placeholder(locale: ExampleLocale): StoryStep[] {
  const caption = localized(
    'Diese Erklärung ist in Arbeit.',
    'Cette explication est en préparation.',
    'Questa spiegazione è in preparazione.',
    'This explanation is in preparation.',
  )[locale];
  return [{ seconds: 4, cue: { kind: 'icon', name: 'question', caption } }];
}
