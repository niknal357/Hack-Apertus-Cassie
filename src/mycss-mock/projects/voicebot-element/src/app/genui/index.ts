/**
 * The generative UI of the voice assistant: the language model writes a few lines of
 * UIDL, the element works out every amount and turns the orb into the figures.
 *
 *   const genui = new GenUi('de');
 *   const turn = genui.fromReply(said) ?? genui.fromModel(request, answer, panel);
 *   turn.scene   // the figures for the orb, step by step
 *   turn.say     // what the assistant says; turn.question: what it asks next
 */
export { type Assistant, type AssistantOptions, httpAssistant } from './assistant';
export { type ModelRequest, type Said, type Turn, GenUi, twoSentences } from './engine';
export {
  type BillSplit,
  type Numbers,
  type Slot,
  type YearSoFar,
  CAP,
  RATE,
  money,
  num,
  plain,
  splitBill,
  yearSoFar,
} from './maths';
export {
  type Mode,
  type Scene,
  type SceneStep,
  NEEDS,
  billScene,
  billSteps,
  caseScene,
  factorsScene,
  askStep,
  handoverStep,
  lastingStep,
  timelineScene,
  yearScene,
} from './scenes';
export { digitize, numbersIn, saidNumbers, wordNumber } from './spoken-numbers';
export {
  type Lang,
  type Part,
  type Texts,
  LANGS,
  SOURCES,
  SOURCE_LINKS,
  TEXTS,
  guessLang,
  said,
} from './texts';
export { type UidlNode, collect, parseUidl } from './uidl';
