/**
 * The orb's figure library: everything needed to turn a cue into a figure.
 *
 *   const figure = figureFromCue({ kind: 'amount', text: 'CHF 300', icon: 'health' });
 *   field.show(figure, time);   // the orb turns into it
 *   field.show(null, time);     // and back
 */
import { type OrbFigure, buildFigure } from './figure';
import { readFigureSpec } from './spec';

export {
  type ExampleLocale,
  type StoryName,
  type StoryStep,
  STORY_NAMES,
  exampleStory,
} from './examples';
export {
  type FigureLabel,
  type OrbFigure,
  CAPTION_Y,
  FIGURE_BUDGET,
  FIGURE_REACH,
  buildFigure,
  keepTogether,
} from './figure';
export { type FigureDot, type Tone, Ink, SPREAD } from './ink';
export {
  type Emphasis,
  type FigureKind,
  type FigureMark,
  type IconName,
  type OrbFigureSpec,
  ICON_NAMES,
  LIMITS,
  readFigureSpec,
} from './spec';

/**
 * Checks a cue from outside (an object or JSON text) and lays it out.
 * Returns `null` for nothing, or for a cue that cannot be shown.
 */
export function figureFromCue(cue: unknown): OrbFigure | null {
  const spec = readFigureSpec(cue);
  if (!spec) return null;
  const figure = buildFigure(spec);
  // A figure of nothing would make the orb vanish: then the orb stays.
  return figure.dots.length ? figure : null;
}
