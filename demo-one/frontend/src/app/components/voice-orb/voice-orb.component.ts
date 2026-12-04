import {
  AfterViewInit,
  Component,
  ElementRef,
  input,
  OnDestroy,
  viewChild,
} from '@angular/core';
import { VoiceOrbState } from '../../models/protocol';

@Component({
  selector: 'app-voice-orb',
  standalone: true,
  template: `
    <div
      class="orb-wrap"
      [class.compact]="compact()"
      [class.state-idle]="state() === 'idle'"
      [class.state-listening]="state() === 'listening'"
      [class.state-thinking]="state() === 'thinking'"
      [class.state-speaking]="state() === 'speaking'"
      [class.muted]="muted()"
    >
      <canvas #orbCanvas class="orb-canvas"></canvas>
    </div>
  `,
  styles: [
    `
      /* The visible circle is 54% of this box: 61.7% of the phone width makes the circle
         exactly the middle one of three vertical stripes (shell is capped at 430px). */
      .orb-wrap {
        width: min(61.7vw, 265px);
        height: min(61.7vw, 265px);
        position: relative;
        display: flex;
        align-items: center;
        justify-content: center;
        transition:
          width 380ms cubic-bezier(0.22, 1, 0.36, 1),
          height 380ms cubic-bezier(0.22, 1, 0.36, 1);
        flex-shrink: 0;
      }

      .orb-wrap.compact {
        width: 68px;
        height: 68px;
      }

      .orb-canvas {
        width: 100%;
        height: 100%;
        display: block;
      }
    `,
  ],
})
export class VoiceOrbComponent implements AfterViewInit, OnDestroy {
  readonly state = input.required<VoiceOrbState>();
  readonly compact = input(false);
  readonly muted = input(false);
  readonly getLevel = input.required<() => number>();

  private readonly canvasRef = viewChild.required<ElementRef<HTMLCanvasElement>>('orbCanvas');
  private rafId: number | null = null;
  private smoothLevel = 0;

  ngAfterViewInit(): void {
    const startTime = performance.now();
    const render = (now: number) => {
      this.drawFrame((now - startTime) / 1000);
      this.rafId = requestAnimationFrame(render);
    };
    this.rafId = requestAnimationFrame(render);
  }

  ngOnDestroy(): void {
    if (this.rafId !== null) {
      cancelAnimationFrame(this.rafId);
      this.rafId = null;
    }
  }

  private drawFrame(t: number): void {
    const canvas = this.canvasRef().nativeElement;
    const rect = canvas.getBoundingClientRect();
    if (rect.width < 2 || rect.height < 2) {
      return;
    }

    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const targetW = Math.round(rect.width * dpr);
    const targetH = Math.round(rect.height * dpr);
    if (canvas.width !== targetW || canvas.height !== targetH) {
      canvas.width = targetW;
      canvas.height = targetH;
    }

    const ctx = canvas.getContext('2d');
    if (!ctx) {
      return;
    }

    ctx.save();
    ctx.scale(dpr, dpr);
    const w = rect.width;
    const h = rect.height;
    const cx = w / 2;
    const cy = h / 2;
    ctx.clearRect(0, 0, w, h);

    const state = this.state();
    const isMuted = this.muted();
    const rawLevel = Math.max(0, Math.min(1, this.getLevel()()));
    this.smoothLevel = this.smoothLevel * 0.72 + rawLevel * 0.28;
    const lvl = this.smoothLevel;

    // One plain colour per state (r, g, b). The circle has no outline: it fades out softly.
    let rgb = '45, 212, 191'; // idle: teal
    if (state === 'speaking') {
      rgb = '251, 146, 60'; // assistant speaks: warm orange
    } else if (state === 'thinking') {
      rgb = '250, 204, 21'; // working: yellow
    } else if (state === 'listening') {
      rgb = '56, 189, 248'; // hears the user: sky blue
    } else if (isMuted) {
      rgb = '100, 116, 139'; // muted: grey
    }

    const minDim = Math.min(w, h);
    let baseRadius = minDim * 0.27;
    if (state === 'idle') {
      baseRadius += Math.sin(t * 1.7) * (minDim * 0.012);
    } else if (state === 'listening') {
      baseRadius += Math.sin(t * 4.5) * (minDim * 0.01) + lvl * (minDim * 0.06);
    } else if (state === 'thinking') {
      baseRadius += Math.sin(t * 2.6) * (minDim * 0.03);
    } else if (state === 'speaking') {
      baseRadius += Math.sin(t * 6.0) * (minDim * 0.008) + lvl * (minDim * 0.06);
    }

    const fadeRadius = baseRadius * 1.35;
    const fill = ctx.createRadialGradient(cx, cy, 0, cx, cy, fadeRadius);
    fill.addColorStop(0, `rgba(${rgb}, 0.95)`);
    fill.addColorStop(0.5, `rgba(${rgb}, 0.9)`);
    fill.addColorStop(0.74, `rgba(${rgb}, 0.55)`);
    fill.addColorStop(1, `rgba(${rgb}, 0)`);
    ctx.fillStyle = fill;
    ctx.beginPath();
    ctx.arc(cx, cy, fadeRadius, 0, Math.PI * 2);
    ctx.fill();

    ctx.restore();
  }
}
