/**
 * The voice assistant's orb: a ball of water made of small blobs in the CSS
 * logo blue.
 *
 * The blobs ride on a slowly turning sphere and are pushed around by a gentle
 * current. One broad S-shaped wave, the motif of the wave in the CSS logo,
 * travels through the ball: blobs swell as it passes and thin out behind it.
 * Every blob has its own soft, slightly irregular outline that keeps changing,
 * and no two blobs ever touch: sizes are limited each frame so that a minimum
 * gap to every neighbour is kept, also where the current pushes them together.
 *
 * Plain drawing maths with no Angular imports. The picture is a pure function
 * of `time`, built from frequencies that share no common period, so the motion
 * never visibly repeats and any moment can be drawn on its own.
 */

/** Just enough of a 2D canvas context to draw the orb (a real canvas or a test double). */
export interface OrbCanvas {
  fillStyle: string | CanvasGradient | CanvasPattern;
  beginPath(): void;
  moveTo(x: number, y: number): void;
  quadraticCurveTo(cpx: number, cpy: number, x: number, y: number): void;
  arc(x: number, y: number, radius: number, startAngle: number, endAngle: number): void;
  ellipse(
    x: number,
    y: number,
    radiusX: number,
    radiusY: number,
    rotation: number,
    startAngle: number,
    endAngle: number,
  ): void;
  closePath(): void;
  fill(): void;
}

export interface OrbFieldOptions {
  /** Number of blobs on the whole sphere; about half face the viewer at any time. */
  dots?: number;
  /** Blob colour. Defaults to the CSS logo blue. */
  color?: string;
}

/** The flat blue of the CSS logo. */
export const ORB_COLOR = '#00A4E0';
/** A moment that makes a good still picture (used when motion is reduced). */
export const ORB_STILL_TIME = 7.4;
/** Seconds from the first blob appearing to the complete orb. */
export const ORB_BUILD_SECONDS = 1.4;
/** Share of the build-up one blob takes to grow from nothing to its size. */
const BUILD_GROW = 0.36;
/**
 * How far blobs can reach beyond the body radius passed to `draw`, as a factor
 * of that radius. Size the canvas at least this much larger than the body.
 */
export const ORB_REACH = 1.38;
/** Smallest clear space between any two blobs, in body radii. */
export const ORB_GAP = 0.018;

// Blob sizes as a share of the distance between neighbouring blobs (0.5 would touch).
const REST = 0.12,
  SWELL = 0.52;
// The wave: half-width of the main ribbon, and the fainter echo beside it.
const WAVE_WIDTH = 0.28,
  ECHO = 0.34,
  ECHO_AT = 0.74,
  ECHO_WIDTH = 0.17;
/** 0 = a true sphere seen from the front (blobs crowd at the rim), 1 = evenly spread. */
const SPREAD = 0.55;
/** Speaking: outbursts come from this many overlapping voices, each with its own rhythm (seconds). */
const VOICE_PERIODS = [0.87, 1.13, 1.49, 1.93, 2.57];
/** How far an outburst pushes the rim out, in body radii, and the furthest any blob may go. */
const BURST_PUSH = 0.3,
  FURTHEST = 1.34;
/** How much the whole ball swells at full speaking energy, in body radii. */
const VOICE_SWELL = 0.03;
/** Corners of a blob outline. */
const CORNERS = 7;

const TAU = Math.PI * 2;
const GOLDEN_ANGLE = Math.PI * (3 - Math.sqrt(5));
const CORNER_COS = Array.from({ length: CORNERS }, (_, k) => Math.cos((k / CORNERS) * TAU));
const CORNER_SIN = Array.from({ length: CORNERS }, (_, k) => Math.sin((k / CORNERS) * TAU));
const smooth = (from: number, to: number, value: number) => {
  const k = Math.min(1, Math.max(0, (value - from) / (to - from)));
  return k * k * (3 - 2 * k);
};
/** Repeatable 0..1 value for a pair of whole numbers. */
const hash = (a: number, b: number) => {
  const value = Math.sin(a * 127.1 + b * 311.7) * 43758.5453;
  return value - Math.floor(value);
};
/** Small repeatable random number generator, so every orb is the same orb. */
function randomSource(seed: number) {
  let state = seed >>> 0;
  return () => {
    state = (state + 0x6d2b79f5) >>> 0;
    let n = Math.imul(state ^ (state >>> 15), 1 | state);
    n = (n + Math.imul(n ^ (n >>> 7), 61 | n)) ^ n;
    return ((n ^ (n >>> 14)) >>> 0) / 4294967296;
  };
}

