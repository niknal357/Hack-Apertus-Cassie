// Writes projects/voicebot-element/src/app/orb/figures/icons.data.ts: the outlines of the
// pictograms the orb can turn into, taken from Ionicons (the icon set of Ionic, MIT licence).
//
// Run it again after changing the list below or updating Ionicons:  npm run icons
import { readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const ionicons = join(root, 'node_modules', 'ionicons');
const target = join(root, 'projects/voicebot-element/src/app/orb/figures/icons.data.ts');

// Our name for the pictogram (what it means in a health insurance conversation) and the
// Ionicons drawing used for it. The names are the public ones; the drawings may change.
const ICONS = {
  insurance: 'shield-checkmark',
  protection: 'umbrella',
  health: 'heart',
  checkup: 'fitness',
  pulse: 'pulse',
  doctor: 'medkit',
  medical: 'medical',
  treatment: 'bandage',
  fever: 'thermometer',
  lab: 'flask',
  hospital: 'bed',
  clinic: 'business',
  pharmacy: 'storefront',
  home: 'home',
  phone: 'call',
  video: 'videocam',
  app: 'phone-portrait',
  chat: 'chatbubbles',
  letter: 'mail',
  document: 'document-text',
  bill: 'receipt',
  calculator: 'calculator',
  calendar: 'calendar',
  time: 'time',
  waiting: 'hourglass',
  money: 'cash',
  wallet: 'wallet',
  card: 'card',
  person: 'person',
  family: 'people',
  body: 'body',
  accessibility: 'accessibility',
  sport: 'bicycle',
  fitness: 'barbell',
  nutrition: 'nutrition',
  nature: 'leaf',
  accident: 'car',
  travel: 'airplane',
  abroad: 'globe',
  glasses: 'glasses',
  eye: 'eye',
  hearing: 'ear',
  education: 'school',
  work: 'briefcase',
  place: 'location',
  privacy: 'lock-closed',
  yes: 'checkmark-circle',
  question: 'help-circle',
  warning: 'alert-circle',
  info: 'information-circle',
  extra: 'add-circle',
  up: 'arrow-up-circle',
  down: 'arrow-down-circle',
  change: 'sync-circle',
  happy: 'happy',
  star: 'star',
  bonus: 'gift',
  'adult-man': 'man',
  'adult-woman': 'woman',
  'id-card': 'id-card',
  fingerprint: 'finger-print',
  key: 'key',
  unlocked: 'lock-open',
  documents: 'documents',
  clipboard: 'clipboard',
  folder: 'folder',
  news: 'newspaper',
  'mail-open': 'mail-open',
  send: 'paper-plane',
  camera: 'camera',
  print: 'print',
  download: 'download',
  upload: 'cloud-upload',
  delete: 'trash',
  price: 'pricetag',
  discounts: 'pricetags',
  statistics: 'stats-chart',
  shares: 'pie-chart',
  cancel: 'close-circle',
  partial: 'remove-circle',
  stop: 'stop-circle',
  timer: 'timer',
  alarm: 'alarm',
  stopwatch: 'stopwatch',
  notice: 'notifications',
  announcement: 'megaphone',
  bus: 'bus',
  boat: 'boat',
  footsteps: 'footsteps',
  flag: 'flag',
  map: 'map',
  directions: 'navigate',
  compass: 'compass',
  world: 'earth',
  language: 'language',
  repair: 'construct',
  settings: 'settings',
  laptop: 'laptop',
  desktop: 'desktop',
  tablet: 'tablet-portrait',
  cart: 'cart',
  bag: 'bag',
  basket: 'basket',
  ticket: 'ticket',
  shield: 'shield',
  eyedrop: 'eyedrop',
  water: 'water',
  sun: 'sunny',
  night: 'moon',
  flower: 'flower',
  ribbon: 'ribbon',
  approval: 'thumbs-up',
  enrol: 'person-add',
  unenrol: 'person-remove',
  profile: 'person-circle',
  group: 'people-circle',
};

const number = (text, name) => {
  const value = Number(text ?? 0);
  if (!Number.isFinite(value)) throw new Error(`Bad ${name}`);
  return value;
};
const attribute = (tag, name) => new RegExp(`\\s${name}="([^"]*)"`).exec(tag)?.[1];

/** The filled shapes of one Ionicons drawing, each as SVG path data in the 512 x 512 box. */
function shapes(file) {
  const svg = readFileSync(file, 'utf8');
  if (!svg.includes('viewBox="0 0 512 512"')) throw new Error(`${file}: unexpected viewBox`);
  const paths = [];
  for (const [tag, element] of svg.matchAll(/<([a-zA-Z]+)\b[^>]*>/g)) {
    if (element === 'svg') continue;
    if (attribute(tag, 'fill') === 'none') {
      // Only a filled drawing can be used. An unfilled part with a stroke would be lost.
      if (attribute(tag, 'stroke') || /stroke/.test(attribute(tag, 'style') ?? ''))
        throw new Error(`${file}: has stroked parts; pick a filled drawing`);
      continue;
    }
    if (element === 'path') {
      paths.push(attribute(tag, 'd'));
    } else if (element === 'circle' || element === 'ellipse') {
      const cx = number(attribute(tag, 'cx'), 'cx'),
        cy = number(attribute(tag, 'cy'), 'cy');
      const rx = number(attribute(tag, element === 'circle' ? 'r' : 'rx'), 'radius'),
        ry = number(attribute(tag, element === 'circle' ? 'r' : 'ry'), 'radius');
      paths.push(`M${cx - rx} ${cy}a${rx} ${ry} 0 1 0 ${2 * rx} 0a${rx} ${ry} 0 1 0 ${-2 * rx} 0z`);
    } else if (element === 'rect' && !attribute(tag, 'rx')) {
      const x = number(attribute(tag, 'x'), 'x'),
        y = number(attribute(tag, 'y'), 'y');
      const w = number(attribute(tag, 'width'), 'width'),
        h = number(attribute(tag, 'height'), 'height');
      paths.push(`M${x} ${y}h${w}v${h}h${-w}z`);
    } else {
      throw new Error(`${file}: <${element}> is not supported`);
    }
  }
  if (!paths.length || paths.some((d) => !d)) throw new Error(`${file}: no filled shapes found`);
  return paths;
}

const version = JSON.parse(readFileSync(join(ionicons, 'package.json'), 'utf8')).version;
const lines = Object.entries(ICONS).map(
  ([name, source]) =>
    `  ${/^[a-z]+$/.test(name) ? name : `'${name}'`}: ${JSON.stringify(
      shapes(join(ionicons, 'dist', 'svg', `${source}.svg`)),
    )},`,
);

writeFileSync(
  target,
  `/*!
 * Pictogram outlines from Ionicons ${version} (https://ionic.io/ionicons), the icon set of Ionic.
 * Copyright (c) 2015-present Ionic (http://ionic.io/). MIT licence, see NOTICE.md.
 */
// Generated by scripts/make-orb-icons.mjs. Do not edit: change the list there and run "npm run icons".
// Each pictogram is a list of filled shapes as SVG path data in a 512 x 512 box.
// prettier-ignore
export const ICON_SHAPES = {
${lines.join('\n')}
} as const satisfies Record<string, readonly string[]>;
`,
);
console.log(`Wrote ${lines.length} pictograms to ${target}`);
