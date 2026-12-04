/**
 * Ink: turns simple drawing calls into the dots a figure is made of.
 *
 * A figure (a pictogram, a bar, a number) is a list of dots: the places the
 * orb's blobs fly to. Once there, the blobs flow together into solid shapes
 * (see fluid.ts). Each dot therefore carries a `mass`: the area it stands for.
 * Dots spread evenly over a region melt into exactly that region; dots along
 * a line melt into a stroke of the line's thickness.
 *
 * Everything is measured in body radii, the orb's own unit: the idle orb spans
 * -1..1, x runs to the right and y runs down.
 */

import { type Polygon, insidePolygons } from './path';

/** 0 = the brand colour, 1 = the accent colour (dark blue), 2 = a pale brand colour for what is held back. */
export type Tone = 0 | 1 | 2;

export interface FigureDot {
  x: number;
  y: number;
  /** Radius of the blob while it is still a separate drop, on its way to the dot. */
  r: number;
  /** Area the dot stands for in the solid shape. */
  mass: number;
  /** How far that mass spreads when the blobs flow together: small for fine strokes, larger for areas. */
  spread: number;
  tone: Tone;
  /** When the dot is drawn, from 0 (first) to 1 (last). */
  order: number;
}

/** Size of a blob in flight as a share of the dot spacing. */
const DROP = 0.34;
/** No blob is larger than the largest blob of the orb. */
const LARGEST = 0.07;
/** How far the mass of a dot in a filled area spreads, as a multiple of the dot spacing. Decides how round corners get. */
export const SPREAD = 1.45;
/** The same for a dot of a stroke, as a multiple of the stroke's thickness, and the least it can be. */
const STROKE_SPREAD = 1.15,
  FINEST_SPREAD = 0.045;
const TAU = Math.PI * 2;
// Points inside a honeycomb cell at which a shape is probed, as offsets in units of the
// spacing: the middle and a ring of six first, and twelve more for cells on the edge.
const PROBES: number[] = [0, 0];
for (let k = 0; k < 6; k++) {
  const angle = (k / 6) * TAU + 0.26;
  PROBES.push(0.3 * Math.cos(angle), 0.3 * Math.sin(angle));
}
const FIRST_PROBES = PROBES.length / 2;
for (let k = 0; k < 12; k++) {
  const angle = (k / 12) * TAU;
  const reach = k % 2 ? 0.5 : 0.44;
  PROBES.push(reach * Math.cos(angle), reach * Math.sin(angle));
}

export class Ink {
  readonly dots: FigureDot[] = [];
  tone: Tone = 0;
  /**
   * If set, decides when a dot is drawn from where it is (any number, later is
   * larger) instead of from its place along the line or shape it belongs to.
   */
  sweep: ((x: number, y: number) => number) | undefined;

  private beatStart = 0;
  private beatLength = 1;
  private manualBeat = false;
  /** Dots before this index belong to earlier drawing calls. */
  private earlier = 0;

  /** @param step Distance between neighbouring dots. */
  constructor(readonly step: number) {}

  /** How far the mass of this drawing's dots spreads when they flow together. */
  get spread(): number {
    return this.step * SPREAD;
  }

  /**
   * Sets when the following drawing calls appear: they start at `start` and
   * take `length`. The unit is free; all beats of a figure are scaled to 0..1
   * in the end. Without this, each call simply follows the one before.
   */
  beat(start: number, length = 1): this {
    this.beatStart = start;
    this.beatLength = length;
    this.manualBeat = true;
    return this;
  }

  /**
   * A single dot standing for the area `mass`. `along` (0..1) is its place within
   * the current beat, and `spread` how far its mass reaches.
   */
  dot(x: number, y: number, mass: number, along = 0, spread = this.spread): void {
    const order = this.sweep ? this.sweep(x, y) : this.beatStart + this.beatLength * along;
    const r = Math.min(LARGEST, DROP * this.step);
    this.dots.push({ x, y, r, mass, spread, tone: this.tone, order });
  }

