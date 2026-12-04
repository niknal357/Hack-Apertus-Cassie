/**
 * Fluid: lets blobs that come close flow together into one solid shape.
 *
 * Every blob that has become part of a figure adds a soft hill of "mass" to a
 * grid laid over the picture. Where the hills add up to more than a fixed
 * level there is fluid, and the edge of the fluid is drawn as a smooth outline.
 * A single blob gives a small drop; many blobs side by side give one solid
 * shape with gently rounded corners, which is how the orb forms a house, a
 * bar or a number.
 *
 * A blob's mass is the area it stands for. If blobs cover a region evenly, the
 * fluid's edge lies on the edge of that region.
 */

import type { OrbCanvas } from './orb-field';

/** Grid cells along each side of the picture. */
const CELLS = 168;
const POINTS = CELLS + 1;
/** Height of the hills at which fluid begins. Evenly covered regions reach twice this. */
const LEVEL = 1;

export class Fluid {
  /** Half the side of the square the grid covers, in body radii. */
  readonly reach: number;
  private readonly cell: number;
  private readonly height: Float32Array[];
  private readonly used: boolean[];
  // Per layer, the rows of grid points that hold any mass, so that empty rows cost nothing.
  private readonly firstRow: Int32Array;
  private readonly lastRow: Int32Array;

  /** @param layers Number of separate fluids (one per colour). */
  constructor(reach: number, layers: number) {
    this.reach = reach;
    this.cell = (2 * reach) / CELLS;
    this.height = Array.from({ length: layers }, () => new Float32Array(POINTS * POINTS));
    this.used = new Array<boolean>(layers).fill(false);
    this.firstRow = new Int32Array(layers);
    this.lastRow = new Int32Array(layers);
  }

  /** Empties all layers. */
  clear(): void {
    for (let layer = 0; layer < this.height.length; layer++) {
      if (!this.used[layer]) continue;
      this.height[layer].fill(0);
      this.used[layer] = false;
    }
  }

  /** True if the layer holds any mass since the last `clear`. */
  has(layer: number): boolean {
    return this.used[layer];
  }

  /**
   * Adds a blob at x, y (body radii) to a layer. `mass` is the area the blob
   * stands for and `spread` how far its hill reaches.
   */
  add(layer: number, x: number, y: number, mass: number, spread: number): void {
    if (!(mass > 0) || !(spread > 0)) return;
    const { cell, reach } = this;
    const from = Math.max(0, Math.ceil((y - spread + reach) / cell));
    const to = Math.min(CELLS, Math.floor((y + spread + reach) / cell));
    const left = Math.max(0, Math.ceil((x - spread + reach) / cell));
    const right = Math.min(CELLS, Math.floor((x + spread + reach) / cell));
    if (from > to || left > right) return;
    const height = this.height[layer];
    if (!this.used[layer]) {
      this.used[layer] = true;
      this.firstRow[layer] = from;
      this.lastRow[layer] = to;
    } else {
      if (from < this.firstRow[layer]) this.firstRow[layer] = from;
      if (to > this.lastRow[layer]) this.lastRow[layer] = to;
    }
    // A hill of the shape (1 - d²)², scaled so that its volume is twice the mass:
    // blobs that cover a region evenly then add up to 2, and LEVEL is met at its edge.
    const peak = (6 * mass) / (Math.PI * spread * spread);
    const inverse = 1 / (spread * spread);
    for (let row = from; row <= to; row++) {
      const dy = row * cell - reach - y;
      for (let column = left; column <= right; column++) {
        const dx = column * cell - reach - x;
        const d = 1 - (dx * dx + dy * dy) * inverse;
        if (d > 0) height[row * POINTS + column] += peak * d * d;
      }
    }
  }

  /**
   * Adds the outline of a layer's fluid to the current path of `ctx`, as closed
   * pieces that all run clockwise. The caller fills the path.
   */
  trace(layer: number, ctx: OrbCanvas, centreX: number, centreY: number, bodyRadius: number) {
    if (!this.used[layer]) return;
    const height = this.height[layer];
    const size = this.cell * bodyRadius;
    const originX = centreX - this.reach * bodyRadius,
      originY = centreY - this.reach * bodyRadius;
    const firstRow = Math.max(0, this.firstRow[layer] - 1),
      lastRow = Math.min(CELLS - 1, this.lastRow[layer]);
    for (let row = firstRow; row <= lastRow; row++) {
      const top = originY + row * size;
      const upper = row * POINTS,
        lower = upper + POINTS;
      let runFrom = -1; // first column of a run of cells that are full of fluid
      for (let column = 0; column <= CELLS; column++) {
        let a = 0,
          b = 0,
          c = 0,
          d = 0,
          inside = 0;
        if (column < CELLS) {
          // Corners clockwise from the top left.
          a = height[upper + column];
          b = height[upper + column + 1];
          c = height[lower + column + 1];
          d = height[lower + column];
          inside =
            (a >= LEVEL ? 1 : 0) +
            (b >= LEVEL ? 1 : 0) +
            (c >= LEVEL ? 1 : 0) +
            (d >= LEVEL ? 1 : 0);
        }
        if (inside === 4) {
          if (runFrom < 0) runFrom = column;
          continue;
        }
        if (runFrom >= 0) {
          // One rectangle for the whole run.
          const x0 = originX + runFrom * size,
            x1 = originX + column * size;
          ctx.moveTo(x0, top);
          ctx.lineTo(x1, top);
          ctx.lineTo(x1, top + size);
          ctx.lineTo(x0, top + size);
          ctx.closePath();
          runFrom = -1;
        }
        if (inside === 0) continue;
        // A cell the edge passes through: walk round it and keep the part above the level.
        const x0 = originX + column * size,
          x1 = x0 + size,
          y1 = top + size;
        let started = false;
        const point = (x: number, y: number) => {
          if (started) ctx.lineTo(x, y);
          else {
            ctx.moveTo(x, y);
            started = true;
          }
        };
        const aIn = a >= LEVEL,
          bIn = b >= LEVEL,
          cIn = c >= LEVEL,
          dIn = d >= LEVEL;
        if (aIn) point(x0, top);
        if (aIn !== bIn) point(x0 + (size * (LEVEL - a)) / (b - a), top);
        if (bIn) point(x1, top);
        if (bIn !== cIn) point(x1, top + (size * (LEVEL - b)) / (c - b));
        if (cIn) point(x1, y1);
        if (cIn !== dIn) point(x1 - (size * (LEVEL - c)) / (d - c), y1);
        if (dIn) point(x0, y1);
        if (dIn !== aIn) point(x0, y1 - (size * (LEVEL - d)) / (a - d));
        ctx.closePath();
      }
    }
  }
}
