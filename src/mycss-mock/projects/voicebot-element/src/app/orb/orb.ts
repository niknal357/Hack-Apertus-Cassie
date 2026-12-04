import {
  ChangeDetectionStrategy,
  Component,
  DestroyRef,
  ElementRef,
  afterNextRender,
  inject,
  input,
  viewChild,
} from '@angular/core';

import { ORB_BUILD_SECONDS, ORB_REACH, ORB_STILL_TIME, OrbField } from './orb-field';

/** Share of the host box (its shorter side) that the orb's body spans when idle. */
const BODY = 0.9;
/** The canvas is larger than the host so that outbursts and stray blobs are not cut off. */
const CANVAS = Math.ceil(BODY * ORB_REACH * 100) + 1; // percent of the host
/** Seconds to blend between idle and speaking. */
const BLEND_SECONDS = 0.5;
/** Sharper than this is not visible at orb size and only costs fill time. */
const MAX_PIXEL_RATIO = 3;

/**
 * The voice assistant's orb, drawn live on a canvas (see orb-field.ts for the
 * picture itself). It fills its parent box; a few blobs may reach slightly
 * outside it, more so while speaking.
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

    canvas {
      position: absolute;
      left: calc(50% - var(--orb-canvas) / 2);
      top: calc(50% - var(--orb-canvas) / 2);
      width: var(--orb-canvas);
      height: var(--orb-canvas);
      pointer-events: none;
    }
  `,
  host: { '[style.--orb-canvas]': 'canvasSize' },
})
export class VoicebotOrb {
  /** Accessible name of the orb. Without one the orb is hidden from assistive technology. */
  readonly label = input<string>('');
  /** Milliseconds to stay empty before the first blob appears, counted from the first render. */
  readonly startDelay = input<number>(0);
  /** While true the orb is livelier and throws outbursts past its outline, like a voice. */
  readonly speaking = input<boolean>(false);

  protected readonly canvasSize = `${CANVAS}%`;

  private readonly canvas = viewChild.required<ElementRef<HTMLCanvasElement>>('canvas');
  private readonly host = inject<ElementRef<HTMLElement>>(ElementRef);
  private field = new OrbField();

  constructor() {
    const destroyRef = inject(DestroyRef);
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
    let centre = 0;
    let bodyRadius = 0;

    /** Matches the canvas bitmap to its size on screen. Returns false while there is nothing to draw on. */
    const fit = (): boolean => {
      const box = Math.min(host.clientWidth, host.clientHeight);
      const ratio = Math.min(window.devicePixelRatio || 1, MAX_PIXEL_RATIO);
      const pixels = Math.round(canvas.clientWidth * ratio);
      if (box <= 0 || pixels <= 0) return false;
      if (canvas.width !== pixels || canvas.height !== pixels) {
        canvas.width = pixels;
        canvas.height = pixels;
      }
      centre = pixels / 2;
      bodyRadius = (box * BODY * ratio) / 2;
      return true;
    };

    const paint = (now: number) => {
      if (!fit()) return;
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      if (reducedMotion.matches) {
        // One complete still picture: no build-up, no delay, no outbursts.
        this.field.draw(ctx, centre, centre, bodyRadius, ORB_STILL_TIME);
        return;
      }
      const elapsed = Math.min(0.1, Math.max(0, (now - lastDraw) / 1000));
      lastDraw = now;
      const target = this.speaking() ? 1 : 0;
      blend =
        target > blend
          ? Math.min(target, blend + elapsed / BLEND_SECONDS)
          : Math.max(target, blend - elapsed / BLEND_SECONDS);
      const energy = blend * blend * (3 - 2 * blend);
      const sinceFirstRender = (now - firstRender) / 1000;
      const build = sinceFirstRender - Math.max(0, this.startDelay()) / 1000;
      this.field.draw(
        ctx,
        centre,
        centre,
        bodyRadius,
        ORB_STILL_TIME + sinceFirstRender,
        build >= ORB_BUILD_SECONDS ? Infinity : build,
        energy,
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
    wake();

    return () => {
      stopped = true;
      if (frame) cancelAnimationFrame(frame);
      frame = 0;
      resizes.disconnect();
      sightings?.disconnect();
      reducedMotion.removeEventListener('change', onMotionChange);
    };
  }
}