  /**
   * A stroke through the given points (x0, y0, x1, y1, ...) with round ends.
   * A single point gives a round dot of the stroke's thickness.
   */
  stroke(points: readonly number[], thickness: number, spacing = 0.45): void {
    const count = points.length / 2;
    let total = 0;
    for (let s = 0; s + 1 < count; s++)
      total += Math.hypot(points[s * 2 + 2] - points[s * 2], points[s * 2 + 3] - points[s * 2 + 1]);
    // A stroke's dots follow its thickness, not the spacing of the filled shapes
    // around it: fine strokes stay fine however coarse the rest of the figure is.
    const spread = Math.max(FINEST_SPREAD, thickness * STROKE_SPREAD);
    if (!(total > 0)) {
      // A point: enough mass for a round dot a little wider than the stroke.
      if (count) this.dot(points[0], points[1], 1.3 * spread * spread, 0, spread);
      this.next();
      return;
    }
    const n = Math.max(1, Math.round(total / (spread * spacing)));
    const gap = total / n;
    // The first and last dot stand for half a gap of line plus the round end.
    const cap = (Math.PI * thickness * thickness) / 8;
    let segment = 0,
      before = 0,
      length = Math.hypot(points[2] - points[0], points[3] - points[1]);
    for (let i = 0; i <= n; i++) {
      const at = i * gap;
      while (segment + 2 < count && at > before + length) {
        before += length;
        segment++;
        length = Math.hypot(
          points[segment * 2 + 2] - points[segment * 2],
          points[segment * 2 + 3] - points[segment * 2 + 1],
        );
      }
      const t = length > 0 ? Math.min(1, (at - before) / length) : 0;
      const a = segment * 2;
      this.dot(
        points[a] + (points[a + 2] - points[a]) * t,
        points[a + 1] + (points[a + 3] - points[a + 1]) * t,
        i === 0 || i === n ? (gap * thickness) / 2 + cap : gap * thickness,
        at / total,
        spread,
      );
    }
    this.next();
  }

  /**
   * A filled rectangle. `grow` is the direction in which it appears: a bar
   * grows up, a progress bar grows to the right.
   */
  rect(x: number, y: number, width: number, height: number, grow: 'up' | 'right' = 'up'): void {
    const columns = Math.max(1, Math.round(width / this.step));
    const rows = Math.max(1, Math.round(height / this.step));
    const dx = width / columns,
      dy = height / rows;
    for (let row = 0; row < rows; row++)
      for (let column = 0; column < columns; column++)
        this.dot(
          x + (column + 0.5) * dx,
          y + (row + 0.5) * dy,
          dx * dy,
          grow === 'up' ? 1 - (row + 0.5) / rows : (column + 0.5) / columns,
        );
    this.next();
  }

  /**
   * Part of a ring between two angles (radians, clockwise from the top).
   * `pad` is the distance kept free at both ends, so that neighbouring parts
   * stay apart.
   */
  ringPart(
    centreX: number,
    centreY: number,
    inner: number,
    outer: number,
    from: number,
    to: number,
    pad = 0,
  ): void {
    const rows = Math.max(1, Math.round((outer - inner) / this.step));
    const thickness = (outer - inner) / rows;
    for (let row = 0; row < rows; row++) {
      const r = inner + (row + 0.5) * thickness;
      const margin = pad / r;
      let start = from + margin,
        span = to - from - 2 * margin;
      // A part too thin for its padding still shows as a sliver.
      const least = Math.min(to - from, (0.4 * this.step) / r);
      if (span < least) {
        span = least;
        start = (from + to - span) / 2;
      }
      const n = Math.max(1, Math.round((span * r) / this.step));
      for (let i = 0; i < n; i++) {
        const angle = start + (span * (i + 0.5)) / n;
        this.dot(
          centreX + r * Math.sin(angle),
          centreY - r * Math.cos(angle),
          ((span * r) / n) * thickness,
          (i + 0.5) / n,
        );
      }
    }
    this.next();
  }

