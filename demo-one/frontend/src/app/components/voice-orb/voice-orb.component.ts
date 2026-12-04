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

    // Color palettes (warm amber/coral for assistant, cool sky/cyan for user, deep slate-teal for idle)
    let coreInner = '#38bdf8';
    let coreMid = '#0284c7';
    let coreOuter = 'rgba(14, 165, 233, 0)';
    let ringColor = 'rgba(56, 189, 248, 0.35)';

    if (state === 'speaking') {
      coreInner = '#fef08a';
      coreMid = '#f59e0b';
      coreOuter = 'rgba(249, 115, 22, 0)';
      ringColor = 'rgba(251, 146, 60, 0.5)';
    } else if (state === 'thinking') {
      coreInner = '#fde68a';
      coreMid = '#d97706';
      coreOuter = 'rgba(217, 119, 6, 0)';
      ringColor = 'rgba(245, 158, 11, 0.42)';
    } else if (state === 'listening') {
      coreInner = '#bae6fd';
      coreMid = '#0ea5e9';
      coreOuter = 'rgba(56, 189, 248, 0)';
      ringColor = 'rgba(56, 189, 248, 0.55)';
    } else if (isMuted) {
      coreInner = '#94a3b8';
      coreMid = '#334155';
      coreOuter = 'rgba(51, 65, 85, 0)';
      ringColor = 'rgba(148, 163, 184, 0.2)';
    } else {
      // Idle, active hands-free ready
      coreInner = '#fed7aa';
      coreMid = '#0f766e';
      coreOuter = 'rgba(15, 118, 110, 0)';
      ringColor = 'rgba(45, 212, 191, 0.3)';
    }

    const minDim = Math.min(w, h);
    let baseRadius = minDim * 0.27;
    if (state === 'idle') {
      baseRadius += Math.sin(t * 1.7) * (minDim * 0.015) + lvl * (minDim * 0.03);
    } else if (state === 'listening') {
      baseRadius += Math.sin(t * 4.5) * (minDim * 0.012) + lvl * (minDim * 0.095);
    } else if (state === 'thinking') {
      baseRadius += Math.sin(t * 2.1) * (minDim * 0.025);
    } else if (state === 'speaking') {
      baseRadius += Math.sin(t * 6.0) * (minDim * 0.01) + lvl * (minDim * 0.115);
    }

    // Outer ambient glow
    const glowRadius = baseRadius * (1.75 + lvl * 0.45);
    const glow = ctx.createRadialGradient(cx, cy, baseRadius * 0.2, cx, cy, glowRadius);
    glow.addColorStop(0, ringColor);
    glow.addColorStop(1, coreOuter);
    ctx.fillStyle = glow;
    ctx.beginPath();
    ctx.arc(cx, cy, glowRadius, 0, Math.PI * 2);
    ctx.fill();

    // Reactive ripple ring for listening / speaking
    if (state === 'speaking' || state === 'listening') {
      const waveAmp = state === 'speaking' ? 0.09 + lvl * 0.14 : 0.06 + lvl * 0.12;
      const points = 64;
      ctx.beginPath();
      for (let i = 0; i <= points; i++) {
        const angle = (i / points) * Math.PI * 2;
        const wobble =
          Math.sin(angle * 3 + t * 4.2) * waveAmp * 0.55 +
          Math.cos(angle * 5 - t * 3.1) * waveAmp * 0.45;
        const r = baseRadius * (1.18 + wobble);
        const x = cx + Math.cos(angle) * r;
        const y = cy + Math.sin(angle) * r;
        if (i === 0) {
          ctx.moveTo(x, y);
        } else {
          ctx.lineTo(x, y);
        }
      }
      ctx.closePath();
      ctx.strokeStyle = ringColor;
      ctx.lineWidth = Math.max(1.5, minDim * 0.014);
      ctx.stroke();
    }

    // Rotating subtle thinking arc
    if (state === 'thinking') {
      ctx.save();
      ctx.translate(cx, cy);
      ctx.rotate(t * 1.4);
      ctx.beginPath();
      ctx.arc(0, 0, baseRadius * 1.28, 0, Math.PI * 1.15);
      ctx.strokeStyle = 'rgba(251, 191, 36, 0.72)';
      ctx.lineWidth = Math.max(2, minDim * 0.018);
      ctx.lineCap = 'round';
      ctx.stroke();
      ctx.restore();
    }

    // Inner luminous sphere
    const offset = baseRadius * 0.24;
    const sphereGrad = ctx.createRadialGradient(
      cx - offset,
      cy - offset,
      baseRadius * 0.08,
      cx,
      cy,
      baseRadius
    );
    sphereGrad.addColorStop(0, coreInner);
    sphereGrad.addColorStop(0.58, coreMid);
    sphereGrad.addColorStop(1, 'rgba(7, 17, 31, 0.85)');

    ctx.fillStyle = sphereGrad;
    ctx.beginPath();
    ctx.arc(cx, cy, baseRadius, 0, Math.PI * 2);
    ctx.fill();

    // Subtle crisp rim highlight
    ctx.strokeStyle = 'rgba(255, 255, 255, 0.22)';
    ctx.lineWidth = 1;
    ctx.stroke();

    ctx.restore();
  }
}
