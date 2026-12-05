/**
 * The transition into the voice agent. White flows out from the exact point that was
 * pressed until it fills the screen: slowly at first, fast through the middle, slowly
 * again at the end. It moves like a liquid, not like a growing circle: its front is
 * never quite round and sways a little, and where it meets an edge of the screen it
 * creeps ahead along that edge in a meniscus, the way water climbs the wall of a glass.
 * The white itself is plain: no rim, no shadow, no colour. It sets off the light of the
 * frame: each point of an edge of the screen lights up in the logo blue the moment the
 * white touches it, so the light starts where the white first hits and runs along the
 * frame with it, like a wave, the way the frame of a phone lights up when its voice
 * assistant wakes up. It flares where it is new and settles. It goes dark the same way,
 * each point a moment after it lit up: the frame clears from where the white started
 * round to where it arrived last, never all at once.
 *
 * The voice agent does not wait for the white to finish. It is there from the start and
 * is shown through the white (`reveal`): whatever the white has reached can be seen, so
 * the orb forms as soon as its place is white (`reaches` says when that is).
 *
 * `layer` is a full-screen element with the class `bubble` (see bubble.css) that lies
 * below the voice agent; `lights` is a second one above it, for the edges. Both are
 * drawn on a canvas, frame by frame.
 */
const DURATION_MS = 850;
/** Slow, fast, slow: the control points of the cubic-bezier easing of the white. */
const EASE = [0.76, 0, 0.24, 1] as const;
/** A point of the frame stays lit this long after the white touched it. */
const AFTERGLOW_MS = 700;
/** Then it takes this long to go dark. */
const FADE_MS = 380;
/** The light of an edge is worked out at this many points along it. */
const LIGHT_POINTS = 48;
/** The front is drawn through this many points around the point that was pressed. */
const FRONT_POINTS = 420;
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

/** How far the front itself has come in the direction `angle`, without the edges of the screen. */
function plainReach(front: Front, angle: number): number {
  const wave =
    0.5 * Math.sin(2 * angle + 1.3 + front.phase) +
    0.3 * Math.sin(3 * angle - 0.7 - 1.4 * front.phase) +
    0.2 * Math.sin(5 * angle + 2.1 + 1.9 * front.phase);
  return Math.max(0, front.radius + front.sway * wave);
}

/**
 * How far the white reaches on the screen from the pressed point in the direction `angle`.
 * A few slow waves run round the front, so it is never a plain circle. Close to an edge of
 * the screen the white is drawn towards it: `gap` is what is left to the edge, and of that
 * the white takes nearly all while the gap is small and less and less as it grows. That is
 * the meniscus: the surface meets the edge at a tangent, ahead of the front itself. Where
 * the front is past the edge, the white reaches the edge.
 */
export function frontReach(front: Front, angle: number): number {
  const reach = plainReach(front, angle);
  const edge = toEdge(front, Math.cos(angle), Math.sin(angle));
  const gap = edge - reach;
  return gap <= 0 ? edge : reach + gap * Math.exp(-gap / front.meniscus);
}

/**
 * The point of the white's outline in the direction `angle`. On the screen it is where
 * `frontReach` says. Where the front is past an edge, the outline leaves the screen at a
 * right angle to that edge, further the further the front is past it and with no jump where
 * the two meet. (Not along its own direction: that runs nearly along an edge it meets at a
 * flat angle, and the outline would fold back on itself there.)
 */
export function frontPoint(front: Front, angle: number): { x: number; y: number } {
  const cos = Math.cos(angle);
  const sin = Math.sin(angle);
  const reach = frontReach(front, angle);
  const point = { x: front.x + reach * cos, y: front.y + reach * sin };
  const past = plainReach(front, angle) - toEdge(front, cos, sin);
  if (past < 0) return point;
  const out = 3 * front.meniscus * (1 - Math.exp(-past / (0.4 * front.meniscus)));
  const across = cos > 0 ? (front.width - front.x) / cos : cos < 0 ? -front.x / cos : Infinity;
  const down = sin > 0 ? (front.height - front.y) / sin : sin < 0 ? -front.y / sin : Infinity;
  // In a corner both edges are met at once: out past both.
  if (across <= down) point.x += Math.sign(cos) * out;
  if (down <= across) point.y += Math.sign(sin) * out;
  return point;
}

