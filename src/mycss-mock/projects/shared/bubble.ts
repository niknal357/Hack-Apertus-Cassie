/**
 * The transition into the voice agent. White flows out from the exact point that was
 * pressed until it fills the screen: slowly at first, fast through the middle, slowly
 * again at the end. It moves like a liquid, not like a growing circle: its front is
 * never quite round and sways a little, and where it meets an edge of the screen it
 * creeps ahead along that edge in a meniscus, the way water climbs the wall of a glass.
 * The white itself carries no colour. Where and when it reaches an edge of the screen,
 * that edge lights up softly in the logo blue, like the frame of a phone
 * when its voice assistant wakes up: it swells at the point of impact, runs along the
 * edge, settles, and then the whole frame fades together. The nearest edge goes first.
 *
 * The voice agent does not wait for the white to finish. It is there from the start and
 * is shown through the white (`reveal`): whatever the white has reached can be seen, so
 * the orb forms as soon as its place is white (`reaches` says when that is).
 *
 * `layer` is a full-screen element with the class `bubble` (see bubble.css) that lies
 * below the voice agent; `lights` is a second one above it, for the edges. The white is
 * drawn on a canvas, frame by frame; the lights only change their scale and opacity.
 */
const DURATION_MS = 850;
/** Slow, fast, slow: the control points of the cubic-bezier easing of the white. */
const EASE = [0.76, 0, 0.24, 1] as const;
/** The whole frame has faded this long after the white covered the screen. */
const AFTERGLOW_MS = 620;
/** One edge: time to swell and settle after the impact, and time to fade at the end. */
const SETTLE_MS = 520;
const FADE_MS = 420;
/** The front is drawn through this many points around the point that was pressed. */
const FRONT_POINTS = 420;
/** The shadow at the front of the white: the dark blue of the text, very faint. */
const SHADE = '#00327d';
/** Sharper than this is not visible on a front that moves, and only costs fill time. */
const MAX_PIXEL_RATIO = 2;

export interface Bubble {
  /** Resolves when the white covers the whole screen. */
  covered: Promise<void>;
  /** Resolves when the last edge has faded. */
  done: Promise<void>;
  /**
   * Milliseconds from the start until the white has passed a round area of the screen
   * (its centre and radius in CSS pixels): from then on that area can be seen.
   */
  reaches(x: number, y: number, radius?: number): number;
}

export interface BubbleParts {
  /** A full-screen element above the voice agent for the lights at the edges. Default: `layer`. */
  lights?: HTMLElement;
  /** The full-screen element of the voice agent: it is shown where the white has reached. */
  reveal?: HTMLElement;
}

/** What a running bubble has started outside its layer, to stop and take away again. */
const running = new WeakMap<HTMLElement, { lights?: HTMLElement; stop: () => void }>();

/** The liquid's front at one moment: how far it has come and how it is shaped. */
export interface Front {
  /** The point that was pressed, and the size of the screen, in CSS pixels. */
  x: number;
  y: number;
  width: number;
  height: number;
  /** How far the front has come from the point that was pressed. */
  radius: number;
  /** How far the front sways in and out at most, and how far along its sway it is (radians). */
  sway: number;
  phase: number;
  /** The size of the meniscus: about how far the white creeps ahead along an edge. */
  meniscus: number;
}

/** How far it is from the pressed point to the edge of the screen in one direction. */
function toEdge(front: Front, cos: number, sin: number): number {
  const across = cos > 0 ? (front.width - front.x) / cos : cos < 0 ? -front.x / cos : Infinity;
  const down = sin > 0 ? (front.height - front.y) / sin : sin < 0 ? -front.y / sin : Infinity;
  return Math.max(0, Math.min(across, down));
}

/**
 * How far the white reaches from the pressed point in the direction `angle`. A few slow
 * waves run round the front, so it is never a plain circle. Close to an edge of the
 * screen the white is drawn towards it: `gap` is what is left to the edge, and of that
 * the white takes nearly all while the gap is small and less and less as it grows. That
 * is the meniscus: the surface meets the edge at a tangent, ahead of the front itself.
 */
export function frontReach(front: Front, angle: number): number {
  const wave =
    0.5 * Math.sin(2 * angle + 1.3 + front.phase) +
    0.3 * Math.sin(3 * angle - 0.7 - 1.4 * front.phase) +
    0.2 * Math.sin(5 * angle + 2.1 + 1.9 * front.phase);
  const reach = Math.max(0, front.radius + front.sway * wave);
  const edge = toEdge(front, Math.cos(angle), Math.sin(angle));
  const gap = edge - reach;
  // At the edge the outline leaves the screen, further the further the white is past it,
  // so its shadow is not drawn along an edge that is already white. No jump where they meet.
  if (gap <= 0) return edge + 3 * front.meniscus * (1 - Math.exp(gap / (0.4 * front.meniscus)));
  return reach + gap * Math.exp(-gap / front.meniscus);
}

