import {
  ChangeDetectionStrategy,
  Component,
  DestroyRef,
  ElementRef,
  afterNextRender,
  computed,
  effect,
  inject,
  input,
  viewChild,
} from '@angular/core';

import { CAPTION_Y, type FigureLabel, type OrbFigure } from './figures';
import { Glide } from './glide';
import { ORB_BUILD_SECONDS, ORB_STILL_TIME, OrbField } from './orb-field';

/** Share of the host box (its shorter side) that the orb's body spans when idle. */
const BODY = 0.9;
/**
 * The canvas is larger than the host on every side, by this share of the orb's size. That
 * leaves room for outbursts and stray blobs, for the long shape the orb takes while
 * it is moved, and for figures, which reach FIGURE_REACH radii from the orb's centre.
 */
const MARGIN = 0.45;
/**
 * Moving between the resting and the raised place, the way a drop of something thick is
 * drawn across. The end that leads sets off first, the end that trails follows a moment
 * later, and between them the orb is drawn out long and thin, then gathers itself round
 * again as the trailing end comes in. Each end starts slowly, is fastest half-way and
 * arrives slowly (see Glide), and so does the orb as a whole: nothing swings or bounces.
 * MOVE_SECONDS is how long each end takes, TRAIL_SECONDS how much later the trailing end
 * sets off: the whole move takes ORB_MOVE_SECONDS, about three quarters of a second. Sent back on
 * the way, an end turns from where it is and never passes the place it was heading for.
 */
const MOVE_SECONDS = 0.6;
const TRAIL_SECONDS = 0.12;
/** Seconds from the orb setting off for its other place until all of it is there. */
export const ORB_MOVE_SECONDS = MOVE_SECONDS + TRAIL_SECONDS;
/** How much thinner the trailing end is drawn than the leading one, per added orb height. */
const TAPER = 0.9;
/** Seconds to blend between idle and speaking. */
const BLEND_SECONDS = 0.5;
/** Following a real voice: how fast the orb rises to a louder sound and settles after it, in seconds. */
const VOICE_RISE_SECONDS = 0.05;
const VOICE_FALL_SECONDS = 0.22;
/** Sharper than this is not visible at orb size and only costs fill time. */
const MAX_PIXEL_RATIO = 3;

interface ShownLabel extends FigureLabel {
  /** The same text in the same place keeps its element from one figure to the next. */
  key: string;
}

/**
 * The voice assistant's orb, drawn live on a canvas (see orb-field.ts for the
 * picture itself). It is as wide as its parent box; a few blobs may reach slightly
 * outside it, more so while speaking.
 *
 * A box that is taller than it is wide gives the orb two places: resting at the
 * bottom of the box, and `raised` at the top. It flows from one to the other like a
 * drop: drawn out long on the way, round again on arrival.
 *
 * It starts empty, stays empty for `startDelay` ms, then builds up blob by blob
 * in a little over a second while already flowing. With "reduce motion" switched on it
 * shows one complete still picture instead.
 *
 * Give it a `figure` and the orb turns into it: the blobs fly to their places
 * and flow together into solid shapes. Set `figure` to `null` and they return
 * to the ball. A figure is larger than the orb: it reaches up to 1.7 times the
 * orb's radius in every direction, with one line of text below.
 */