/** Largest circle a blob may ask for, in body radii. */
const LARGEST = 0.07;
// Neighbour search grid over the picture, in body radii. A cell is at least as
// wide as two of the largest blobs plus the gap, so blobs that could come too
// close are always in the same or a neighbouring cell.
const GRID = 17,
  GRID_FROM = -1.4,
  GRID_CELL = 2.8 / GRID;

export class OrbField {
  readonly count: number;
  readonly color: string;
  /**
   * After `update`: blob centres in body radii (origin at the orb's centre, y
   * down) and the radius of the circle each blob stays inside. Radius 0 means
   * the blob is not shown (far side of the ball, or not yet built).
   */
  readonly x: Float32Array;
  readonly y: Float32Array;
  readonly radius: Float32Array;

  private readonly home: Float32Array;
  private readonly spacing: number;
  /** Per blob: size factor, outline wobble (two lobes, three lobes), their phases and turning speeds. */
  private readonly size: Float32Array;
  private readonly lobes: Float32Array;
  /** Per blob: when it appears during the build-up, 0..1. */
  private readonly order: Float32Array;
  private readonly chance: Float32Array;
  /** Per blob: how far it is thrown by an outburst, so a burst ends in a loose spray. */
  private readonly spray: Float32Array;
  private readonly burstAngle = new Float32Array(VOICE_PERIODS.length);
  private readonly burstPower = new Float32Array(VOICE_PERIODS.length);
  private readonly burstWidth = new Float32Array(VOICE_PERIODS.length);
  private orderedFor = Number.NaN;
  private readonly cellStart = new Int32Array(GRID * GRID + 1);
  private readonly cellFill = new Int32Array(GRID * GRID);
  private readonly cellItems: Int32Array;
  private readonly cellOf: Int32Array;
  private readonly shrink: Float32Array;
  private readonly corners = new Float64Array(CORNERS * 2);

  constructor(options: OrbFieldOptions = {}) {
    const count = Math.max(60, Math.min(3000, Math.round(options.dots ?? 600)));
    this.count = count;
    this.color = options.color ?? ORB_COLOR;
    this.x = new Float32Array(count);
    this.y = new Float32Array(count);
    this.radius = new Float32Array(count);
    this.home = new Float32Array(count * 3);
    this.size = new Float32Array(count);
    this.lobes = new Float32Array(count * 6);
    this.order = new Float32Array(count);
    this.chance = new Float32Array(count);
    this.spray = new Float32Array(count);
    this.cellItems = new Int32Array(count);
    this.cellOf = new Int32Array(count);
    this.shrink = new Float32Array(count);
    // Distance between neighbouring blobs on the unit sphere.
    this.spacing = Math.sqrt((4 * Math.PI) / count);

    const random = randomSource(20261204);
    for (let i = 0; i < count; i++) {
      // Evenly spread starting places (a golden-angle spiral from pole to pole),
      // each nudged a little so the blobs do not line up in neat rows.
      const y = 1 - (2 * (i + 0.5)) / count;
      const ring = Math.sqrt(1 - y * y);
      const turn = i * GOLDEN_ANGLE;
      const nudge = 0.06 * this.spacing;
      const hx = Math.cos(turn) * ring + (random() - 0.5) * 2 * nudge;
      const hy = y + (random() - 0.5) * 2 * nudge;
      const hz = Math.sin(turn) * ring + (random() - 0.5) * 2 * nudge;
      const length = Math.hypot(hx, hy, hz);
      this.home[i * 3] = hx / length;
      this.home[i * 3 + 1] = hy / length;
      this.home[i * 3 + 2] = hz / length;

      this.size[i] = 0.78 + 0.34 * random() * random() + 0.2 * random();
      this.lobes[i * 6] = 0.06 + 0.13 * random(); // two-lobe depth: stretches the blob
      this.lobes[i * 6 + 1] = 0.03 + 0.07 * random(); // three-lobe depth: makes it uneven
      this.lobes[i * 6 + 2] = random() * TAU;
      this.lobes[i * 6 + 3] = random() * TAU;
      this.lobes[i * 6 + 4] = (random() < 0.5 ? -1 : 1) * (0.25 + 0.45 * random());
      this.lobes[i * 6 + 5] = (random() < 0.5 ? -1 : 1) * (0.3 + 0.6 * random());
      this.chance[i] = random();
      this.spray[i] = 0.6 + 0.9 * random() * random();
    }
  }