/**
 * Draws the white. Its front carries no colour: only a faint shadow, so that it can be
 * told from a white page. The blue comes where the white reaches the frame of the screen.
 */
function drawFront(
  ctx: CanvasRenderingContext2D,
  front: Front,
  white: string,
  shade: number,
): void {
  ctx.clearRect(0, 0, front.width, front.height);
  ctx.beginPath();
  let before = { x: 0, y: 0 };
  for (let n = 0; n <= FRONT_POINTS + 1; n++) {
    const angle = (n / FRONT_POINTS) * 2 * Math.PI;
    const reach = frontReach(front, angle);
    const point = { x: front.x + reach * Math.cos(angle), y: front.y + reach * Math.sin(angle) };
    // Through the middle between two points, bent towards the point: a smooth line.
    if (n === 1) ctx.moveTo((before.x + point.x) / 2, (before.y + point.y) / 2);
    if (n > 1) {
      ctx.quadraticCurveTo(before.x, before.y, (before.x + point.x) / 2, (before.y + point.y) / 2);
    }
    before = point;
  }
  ctx.closePath();
  if (shade > 0) {
    ctx.strokeStyle = SHADE;
    ctx.lineJoin = 'round';
    for (const [width, alpha] of [
      [26, 0.035],
      [12, 0.05],
      [4, 0.07],
    ]) {
      ctx.lineWidth = width;
      ctx.globalAlpha = alpha * shade;
      ctx.stroke();
    }
    ctx.globalAlpha = 1;
  }
  ctx.fillStyle = white;
  ctx.fill();
}

export function prefersReducedMotion(): boolean {
  return globalThis.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false;
}

function bezier(a: number, b: number, s: number): number {
  return 3 * a * s * (1 - s) ** 2 + 3 * b * s * s * (1 - s) + s ** 3;
}

