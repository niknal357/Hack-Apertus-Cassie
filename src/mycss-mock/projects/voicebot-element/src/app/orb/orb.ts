import {
  ChangeDetectionStrategy,
  Component,
  DestroyRef,
  ElementRef,
  afterNextRender,
  effect,
  inject,
  input,
  viewChild,
} from '@angular/core';

import { ORB_BUILD_SECONDS, ORB_REACH, ORB_STILL_TIME, OrbField } from './orb-field';

/** Share of the host box (its shorter side) that the orb's body spans when idle. */
const BODY = 0.9;
/**
 * The canvas is larger than the host on every side, by this share of the orb's size. That
 * leaves room for outbursts and stray blobs, and for the long shape the orb takes while
 * it is moved.
 */
const MARGIN = 0.45;
/**
 * Moving between the resting and the raised place, the way a drop of something thick is
 * drawn across. The end that leads sets off first, the end that trails follows in its own
 * time, and between them the orb is drawn out long and thin, then gathers itself round
 * again as the trailing end comes in. Each end eases out and in and never passes its
 * place, so nothing swings or bounces. LEAD and TRAIL are how fast each end follows (1/s):
 * the whole move takes a good half second.
 */
const LEAD = 12;
const TRAIL = 5.5;
/** How much thinner the trailing end is drawn than the leading one, per added orb height. */
const TAPER = 0.9;
/** Seconds to blend between idle and speaking. */
const BLEND_SECONDS = 0.5;
/** Following a real voice: how fast the orb rises to a louder sound and settles after it, in seconds. */
const VOICE_RISE_SECONDS = 0.05;
const VOICE_FALL_SECONDS = 0.22;
/** Sharper than this is not visible at orb size and only costs fill time. */
const MAX_PIXEL_RATIO = 3;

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
 * in about 1.4 s while already flowing. With "reduce motion" switched on it
 * shows one complete still picture instead.
 */
@Component({
  selector: 'voicebot-orb',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div
      class="orb"
      role="img"
      [attr.aria-label]="label() || null"
      [attr.aria-hidden]="label() ? null : 'true'"
    >
      <canvas #canvas aria-hidden="true"></canvas>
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
   * every frame. While one is set the orb follows it syllable by syllable and `speaking` is ignored.
   */
  readonly level = input<(() => number) | null>(null);
  /**
   * In a box taller than wide: true puts the orb at the top of the box, false at the bottom.
   * A change moves it there.
   */
  readonly raised = input<boolean>(false);

  private readonly canvas = viewChild.required<ElementRef<HTMLCanvasElement>>('canvas');
  private readonly host = inject<ElementRef<HTMLElement>>(ElementRef);
  private field = new OrbField();
  /** Draws the orb again if it is not being drawn all the time anyway. Set once drawing has begun. */
  private redraw = () => {};

  constructor() {
    const destroyRef = inject(DestroyRef);
    // A still orb (reduced motion, or out of sight) has to be told that its place changed.
    effect(() => {
      this.raised();
      this.redraw();
    });
    // Browser only, after the canvas exists. Nothing here needs change detection:
    // the canvas is painted directly from requestAnimationFrame.
    afterNextRender(() => {
      const stop = this.run();
      destroyRef.onDestroy(stop);
    });
  }

  /** Starts drawing and returns the function that stops it and releases everything. */
  private run(): () => void {
    const host = this.host.nativeElement;
    const canvas = this.canvas().nativeElement;
    const ctx = canvas.getContext('2d');
    if (!ctx) return () => {};
    // The orb takes the brand colour of the element it sits in, if the host page set one.
    const brand = getComputedStyle(host).getPropertyValue('--css-voicebot-brand').trim();
    if (brand) this.field = new OrbField({ color: brand });

    const firstRender = performance.now();
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
    let frame = 0; // pending requestAnimationFrame, 0 = none
    let visible = true;
    let stopped = false;
    let lastDraw = 0;
    let blend = this.speaking() ? 1 : 0; // 0 idle .. 1 speaking, moved a little every frame
    // Where the two ends of the orb are on the way: 0 resting .. 1 raised.
    let lead = this.raised() ? 1 : 0;
    let leadSpeed = 0;
    let trail = lead;
    let trailSpeed = 0;
    let centreX = 0;
    let raisedY = 0; // the orb's centre at the top of the box
    let restingY = 0; // and at the bottom
    let bodyRadius = 0;
    let fitted = '';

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
      return true;
    };

    const paint = (now: number) => {
      if (!fit()) return;
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      const goal = this.raised() ? 1 : 0;
      if (reducedMotion.matches) {
        // One complete still picture: no build-up, no delay, no outbursts, and no travelling.
        lead = trail = goal;
        leadSpeed = trailSpeed = 0;
        this.field.draw(ctx, centreX, goal ? raisedY : restingY, bodyRadius, ORB_STILL_TIME);
        return;
      }
      const elapsed = Math.min(0.1, Math.max(0, (now - lastDraw) / 1000));
      lastDraw = now;
      const voice = this.level();
      let energy: number;
      if (voice) {
        // Quick to rise with a syllable, slower to settle, so the orb does not flicker.
        const target = Math.min(1, Math.max(0, voice() || 0));
        const seconds = target > blend ? VOICE_RISE_SECONDS : VOICE_FALL_SECONDS;
        blend += (target - blend) * (1 - Math.exp(-elapsed / seconds));
        energy = blend;
      } else {
        const target = this.speaking() ? 1 : 0;
        blend =
          target > blend
            ? Math.min(target, blend + elapsed / BLEND_SECONDS)
            : Math.max(target, blend - elapsed / BLEND_SECONDS);
        energy = blend * blend * (3 - 2 * blend);
      }
      const sinceFirstRender = (now - firstRender) / 1000;
      const build = sinceFirstRender - Math.max(0, this.startDelay()) / 1000;
      const time = ORB_STILL_TIME + sinceFirstRender;
      const built = build >= ORB_BUILD_SECONDS ? Infinity : build;
      const travel = raisedY - restingY;
      if (Math.abs(travel) < 1) {
        // The two places are one.
        lead = trail = goal;
        leadSpeed = trailSpeed = 0;
      } else if (lead !== goal || trail !== goal) {
        // Small steps keep the two ends steady whatever the frame rate.
        for (let left = elapsed; left > 0; left -= 0.004) {
          const step = Math.min(0.004, left);
          leadSpeed += (LEAD * LEAD * (goal - lead) - 2 * LEAD * leadSpeed) * step;
          lead += leadSpeed * step;
          trailSpeed += (TRAIL * TRAIL * (goal - trail) - 2 * TRAIL * trailSpeed) * step;
          trail += trailSpeed * step;
        }
        // Arrived and still: stop exactly there.
        if (
          Math.abs(goal - lead) < 0.0005 &&
          Math.abs(goal - trail) < 0.0005 &&
          Math.abs(leadSpeed) < 0.005 &&
          Math.abs(trailSpeed) < 0.005
        ) {
          lead = trail = goal;
          leadSpeed = trailSpeed = 0;
        }
      }
      // The orb reaches from one end to the other: as long as they are apart, and round
      // when they meet. Its trailing end is the thinner one. Turned round on the way, the
      // ends pass each other and it goes through round, so nothing here jumps.
      const apart = (lead - trail) * travel; // below 0: the leading end is the upper one
      const added = Math.abs(apart) / (2 * bodyRadius);
      this.field.draw(
        ctx,
        centreX,
        restingY + travel * ((lead + trail) / 2),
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