  /**
   * Works out every blob for the moment `time` (seconds).
   *
   * `build` is the time in seconds since the first blob began to appear; leave
   * it out for the complete orb. A negative `build` gives an empty picture.
   *
   * `energy` (0..1) is how much the orb is speaking: 0 is the calm idle orb, 1
   * adds irregular outbursts that push out past the outline and fall back.
   * Change it gradually; the picture follows it without a jump.
   *
   * `tall` and `taper` draw the ball out of shape, for when it is moved. `tall` is its
   * height as a factor of the round ball (above 1 drawn out long, below 1 pressed flat);
   * its width changes the other way. `taper` makes its lower end thinner and its upper end
   * fuller (negative: the other way round), the shape of a drop that is drawn upward.
   */
  update(time: number, build = Number.POSITIVE_INFINITY, energy = 0, tall = 1, taper = 0): void {
    const lively = Math.min(1, Math.max(0, energy));
    const height = Math.min(2.4, Math.max(0.5, tall));
    if (build >= ORB_BUILD_SECONDS) {
      this.place(time, 1, lively, height, taper);
    } else {
      // Blobs appear in an order fixed at the moment the build-up began.
      const start = time - build;
      if (!(Math.abs(start - this.orderedFor) < 0.001)) this.arrange(start);
      this.place(time, Math.max(0, build) / ORB_BUILD_SECONDS, lively, height, taper);
    }
    this.separate();
  }

  /** Scattered first appearances near the middle, spreading to the rim. */
  private arrange(start: number): void {
    this.place(start, 1, 0);
    const { count, order, chance, x, y } = this;
    const raw = new Float32Array(count);
    for (let i = 0; i < count; i++)
      raw[i] = 0.6 * chance[i] + 0.4 * Math.min(1, Math.hypot(x[i], y[i]));
    const byTurn = Array.from({ length: count }, (_, i) => i).sort((a, b) => raw[a] - raw[b]);
    // Evenly spaced turns from the first blob (0) to the last (1), a little sparser at the start.
    for (let n = 0; n < count; n++) order[byTurn[n]] = Math.pow(n / (count - 1), 0.85);
    this.orderedFor = start;
  }