  /**
   * A filled shape given by its outlines. Holes are outlines that run the
   * other way round, as in SVG.
   *
   * The shape is covered with a honeycomb of dots. A dot on the edge stands
   * only for the part of its cell that lies inside, so the solid shape follows
   * the outline closely.
   */
  shape(polygons: readonly Polygon[]): void {
    const { step } = this;
    let left = Infinity,
      top = Infinity,
      right = -Infinity,
      bottom = -Infinity;
    for (const polygon of polygons)
      for (let i = 0; i < polygon.length; i += 2) {
        left = Math.min(left, polygon[i]);
        right = Math.max(right, polygon[i]);
        top = Math.min(top, polygon[i + 1]);
        bottom = Math.max(bottom, polygon[i + 1]);
      }
    if (!(right > left) || !(bottom > top)) return;
    const centreX = (left + right) / 2,
      centreY = (top + bottom) / 2;
    const reach = Math.hypot(right - left, bottom - top) / 2;
    const rowHeight = (step * Math.sqrt(3)) / 2;
    const cellArea = step * rowHeight;
    const rows = Math.ceil((bottom - top) / rowHeight / 2) + 1;
    const columns = Math.ceil((right - left) / step / 2) + 1;
    for (let row = -rows; row <= rows; row++) {
      const y = centreY + row * rowHeight;
      const shift = row % 2 === 0 ? 0 : step / 2;
      for (let column = -columns; column <= columns; column++) {
        const x = centreX + column * step + shift;
        // How much of this cell is inside, and where the middle of that part is.
        let inside = 0,
          sumX = 0,
          sumY = 0,
          probes = FIRST_PROBES;
        for (let p = 0; p < probes; p++) {
          const px = x + PROBES[p * 2] * step,
            py = y + PROBES[p * 2 + 1] * step;
          if (insidePolygons(polygons, px, py)) {
            inside++;
            sumX += px;
            sumY += py;
          }
          // A cell the edge runs through is looked at more closely.
          if (p === FIRST_PROBES - 1 && inside > 0 && inside < FIRST_PROBES)
            probes = PROBES.length / 2;
        }
        if (!inside) continue;
        const dotX = sumX / inside,
          dotY = sumY / inside;
        // Where an earlier shape already put a dot, the area is covered.
        if (!this.free(dotX, dotY, step * 0.6)) continue;
        this.dot(
          dotX,
          dotY,
          (cellArea * inside) / probes,
          Math.hypot(dotX - centreX, dotY - centreY) / reach,
        );
      }
    }
    this.next();
  }

  /** Scales all orders to 0..1. Call once, when the drawing is complete. */
  finish(): FigureDot[] {
    let first = Infinity,
      last = -Infinity;
    for (const dot of this.dots) {
      first = Math.min(first, dot.order);
      last = Math.max(last, dot.order);
    }
    const span = last - first;
    for (const dot of this.dots) dot.order = span > 0 ? (dot.order - first) / span : 0;
    return this.dots;
  }

  /** True when no dot of an earlier drawing call is nearer than `distance`. */
  private free(x: number, y: number, distance: number): boolean {
    const { dots } = this;
    for (let i = 0; i < this.earlier; i++) {
      // A dark sign may lie on a pale ground (a mark's drop): only the same tone makes room.
      if (dots[i].tone !== this.tone) continue;
      const dx = dots[i].x - x,
        dy = dots[i].y - y;
      if (dx * dx + dy * dy < distance * distance) return false;
    }
    return true;
  }

  /** Ends a drawing call: the next one appears after it. */
  private next(): void {
    this.earlier = this.dots.length;
    if (!this.manualBeat) this.beatStart += this.beatLength;
  }
}

/**
 * Runs a drawing at the finest spacing that stays within `budget` dots.
 * `step` is the spacing to try first; it is widened until the drawing fits.
 */
export function drawDots(draw: (ink: Ink) => void, budget: number, step: number): FigureDot[] {
  let ink = new Ink(step);
  draw(ink);
  for (let attempt = 0; attempt < 12 && ink.dots.length > budget; attempt++) {
    // Lines need fewer dots in proportion to the spacing, filled areas to its square.
    step *= Math.max(1.03, Math.sqrt(ink.dots.length / budget) * 1.01);
    ink = new Ink(step);
    draw(ink);
  }
  const dots = ink.finish();
  // Last resort for a drawing that does not thin out with the spacing.
  return thinDots(dots, budget);
}

/**
 * At most `count` of the dots, evenly chosen. Each dot that stays stands for the
 * ones left out, so the figure keeps its area.
 */
export function thinDots(dots: readonly FigureDot[], count: number): FigureDot[] {
  if (dots.length <= count) return dots as FigureDot[];
  const ratio = dots.length / count;
  const kept: FigureDot[] = [];
  for (let i = 0; i < count; i++) {
    const dot = dots[Math.floor(i * ratio)];
    kept.push({ ...dot, mass: dot.mass * ratio, spread: dot.spread * Math.sqrt(ratio) });
  }
  return kept;
}