/** The share of the duration after which the eased white has done `progress` of its way. */
export function timeOfProgress(progress: number): number {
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

/** The share of its way the eased white has done after `time`, a share of the duration. */
export function progressAt(time: number): number {
  if (time <= 0) return 0;
  if (time >= 1) return 1;
  let low = 0;
  let high = 1;
  for (let i = 0; i < 24; i++) {
    const middle = (low + high) / 2;
    if (bezier(EASE[0], EASE[2], middle) < time) {
      low = middle;
    } else {
      high = middle;
    }
  }
  return bezier(EASE[1], EASE[3], (low + high) / 2);
}

async function settled(animations: Animation[]): Promise<void> {
  // A removed bubble cancels its animations; the caller carries on without them.
  await Promise.allSettled(animations.map((animation) => animation.finished));
}

/** Starts the transition from the point of the click. */
export function expandBubble(
  layer: HTMLElement,
  event: MouseEvent,
  parts: BubbleParts = {},
): Bubble {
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
  const lights = parts.lights ?? layer;
  lights.classList.add('bubble--on');

  // The liquid: its front sways by a few pixels, most in the middle of its way.
  const size = Math.min(width, height);
  const sway = Math.max(7, Math.min(16, size * 0.028));
  const meniscus = Math.max(26, Math.min(46, size * 0.075));
  // The voice agent is shown a little inside the front, so never outside the white.
  const inside = sway + 2;
  const canvas = document.createElement('canvas');
  canvas.className = 'bubble__disc';
  const ratio = Math.min(MAX_PIXEL_RATIO, devicePixelRatio || 1);
  canvas.width = Math.round(width * ratio);
  canvas.height = Math.round(height * ratio);
  layer.append(canvas);
  const ctx = canvas.getContext('2d');
  ctx?.scale(ratio, ratio);
  const colours = getComputedStyle(layer);
  const white = colours.getPropertyValue('--css-background').trim() || '#ffffff';

  const began = performance.now();
  let frame = 0;
  let stopped = false;
  let whenCovered = () => {};
  const covered = new Promise<void>((resolve) => (whenCovered = resolve));
  const flow = (now: number) => {
    if (stopped) return;
    const time = Math.min(1, Math.max(0, (now - began) / DURATION_MS));
    const progress = progressAt(time);
    if (ctx) {
      drawFront(
        ctx,
        {
          x,
          y,
          width,
          height,
          radius: reach * progress,
          // Still at the start and at the end, liveliest half-way.
          sway: sway * Math.sin(Math.PI * progress),
          phase: time * 5,
          meniscus,
        },
        white,
        // The shadow fades as the white fills the last corner.
        Math.min(1, (1 - progress) * 6),
      );
    }
    if (parts.reveal) {
      const shown = Math.max(0, reach * progress - inside);
      parts.reveal.style.clipPath = time < 1 ? `circle(${shown}px at ${x}px ${y}px)` : '';
    }
    if (time < 1) {
      frame = requestAnimationFrame(flow);
    } else {
      stopped = true;
      clearTimeout(late);
      if (parts.reveal) parts.reveal.inert = false;
      whenCovered();
    }
  };
  // A page in the background draws no frames: the white is then complete a moment late,
  // so the voice agent is not left hidden.
  const late = setTimeout(() => flow(began + DURATION_MS), DURATION_MS + 400);
  // The voice agent is hidden until the first drop is drawn, and nothing in it takes a
  // press or the keyboard's focus while it is only partly seen.
  if (parts.reveal) {
    parts.reveal.style.clipPath = `circle(0px at ${x}px ${y}px)`;
    parts.reveal.inert = true;
  }
  frame = requestAnimationFrame(flow);
  running.set(layer, {
    lights: parts.lights,
    stop: () => {
      stopped = true;
      cancelAnimationFrame(frame);
      clearTimeout(late);
      if (parts.reveal) {
        parts.reveal.style.clipPath = '';
        parts.reveal.inert = false;
      }
      // A caller that waits for the white is not left waiting.
      whenCovered();
    },
  });

  // One light per edge. `distance` is how far the white travels before it gets there;
  // `along` is how far the light then has to run to reach the further end of that edge.
  // The light stays close to the edge: this is how far its faintest part reaches in.
  const depth = Math.max(28, Math.min(60, size * 0.055));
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
    lights.append(glow);
    // Scale along the edge first, into the screen second.
    const scale = (run: number, press: number) =>
      horizontal ? `scale(${run}, ${press})` : `scale(${press}, ${run})`;
    const delay = DURATION_MS * timeOfProgress(Math.min(1, distance / reach));
    const life = end - delay;
    // An edge that is reached late has less time: it settles faster, never fades later.
    const settle = Math.min(SETTLE_MS, life * 0.5) / life;
    const fade = Math.max(settle + 0.02, 1 - FADE_MS / life);
    // Each step starts slowly, is fastest half-way and arrives slowly.
    const step = 'ease-in-out';
    return glow.animate(
      [
        { offset: 0, opacity: 0, transform: scale(0.05, 0.6), easing: 'ease-out' },
        { offset: settle * 0.3, opacity: 1, transform: scale(0.5, 1.9), easing: step }, // impact
        { offset: settle * 0.7, opacity: 1, transform: scale(0.9, 0.85), easing: step }, // springs back
        { offset: settle, opacity: 1, transform: scale(1, 1), easing: step },
        { offset: fade, opacity: 1, transform: scale(1, 1), easing: step },
        { offset: 1, opacity: 0, transform: scale(1, 0.7) },
      ],
      { delay, duration: life, fill: 'both' },
    );
  });

  return {
    covered,
    done: Promise.all([covered, settled(glows)]).then(() => undefined),
    reaches: (px, py, radius = 0) =>
      DURATION_MS *
      timeOfProgress(Math.min(1, (Math.hypot(px - x, py - y) + radius + inside) / reach)),
  };
}

/**
 * When the white lets the voice agent's parts be seen, for a full-screen <css-voicebot>:
 * its attributes `reveal-orb-at` and `reveal-edges-at`, as moments on the page's clock.
 * Call it right after `expandBubble`.
 */
export function revealTimes(bubble: Bubble): { orb: number; edges: number } {
  const now = performance.now();
  // The orb forms in its upper place, a third of the way down, and is at most 260 px wide.
  const orb = Math.min(260, Math.max(150, Math.min(innerWidth, innerHeight) * 0.4)) * 0.6;
  // The bars: the logo in the top left corner is the part of them that is drawn in.
  return {
    orb: Math.round(now + bubble.reaches(innerWidth / 2, innerHeight / 3, orb)),
    edges: Math.round(now + bubble.reaches(76, 70, 50)),
  };
}

/** Takes the white away and leaves the lights at the edges to finish. */
export function clearBubbleDisc(layer: HTMLElement): void {
  layer.querySelector('.bubble__disc')?.remove();
}

/** Removes the bubble again. */
export function resetBubble(layer: HTMLElement): void {
  const parts = running.get(layer);
  running.delete(layer);
  parts?.stop();
  for (const part of [layer, parts?.lights]) {
    part?.classList.remove('bubble--on');
    part?.replaceChildren();
  }
}