/** Draws the white: plain white, with no rim, no shadow and no colour at its front. */
function drawFront(ctx: CanvasRenderingContext2D, front: Front, white: string): void {
  ctx.clearRect(0, 0, front.width, front.height);
  ctx.beginPath();
  let before = { x: 0, y: 0 };
  for (let n = 0; n <= FRONT_POINTS + 1; n++) {
    const angle = (n / FRONT_POINTS) * 2 * Math.PI;
    const point = frontPoint(front, angle);
    // Through the middle between two points, bent towards the point: a smooth line.
    if (n === 1) ctx.moveTo((before.x + point.x) / 2, (before.y + point.y) / 2);
    if (n > 1) {
      ctx.quadraticCurveTo(before.x, before.y, (before.x + point.x) / 2, (before.y + point.y) / 2);
    }
    before = point;
  }
  ctx.closePath();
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

  // The light of the frame. The white sets it off: each point of an edge lights up the
  // moment the white reaches it, so the light runs along the frame with the white, from
  // where it first touches to the last corner. It stays close to the edge: `depth` is how
  // far its faintest part reaches in.
  const depth = Math.max(28, Math.min(60, size * 0.055));
  const end = DURATION_MS + AFTERGLOW_MS + FADE_MS;
  const glow = document.createElement('canvas');
  glow.className = 'bubble__lights';
  glow.width = canvas.width;
  glow.height = canvas.height;
  lights.append(glow);
  const gctx = glow.getContext('2d');
  // One edge is drawn on a strip of its own and then laid along its side of the screen.
  const strip = document.createElement('canvas');
  strip.width = Math.ceil(Math.max(width, height) * ratio);
  strip.height = Math.ceil(depth * ratio);
  const sctx = strip.getContext('2d');
  sctx?.scale(ratio, ratio);
  // Bright right at the edge, soft further in.
  const inward = sctx?.createLinearGradient(0, 0, 0, depth);
  for (const [at, alpha] of [
    [0, 0.76],
    [0.07, 0.45],
    [0.3, 0.18],
    [0.64, 0.05],
    [1, 0],
  ]) {
    inward?.addColorStop(at, `rgba(0, 0, 0, ${alpha})`);
  }
  const blue = rgbOf(colours.getPropertyValue('--css-blue')) ?? [0, 164, 224];
  // Each edge: its length, where a point `along` it lies on the screen, and how the strip
  // is laid on the screen (a canvas transform: the strip's top is the edge of the screen).
  const edges = [
    { length: width, point: (along: number) => [along, 0], lay: [1, 0, 0, 1, 0, 0] },
    { length: width, point: (along: number) => [along, height], lay: [1, 0, 0, -1, 0, height] },
    { length: height, point: (along: number) => [0, along], lay: [0, 1, 1, 0, 0, 0] },
    { length: height, point: (along: number) => [width, along], lay: [0, 1, -1, 0, width, 0] },
  ].map((edge) => ({
    ...edge,
    // When the white touches each of a row of points along the edge. Its meniscus is a
    // little ahead of its front.
    touched: Array.from({ length: LIGHT_POINTS + 1 }, (_, n) => {
      const [px, py] = edge.point((n / LIGHT_POINTS) * edge.length);
      const far = Math.max(0, Math.hypot(px - x, py - y) - meniscus * 0.5);
      return DURATION_MS * timeOfProgress(Math.min(1, far / reach));
    }),
  }));
  let lit = 0;
  let dark = false;
  let whenDone = () => {};
  const done = new Promise<void>((resolve) => (whenDone = resolve));
  const shine = (now: number) => {
    if (dark) return;
    const elapsed = now - began;
    gctx?.setTransform(1, 0, 0, 1, 0, 0);
    gctx?.clearRect(0, 0, glow.width, glow.height);
    if (elapsed >= end) {
      dark = true;
      clearTimeout(lateDark);
      whenDone();
      return;
    }
    if (gctx && sctx && inward) {
      for (const edge of edges) {
        if (elapsed <= Math.min(...edge.touched)) continue; // the white is not there yet
        const along = sctx.createLinearGradient(0, 0, edge.length, 0);
        edge.touched.forEach((at, n) => {
          const light = frameLight(elapsed - at);
          along.addColorStop(n / LIGHT_POINTS, `rgba(${blue.join(', ')}, ${light.toFixed(3)})`);
        });
        sctx.globalCompositeOperation = 'source-over';
        sctx.clearRect(0, 0, edge.length, depth);
        sctx.fillStyle = along;
        sctx.fillRect(0, 0, edge.length, depth);
        sctx.globalCompositeOperation = 'destination-in';
        sctx.fillStyle = inward;
        sctx.fillRect(0, 0, edge.length, depth);
        const [a, b, c, d, e, f] = edge.lay;
        gctx.setTransform(a * ratio, b * ratio, c * ratio, d * ratio, e * ratio, f * ratio);
        gctx.drawImage(strip, 0, 0, edge.length * ratio, depth * ratio, 0, 0, edge.length, depth);
      }
    }
    lit = requestAnimationFrame(shine);
  };
  // As with the white: a page that draws no frames is not left with a lit frame.
  const lateDark = setTimeout(() => shine(began + end), end + 400);
  lit = requestAnimationFrame(shine);
  const whole = running.get(layer);
  if (whole) {
    const stopWhite = whole.stop;
    whole.stop = () => {
      stopWhite();
      dark = true;
      cancelAnimationFrame(lit);
      clearTimeout(lateDark);
      whenDone();
    };
  }

  return {
    covered,
    done: Promise.all([covered, done]).then(() => undefined),
    reaches: (px, py, radius = 0) =>
      DURATION_MS *
      timeOfProgress(Math.min(1, (Math.hypot(px - x, py - y) + radius + inside) / reach)),
  };
}

/**
 * How brightly a point of the frame is lit, 0..1, `since` milliseconds after the white
 * touched it: it flares up at once, settles to a steady light, and after a while goes dark
 * again (slowly, fast, slowly). Every point does so in its own time, so the frame goes dark
 * the way it lit up: from where the white started, round to where it arrived last.
 */
export function frameLight(since: number): number {
  if (since <= 0 || since >= AFTERGLOW_MS + FADE_MS) return 0;
  const rise = Math.min(1, since / 110);
  const left = Math.min(1, (AFTERGLOW_MS + FADE_MS - since) / FADE_MS);
  return (
    rise *
    rise *
    (3 - 2 * rise) *
    (0.58 + 0.42 * Math.exp(-since / 260)) *
    (left * left * (3 - 2 * left))
  );
}

/** The three numbers of a colour written as "#rrggbb", or nothing. */
function rgbOf(colour: string): [number, number, number] | undefined {
  const hex = /^#([0-9a-f]{6})$/i.exec(colour.trim())?.[1];
  if (!hex) return undefined;
  return [0, 2, 4].map((at) => parseInt(hex.slice(at, at + 2), 16)) as [number, number, number];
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