  /** Positions and wished-for sizes, before neighbours are taken into account. */
  private place(time: number, built: number, energy: number, tall = 1, taper = 0): void {
    const t = time;
    // A ball that grows taller grows thinner, and by a little more than would keep its
    // area: drawn out long it reads as squeezed from the sides.
    const wide = Math.pow(tall, -1.1);
    const bent = tall !== 1 || taper !== 0;
    // Speaking: each voice fires short outbursts at its own pace, in a new
    // direction and strength every time, and sometimes stays silent.
    let bursts = 0,
      loud = 0;
    if (energy > 0.001) {
      for (let v = 0; v < VOICE_PERIODS.length; v++) {
        const clock = t / VOICE_PERIODS[v] + v * 0.37;
        const turn = Math.floor(clock);
        if (hash(turn, v) < 0.24) continue;
        const along = (clock - turn) / (0.7 + 0.28 * hash(turn, v + 11));
        if (along >= 1) continue;
        // Quick out, slower back.
        const swing = smooth(0, 0.36, along) * (1 - smooth(0.36, 1, along));
        const power = energy * swing * (0.5 + 0.5 * hash(turn, v + 37));
        this.burstAngle[bursts] = hash(turn, v + 23) * TAU;
        this.burstPower[bursts] = power;
        this.burstWidth[bursts] = 0.3 + 0.28 * hash(turn, v + 41);
        if (power > loud) loud = power;
        bursts++;
      }
    }
    // The ball turns slowly about an axis that itself sways.
    const yaw = 0.12 * t + 0.25 * Math.sin(0.19 * t);
    const pitch = 0.42 + 0.2 * Math.sin(0.083 * t + 0.6);
    const roll = 0.16 * Math.sin(0.061 * t + 2.1);
    const cy = Math.cos(yaw),
      sy = Math.sin(yaw);
    const cp = Math.cos(pitch),
      sp = Math.sin(pitch);
    const cr = Math.cos(roll),
      sr = Math.sin(roll);

    // The wave: its tilt, height, S-bend and travel all drift at their own pace.
    const tilt = -0.2 + 0.24 * Math.sin(0.057 * t + 1.3);
    const ct = Math.cos(tilt),
      st = Math.sin(tilt);
    const bend = 0.3 + 0.08 * Math.sin(0.131 * t);
    const wander = 0.12 * Math.sin(0.149 * t) + 0.06 * Math.sin(0.283 * t + 1);
    const slide = 0.42 * t;
    // The ball breathes, and swells a little with the voice.
    const breath =
      1 +
      0.016 * Math.sin(0.83 * t) +
      0.01 * Math.sin(0.37 * t + 1.7) +
      0.025 * loud +
      VOICE_SWELL * energy;
    // While the orb builds up, the wave rises with it.
    const rise = 0.2 + 0.8 * smooth(0.3, 1, built);
    const grow = 1 - BUILD_GROW;

    const { home, x, y, radius, size, order, spacing, spray, burstAngle, burstPower, burstWidth } =
      this;
    for (let i = 0; i < this.count; i++) {
      let px = home[i * 3],
        py = home[i * 3 + 1],
        pz = home[i * 3 + 2];
      // Turn: yaw about the vertical, then pitch toward the viewer, then roll.
      let a = px * cy + pz * sy,
        b = -px * sy + pz * cy;
      px = a;
      pz = b;
      a = py * cp - pz * sp;
      b = py * sp + pz * cp;
      py = a;
      pz = b;
      a = px * cr - py * sr;
      b = px * sr + py * cr;
      px = a;
      py = b;

      // Current: broad slow eddies that carry the blobs sideways, so they flow
      // like water instead of turning as one rigid shell.
      px +=
        0.15 * Math.sin(1.5 * py + 0.9 * pz + 0.37 * t) +
        0.05 * Math.sin(2.9 * pz - 1.9 * px - 0.29 * t + 1.9);
      py +=
        0.15 * Math.sin(1.4 * px - 1.1 * pz + 0.31 * t + 4.2) +
        0.05 * Math.sin(2.7 * px + 2.1 * py + 0.23 * t + 0.7);
      pz += 0.13 * Math.sin(1.6 * px + 1.2 * py - 0.34 * t + 2.4);
      const length = Math.hypot(px, py, pz) || 1;
      px /= length;
      py /= length;
      pz /= length;
      if (pz <= 0.02) {
        x[i] = px;
        y[i] = -py;
        radius[i] = 0;
        continue;
      }

      // The wave in the viewer's frame: one S-shaped ribbon through the middle
      // that travels along its own length, with a fainter echo on either side.
      const along = px * ct + py * st,
        across = py * ct - px * st;
      const off = across - wander - bend * Math.sin(2.5 * along - slide + 0.8 * pz);
      const crest =
        Math.min(1, 1.25 * Math.exp(-((off / WAVE_WIDTH) ** 2))) +
        ECHO * Math.exp(-(((Math.abs(off) - ECHO_AT) / ECHO_WIDTH) ** 2));
      // Small ripples that run across everything, like light on water.
      const ripple =
        1 +
        0.2 * Math.sin(6.1 * along + 4.3 * across - 1.3 * t + 2.2 * pz) +
        0.1 * Math.sin(9.2 * across - 3.1 * along + 0.9 * t) +
        0.22 * energy * Math.sin(7.3 * across + 2.1 * along - 3.4 * t);

      // Seen from the front a sphere crowds its blobs at the rim; spread them out part of the way.
      const spread = 1 - SPREAD + SPREAD / Math.sqrt(1 + pz);
      // The outline is not a hard circle: it bulges under the wave and wobbles like a drop of water.
      const angle = Math.atan2(py, px),
        rim = 1 - pz;
      const wobble =
        0.055 * Math.sin(2 * angle + 0.41 * t) +
        0.04 * Math.sin(3 * angle - 0.57 * t + 1.1) +
        0.018 * Math.sin(5 * angle + 0.73 * t + 4);
      // Outbursts: how strongly this blob is caught by the lobes that are out right now.
      let burst = 0;
      for (let n = 0; n < bursts; n++) {
        let away = angle - burstAngle[n];
        away -= TAU * Math.round(away / TAU);
        burst += burstPower[n] * Math.exp(-((away / burstWidth[n]) ** 2));
      }
      if (burst > 1.1) burst = 1.1;
      const outer = 1 - pz * pz; // 0 in the middle of the picture, 1 at the rim
      let lift =
        breath *
        (1 +
          0.035 * rise * (crest - 0.3) +
          wobble * rim * (1 + 0.3 * energy) +
          BURST_PUSH * burst * outer * spray[i]);
      // Nothing flies further than FURTHEST: ease into that limit instead of hitting it.
      if (lift > 1.16)
        lift = 1.16 + (FURTHEST - 1.16) * Math.tanh((lift - 1.16) / (FURTHEST - 1.16));
      x[i] = px * spread * lift;
      y[i] = -py * spread * lift;
      if (bent) {
        // Thinner toward one end, fuller toward the other, and never turned inside out.
        x[i] *= wide * Math.min(1.5, Math.max(0.3, 1 - taper * y[i]));
        y[i] *= tall;
      }

      // Blobs get smaller toward the rim and come out of nothing right at it.
      const emerge = smooth(0.02, 0.16, pz);
      const facing = (0.5 + 0.5 * smooth(0, 0.75, pz)) * emerge;
      let wish =
        spacing * (REST * ripple + SWELL * rise * crest * (1 + 0.12 * loud)) * size[i] * facing;
      if (burst > 0) {
        // Blobs thrown out by an outburst all tend to one middling size, so a lobe reads as a spray of drops.
        const thrown = Math.min(1, burst * outer) * 0.75;
        wish += (spacing * 0.25 * size[i] * emerge - wish) * thrown;
      }
      if (built < 1) {
        // Ease out with a small overshoot: each blob pops in softly.
        const k = Math.min(1, Math.max(0, (built - order[i] * grow) / BUILD_GROW));
        const m = k - 1;
        wish *= k <= 0 ? 0 : 1 + 2.2 * m * m * m + 1.2 * m * m;
      }
      radius[i] = wish < LARGEST ? wish : LARGEST;
    }
  }

