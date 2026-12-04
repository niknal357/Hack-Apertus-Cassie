/**
 * The transition into the voice agent. White spreads from the exact point that was
 * pressed until it covers the screen: slowly at first, fast through the middle, slowly
 * again at the end. Where and when the white reaches an edge of the screen, that edge
 * starts to glow in the logo blue: a thin, soft line of light that hugs the edge, like
 * the frame of a phone when its voice assistant wakes up. It swells a little at the
 * point of impact, runs along the edge and settles. The nearest edge goes first; once
 * all four are lit the whole frame fades together.
 *
 * `layer` is a full-screen element with the class `bubble` (see bubble.css). Every part
 * only ever changes its scale and opacity, so the browser can move it without redrawing
 * anything: the motion stays smooth while the page is busy.
 */
const DURATION_MS = 850;
/** Slow, fast, slow: the control points of the cubic-bezier easing of the white. */
const EASE = [0.76, 0, 0.24, 1] as const;
/** The whole frame has faded this long after the white covered the screen. */
const AFTERGLOW_MS = 520;
/** One edge: time to swell and settle after the impact, and time to fade at the end. */
const SETTLE_MS = 520;
const FADE_MS = 380;

export interface Bubble {
  /** Resolves when the white covers the whole screen. */
  covered: Promise<void>;
  /** Resolves when the last edge has faded. */
  done: Promise<void>;
}

export function prefersReducedMotion(): boolean {
  return globalThis.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false;
}

function bezier(a: number, b: number, s: number): number {
  return 3 * a * s * (1 - s) ** 2 + 3 * b * s * s * (1 - s) + s ** 3;
}

/** The share of the duration after which the eased white has done `progress` of its way. */
function timeOfProgress(progress: number): number {
  let low = 0;
  let high = 1;
  for (let i = 0; i < 24; i++) {
    const middle = (low + high) / 2;
    if (bezier(EASE[1], EASE[3], middle) < progress) {
      low = middle;
    } else {
      high = middle;
    }
  }
  return bezier(EASE[0], EASE[2], (low + high) / 2);
}

async function settled(animations: Animation[]): Promise<void> {
  // A removed bubble cancels its animations; the caller carries on without them.
  await Promise.allSettled(animations.map((animation) => animation.finished));
}

/** Starts the transition from the point of the click. */
export function expandBubble(layer: HTMLElement, event: MouseEvent): Bubble {
  const box = (event.currentTarget as Element).getBoundingClientRect();
  // A keyboard "click" has no pointer position: start from the middle of the control.
  const fromPointer = event.detail > 0;
  const x = fromPointer ? event.clientX : box.left + box.width / 2;
  const y = fromPointer ? event.clientY : box.top + box.height / 2;
  const width = innerWidth;
  const height = innerHeight;
  // Far enough to pass the furthest corner.
  const reach = Math.hypot(Math.max(x, width - x), Math.max(y, height - y)) + 2;

  resetBubble(layer);
  layer.classList.add('bubble--on');

  const disc = document.createElement('div');
  disc.className = 'bubble__disc';
  disc.style.cssText = `left:${x}px;top:${y}px;--bubble-reach:${reach}px`;
  layer.append(disc);
  const spread = disc.animate([{ transform: 'scale(0.001)' }, { transform: 'scale(1)' }], {
    duration: DURATION_MS,
    easing: `cubic-bezier(${EASE.join(',')})`,
    fill: 'forwards',
  });

  // One light per edge. `distance` is how far the white travels before it gets there;
  // `along` is how far the light then has to run to reach the further end of that edge.
  // The light stays close to the edge: this is how far its faintest part reaches in.
  const depth = Math.max(26, Math.min(56, Math.min(width, height) * 0.05));
  const end = DURATION_MS + AFTERGLOW_MS;
  const edges = [
    { side: 'top', distance: y, along: Math.max(x, width - x) },
    { side: 'bottom', distance: height - y, along: Math.max(x, width - x) },
    { side: 'left', distance: x, along: Math.max(y, height - y) },
    { side: 'right', distance: width - x, along: Math.max(y, height - y) },
  ] as const;
  const glows = edges.map(({ side, distance, along }) => {
    const glow = document.createElement('div');
    glow.className = `bubble__glow bubble__glow--${side}`;
    // Long enough that its evenly lit middle covers the whole edge once it has run out;
    // only the soft ends lie beyond the corners. Together the four make one even frame.
    const length = along * 3.6;
    const horizontal = side === 'top' || side === 'bottom';
    glow.style.cssText = horizontal
      ? `left:${x - length / 2}px;width:${length}px;height:${depth}px`
      : `top:${y - length / 2}px;height:${length}px;width:${depth}px`;
    layer.append(glow);
    // Scale along the edge first, into the screen second.
    const scale = (run: number, press: number) =>
      horizontal ? `scale(${run}, ${press})` : `scale(${press}, ${run})`;
    const delay = DURATION_MS * timeOfProgress(Math.min(1, distance / reach));
    const life = end - delay;
    // An edge that is reached late has less time: it settles faster, never fades later.
    const settle = Math.min(SETTLE_MS, life * 0.5) / life;
    const fade = Math.max(settle + 0.02, 1 - FADE_MS / life);
    return glow.animate(
      [
        { offset: 0, opacity: 0, transform: scale(0.05, 0.6) },
        { offset: settle * 0.3, opacity: 1, transform: scale(0.5, 1.7) }, // impact
        { offset: settle * 0.7, opacity: 1, transform: scale(0.88, 0.85) }, // springs back
        { offset: settle, opacity: 1, transform: scale(1, 1) },
        { offset: fade, opacity: 1, transform: scale(1, 1) },
        { offset: 1, opacity: 0, transform: scale(1, 0.7) },
      ],
      { delay, duration: life, easing: 'ease-out', fill: 'both' },
    );
  });

  return { covered: settled([spread]), done: settled([spread, ...glows]) };
}

/** Takes the white away and leaves the lights at the edges to finish. */
export function clearBubbleDisc(layer: HTMLElement): void {
  layer.querySelector('.bubble__disc')?.remove();
}

/** Removes the bubble again. */
export function resetBubble(layer: HTMLElement): void {
  layer.classList.remove('bubble--on');
  layer.replaceChildren();
}