@Component({
  selector: 'voicebot-orb',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div
      class="orb"
      role="img"
      [attr.aria-label]="name() || null"
      [attr.aria-hidden]="name() ? null : 'true'"
    >
      <canvas #canvas aria-hidden="true"></canvas>
      <!-- The few texts of a figure. Its description is in the orb's name, so these are not read twice. -->
      <div #texts class="texts" aria-hidden="true">
        @for (item of labels(); track item.key) {
          <span
            class="label"
            [class]="'label--' + item.look + ' label--' + item.align + ' label--' + item.edge"
            [style.left]="place(item.x)"
            [style.max-width]="
              item.width ? 'calc(var(--orb-unit, 100px) * ' + item.width + ')' : null
            "
            [style.top]="place(item.y)"
            animate.enter="text-in"
            animate.leave="text-out"
            >{{ item.text }}</span
          >
        }
        @if (figure()?.caption; as caption) {
          <p
            class="caption"
            [style.top]="captionTop"
            animate.enter="text-in"
            animate.leave="text-out"
          >
            {{ caption }}
          </p>
        }
      </div>
    </div>
  `,
  styles: `
    :host {
      display: block;
      width: 100%;
      height: 100%;
    }

    .orb {
      position: relative;
      width: 100%;
      height: 100%;
    }

    /* Placed and sized from the script, in whole pixels: see fit(). */
    canvas {
      position: absolute;
      left: 0;
      top: 0;
      pointer-events: none;
    }

    /* Texts are placed in the figure's own unit, the orb's radius, which the component keeps in --orb-unit. */
    .texts {
      position: absolute;
      inset: 0;
      pointer-events: none;
      color: var(--_navy, #00327d);
      font-size: clamp(11px, calc(var(--orb-unit, 100px) * 0.125), 15px);
      line-height: 1.25;
    }

    .label,
    .caption {
      position: absolute;
      margin: 0;
      white-space: pre-line;
    }

    .label {
      /* Its own width, not what is left of the box to the right of where it stands. */
      width: max-content;
      overflow-wrap: anywhere;
      max-width: calc(var(--orb-unit, 100px) * 1.9);
      translate: var(--shift-x, -50%) var(--shift-y, 0);
      text-align: center;
      transition:
        color 0.4s var(--_ease, ease-in-out),
        opacity 0.4s var(--_ease, ease-in-out);
    }

    .label--left {
      --shift-x: 0;
      text-align: left;
    }

    .label--right {
      --shift-x: -100%;
      text-align: right;
    }

    .label--middle {
      --shift-y: -50%;
    }

    .label--bottom {
      --shift-y: -100%;
    }

    .label--strong,
    .label--large {
      font-weight: 600;
    }

    .label--large {
      font-size: 1.45em;
    }

    /* Held back by its colour alone: any fainter and small text gets hard to read. */
    .label--faint {
      color: var(--_text-soft, #4d70a4);
    }

    .caption {
      left: 50%;
      width: max-content;
      max-width: calc(var(--orb-unit, 100px) * 4.3);
      translate: -50% 0;
      color: var(--_text-soft, #4d70a4);
      font-size: clamp(13px, calc(var(--orb-unit, 100px) * 0.14), 17px);
      text-align: center;
      text-wrap: balance;
    }

    /* A text arrives once the shape it belongs to has formed, and leaves quickly. */
    .text-in {
      animation: text-in 0.45s var(--_ease, ease-in-out) 0.8s both;
    }

    .text-out {
      animation: text-out 0.2s var(--_ease, ease-in-out) both;
    }

    @keyframes text-in {
      from {
        opacity: 0;
      }
    }

    @keyframes text-out {
      to {
        opacity: 0;
      }
    }

    @media (prefers-reduced-motion: reduce) {
      .text-in,
      .text-out {
        animation: none;
      }

      .label {
        transition: none;
      }
    }
  `,
})
export class VoicebotOrb {
  /** Accessible name of the orb. Without one the orb is hidden from assistive technology. */
  readonly label = input<string>('');
  /** Milliseconds to stay empty before the first blob appears, counted from the first render. */
  readonly startDelay = input<number>(0);
  /** While true the orb is livelier and throws outbursts past its outline, like a voice. */
  readonly speaking = input<boolean>(false);
  /**
   * A real voice to move to: a function that gives its loudness right now, 0..1. It is asked
   * every frame, and the orb follows it syllable by syllable. `speaking` still counts: the
   * livelier of the two is shown.
   */
  readonly level = input<(() => number) | null>(null);
  /**
   * In a box taller than wide: true puts the orb at the top of the box, false at the bottom.
   * A change moves it there.
   */
  readonly raised = input<boolean>(false);
  /** What the orb turns into (see figures/), or `null` for the orb itself. */
  readonly figure = input<OrbFigure | null>(null);

  protected readonly captionTop = this.place(CAPTION_Y);
  /** The orb's name, followed by what the figure shows. */
  protected readonly name = computed(() => {
    const label = this.label();
    const alt = this.figure()?.alt;
    return label && alt ? `${label}: ${alt}` : label;
  });
  protected readonly labels = computed<ShownLabel[]>(() =>
    (this.figure()?.labels ?? []).map((item) => ({
      ...item,
      key: `${item.x},${item.y},${item.align},${item.edge},${item.text}`,
    })),
  );

  private readonly canvas = viewChild.required<ElementRef<HTMLCanvasElement>>('canvas');
  private readonly texts = viewChild.required<ElementRef<HTMLElement>>('texts');
  private readonly host = inject<ElementRef<HTMLElement>>(ElementRef);
  private field = new OrbField();
  /** Draws again, and keeps drawing if motion is allowed. Set once drawing has begun. */
  private redraw = () => {};

  constructor() {
    const destroyRef = inject(DestroyRef);
    // Browser only, after the canvas exists. Nothing here needs change detection:
    // the canvas is painted directly from requestAnimationFrame.
    afterNextRender(() => {
      const stop = this.run();
      destroyRef.onDestroy(stop);
    });
    // A new figure or a new place must be drawn even when the orb is standing still
    // (reduced motion, off screen).
    effect(() => {
      this.figure();
      this.raised();
      this.redraw();
    });
  }

  /** A position in body radii from the orb's centre, as a CSS length from the box's edge. */
  protected place(value: number): string {
    return `calc(50% + var(--orb-unit, 100px) * ${value.toFixed(3)})`;
  }

  /** Starts drawing and returns the function that stops it and releases everything. */
  private run(): () => void {
    const host = this.host.nativeElement;
    const canvas = this.canvas().nativeElement;
    const texts = this.texts().nativeElement;
    const ctx = canvas.getContext('2d');
    if (!ctx) return () => {};
    // The orb takes the colours of the element it sits in, if the host page set them.
    const style = getComputedStyle(host);
    const brand = style.getPropertyValue('--css-voicebot-brand').trim();
    const navy = style.getPropertyValue('--css-voicebot-navy').trim();
    if (brand || navy) {
      this.field = new OrbField({ color: brand || undefined, accent: navy || undefined });
    }
    const field = this.field;

    const firstRender = performance.now();
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
    let frame = 0; // pending requestAnimationFrame, 0 = none
    let visible = true;
    let stopped = false;
    let lastDraw = 0;
    let blend = 0; // 0 silent .. 1 loud: follows the voice, moved a little every frame
    let lively = this.speaking() ? 1 : 0; // 0 idle .. 1 speaking, for when there is no voice to follow
    // Where the two ends of the orb are on the way: 0 resting .. 1 raised.
    const lead = new Glide(this.raised() ? 1 : 0);
    const trail = new Glide(lead.place);
    let centreX = 0;
    let raisedY = 0; // the orb's centre at the top of the box
    let restingY = 0; // and at the bottom
    let bodyRadius = 0;
    let unit = -1;
    let fitted = '';
    let textsAt = Number.NaN;

    /**
     * Lays the canvas over the host with a margin all round and matches its bitmap to its
     * size on screen. Returns false while there is nothing to draw on.
     */
    const fit = (): boolean => {
      const width = host.clientWidth;
      const height = host.clientHeight;
      const box = Math.min(width, height);
      if (box <= 0) return false;
      const ratio = Math.min(window.devicePixelRatio || 1, MAX_PIXEL_RATIO);
      const margin = Math.ceil(box * MARGIN);
      const size = `${width}x${height}x${ratio}`;
      if (size !== fitted) {
        fitted = size;
        canvas.style.left = `${-margin}px`;
        canvas.style.top = `${-margin}px`;
        canvas.style.width = `${width + 2 * margin}px`;
        canvas.style.height = `${height + 2 * margin}px`;
        canvas.width = Math.round((width + 2 * margin) * ratio);
        canvas.height = Math.round((height + 2 * margin) * ratio);
      }
      centreX = canvas.width / 2;
      raisedY = (margin + box / 2) * ratio;
      restingY = (margin + height - box / 2) * ratio;
      bodyRadius = (box * BODY * ratio) / 2;
      // The texts of a figure are placed in the same unit as its shapes.
      const radius = (box * BODY) / 2;
      if (radius !== unit) {
        unit = radius;
        host.style.setProperty('--orb-unit', `${radius}px`);
      }
      return true;
    };

    /** Keeps the texts of a figure around the orb's centre, wherever in the box the orb is. */
    const follow = () => {
      const ratio = canvas.width / (canvas.clientWidth || 1);
      const y = Math.round(
        (restingY + (raisedY - restingY) * ((lead.place + trail.place) / 2)) / ratio -
          canvas.clientHeight / 2,
      );
      if (y !== textsAt) {
        textsAt = y;
        texts.style.translate = `0 ${y}px`;
      }
    };

    const paint = (now: number) => {
      if (!fit()) return;
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      const goal = this.raised() ? 1 : 0;
      const wanted = this.figure();
      if (reducedMotion.matches) {
        // One complete still picture: no build-up, no delay, no outbursts, no travelling, no flight.
        lead.set(goal);
        trail.set(goal);
        if (field.figure !== wanted) field.show(wanted, ORB_STILL_TIME, 0);
        field.settle();
        follow();
        field.draw(ctx, centreX, goal ? raisedY : restingY, bodyRadius, ORB_STILL_TIME);
        return;
      }
      const elapsed = Math.min(0.1, Math.max(0, (now - lastDraw) / 1000));
      lastDraw = now;
      const voice = this.level();
      // Quick to rise with a syllable, slower to settle, so the orb does not flicker.
      const loud = voice ? Math.min(1, Math.max(0, voice() || 0)) : 0;
      blend +=
        (loud - blend) *
        (1 - Math.exp(-elapsed / (loud > blend ? VOICE_RISE_SECONDS : VOICE_FALL_SECONDS)));
      // Without a voice, `speaking` makes the orb lively. Whichever asks for more is followed.
      const target = this.speaking() ? 1 : 0;
      lively =
        target > lively
          ? Math.min(target, lively + elapsed / BLEND_SECONDS)
          : Math.max(target, lively - elapsed / BLEND_SECONDS);
      const energy = Math.max(blend, lively * lively * (3 - 2 * lively));
      const sinceFirstRender = (now - firstRender) / 1000;
      const build = sinceFirstRender - Math.max(0, this.startDelay()) / 1000;
      const time = ORB_STILL_TIME + sinceFirstRender;
      const built = build >= ORB_BUILD_SECONDS ? Infinity : build;
      const travel = raisedY - restingY;
      if (Math.abs(travel) < 1 || build <= 0) {
        // The two places are one, or nothing of the orb is there yet: it forms where it is wanted.
        lead.set(goal);
        trail.set(goal);
      } else {
        if (lead.goal !== goal) {
          lead.go(goal, now / 1000, MOVE_SECONDS);
          trail.go(goal, now / 1000, MOVE_SECONDS, TRAIL_SECONDS);
        }
        lead.at(now / 1000);
        trail.at(now / 1000);
      }
      // The orb reaches from one end to the other: as long as they are apart, and round
      // when they meet. Its trailing end is the thinner one. Turned round on the way, the
      // ends pass each other and it goes through round, so nothing here jumps.
      const apart = (lead.place - trail.place) * travel; // below 0: the leading end is the upper one
      const added = Math.abs(apart) / (2 * bodyRadius);
      if (field.figure !== wanted) field.show(wanted, time);
      follow();
      field.draw(
        ctx,
        centreX,
        restingY + travel * ((lead.place + trail.place) / 2),
        bodyRadius,
        time,
        built,
        energy,
        1 + added,
        TAPER * added * -Math.sign(apart),
      );
    };

    const tick = (now: number) => {
      frame = 0;
      // A removed element stops; a hidden one waits for `wake`.
      if (stopped || !host.isConnected) return;
      // At most about 60 pictures a second, also on faster screens.
      if (now - lastDraw >= 14) paint(now);
      if (visible && !reducedMotion.matches) frame = requestAnimationFrame(tick);
    };

    /** Draws now and keeps going if the orb is on screen and motion is allowed. */
    const wake = () => {
      if (stopped || frame) return;
      if (visible && !reducedMotion.matches) {
        frame = requestAnimationFrame(tick);
      } else {
        paint(performance.now());
      }
    };

    const resizes = new ResizeObserver(() => {
      // Repaint at once so a resize never shows a stretched or empty canvas.
      paint(performance.now());
      wake();
    });
    resizes.observe(host);

    const sightings =
      typeof IntersectionObserver === 'undefined'
        ? undefined
        : new IntersectionObserver((entries) => {
            visible = entries[entries.length - 1].isIntersecting;
            if (visible) wake();
          });
    sightings?.observe(host);

    const onMotionChange = () => {
      paint(performance.now());
      wake();
    };
    reducedMotion.addEventListener('change', onMotionChange);

    lastDraw = firstRender;
    this.redraw = wake;
    wake();

    return () => {
      stopped = true;
      this.redraw = () => {};
      if (frame) cancelAnimationFrame(frame);
      frame = 0;
      resizes.disconnect();
      sightings?.disconnect();
      reducedMotion.removeEventListener('change', onMotionChange);
    };
  }
}