  /** Shrinks blobs where needed so that every pair keeps at least `ORB_GAP` between them. */
  private separate(): void {
    const { x, y, radius, cellStart, cellFill, cellItems, cellOf, shrink, count } = this;
    // Sort the shown blobs into grid cells: count per cell, then first slot per cell, then fill.
    cellStart.fill(0);
    for (let i = 0; i < count; i++) {
      if (radius[i] <= 0) {
        cellOf[i] = -1;
        continue;
      }
      const column = Math.min(GRID - 1, Math.max(0, Math.floor((x[i] - GRID_FROM) / GRID_CELL)));
      const row = Math.min(GRID - 1, Math.max(0, Math.floor((y[i] - GRID_FROM) / GRID_CELL)));
      cellOf[i] = row * GRID + column;
      cellStart[cellOf[i] + 1]++;
    }
    for (let cell = 0; cell < GRID * GRID; cell++) {
      cellStart[cell + 1] += cellStart[cell];
      cellFill[cell] = cellStart[cell];
    }
    for (let i = 0; i < count; i++) if (cellOf[i] >= 0) cellItems[cellFill[cellOf[i]]++] = i;

    shrink.fill(1);
    for (let i = 0; i < count; i++) {
      const cell = cellOf[i];
      if (cell < 0) continue;
      const column = cell % GRID,
        row = (cell - column) / GRID;
      for (let nearRow = Math.max(0, row - 1); nearRow <= Math.min(GRID - 1, row + 1); nearRow++)
        for (
          let nearColumn = Math.max(0, column - 1);
          nearColumn <= Math.min(GRID - 1, column + 1);
          nearColumn++
        ) {
          const near = nearRow * GRID + nearColumn;
          for (let slot = cellStart[near]; slot < cellStart[near + 1]; slot++) {
            const j = cellItems[slot];
            if (j <= i) continue;
            const reach = radius[i] + radius[j];
            const room = Math.hypot(x[i] - x[j], y[i] - y[j]) - ORB_GAP;
            if (room >= reach) continue;
            const factor = room > 0 ? room / reach : 0;
            if (factor < shrink[i]) shrink[i] = factor;
            if (factor < shrink[j]) shrink[j] = factor;
          }
        }
    }
    // Every pair is judged on the sizes the blobs asked for, and each blob takes
    // the smallest factor it was given. A pair therefore ends up no larger than
    // its own factor allows, which is exactly the room it has: the gap holds.
    for (let i = 0; i < count; i++) radius[i] *= shrink[i];
  }

  /**
   * Draws the orb for the moment `time` (seconds). `centreX`, `centreY` and
   * `bodyRadius` are in the canvas's own units; the caller clears the canvas.
   * `build`, `energy`, `tall` and `taper` are as for `update`.
   */
  draw(
    ctx: OrbCanvas,
    centreX: number,
    centreY: number,
    bodyRadius: number,
    time: number,
    build = Number.POSITIVE_INFINITY,
    energy = 0,
    tall = 1,
    taper = 0,
  ): void {
    this.update(time, build, energy, tall, taper);
    const { x, y, radius, lobes, corners } = this;
    ctx.fillStyle = this.color;
    // One path for all blobs: a single flat fill, like the logo.
    ctx.beginPath();
    for (let i = 0; i < this.count; i++) {
      const r = radius[i] * bodyRadius;
      if (r < 0.3) continue;
      const blobX = centreX + x[i] * bodyRadius,
        blobY = centreY + y[i] * bodyRadius;
      if (r < 1.1) {
        // Too small for any outline to show.
        ctx.moveTo(blobX + r, blobY);
        ctx.arc(blobX, blobY, r, 0, TAU);
        continue;
      }
      if (r < 3.2) {
        // Small enough that a slowly turning oval is all the eye can make out; one call instead of a curve per corner.
        const turned = (lobes[i * 6 + 2] + lobes[i * 6 + 4] * time) / 2;
        ctx.moveTo(blobX + r * Math.cos(turned), blobY + r * Math.sin(turned));
        ctx.ellipse(blobX, blobY, r, r * (1 - 1.7 * lobes[i * 6]), turned, 0, TAU);
        continue;
      }
      // A soft uneven outline: the corners sit at varying distances from the
      // centre, none further than r, and a smooth curve is drawn inside them.
      const two = lobes[i * 6],
        three = lobes[i * 6 + 1];
      const twoAt = lobes[i * 6 + 2] + lobes[i * 6 + 4] * time,
        threeAt = lobes[i * 6 + 3] + lobes[i * 6 + 5] * time;
      const c2 = Math.cos(twoAt),
        s2 = Math.sin(twoAt),
        c3 = Math.cos(threeAt),
        s3 = Math.sin(threeAt);
      const fit = r / (1 + two + three);
      for (let k = 0; k < CORNERS; k++) {
        const c = CORNER_COS[k],
          s = CORNER_SIN[k];
        // cos(2a - p) and cos(3a - q), from the corner's own cos and sin.
        const cos2 = (2 * c * c - 1) * c2 + 2 * s * c * s2;
        const cos3 = (4 * c * c * c - 3 * c) * c3 + (3 * s - 4 * s * s * s) * s3;
        const reach = fit * (1 + two * cos2 + three * cos3);
        corners[k * 2] = blobX + c * reach;
        corners[k * 2 + 1] = blobY + s * reach;
      }
      // From the middle of one side to the middle of the next, bending toward the corner between them.
      let fromX = corners[CORNERS * 2 - 2],
        fromY = corners[CORNERS * 2 - 1];
      ctx.moveTo((fromX + corners[0]) / 2, (fromY + corners[1]) / 2);
      for (let k = 0; k < CORNERS; k++) {
        const next = ((k + 1) % CORNERS) * 2;
        fromX = corners[k * 2];
        fromY = corners[k * 2 + 1];
        ctx.quadraticCurveTo(
          fromX,
          fromY,
          (fromX + corners[next]) / 2,
          (fromY + corners[next + 1]) / 2,
        );
      }
      ctx.closePath();
    }
    ctx.fill();
  }
}
