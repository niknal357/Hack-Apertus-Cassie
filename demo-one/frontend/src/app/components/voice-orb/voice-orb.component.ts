import {
  AfterViewInit,
  Component,
  ElementRef,
  input,
  OnDestroy,
  viewChild,
} from '@angular/core';
import { VoiceOrbState } from '../../models/protocol';

type Rgb = [number, number, number];

interface OrbPalette {
  /** Highlight side of the sphere. */
  light: Rgb;
  /** Body colour, also the colour of the glow. */
  mid: Rgb;
  /** Shadow side of the sphere. */
  deep: Rgb;
  /** Colour of the glow and of the rings: always the logo cyan, grey when muted. */
  halo: Rgb;
  /** Strength of the glow around the sphere, 0 to 1. */
  glow: number;
}

/*
 * One brand-blue sphere for every state (cyan highlight, navy shadow side, as in the team's
 * assistant mockup). The state changes its tone and its motion, not its hue:
 * listening is brighter and breathes with the microphone, speaking is deeper and sends out rings,
 * thinking lets the highlight circle, muted loses its colour.
 * Colours are the brand guide's values (styles.scss): cyan #00A4E0, light cyan #3EB3E2,
 * interactive blue #0078BB, navy #00327D and the navy tints.
 */
const PALETTES: Record<'idle' | 'listening' | 'thinking' | 'speaking' | 'muted', OrbPalette> = {
  idle: { light: [62, 179, 226], mid: [0, 164, 224], deep: [0, 50, 125], halo: [0, 164, 224], glow: 0.26 },
  listening: { light: [153, 219, 243], mid: [0, 164, 224], deep: [0, 120, 187], halo: [0, 164, 224], glow: 0.34 },
  thinking: { light: [62, 179, 226], mid: [0, 139, 202], deep: [0, 50, 125], halo: [0, 164, 224], glow: 0.22 },
  speaking: { light: [62, 179, 226], mid: [0, 120, 187], deep: [0, 50, 125], halo: [0, 164, 224], glow: 0.3 },
  muted: { light: [230, 235, 242], mid: [179, 194, 216], deep: [128, 152, 190], halo: [179, 194, 216], glow: 0.08 },
};

const rgba = (c: Rgb, alpha: number): string =>
  `rgba(${Math.round(c[0])}, ${Math.round(c[1])}, ${Math.round(c[2])}, ${alpha})`;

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
      :host {
        display: block;
        width: 100%;
        height: 100%;
      }

      .orb-wrap {
        width: 100%;
        height: 100%;
        position: relative;
        display: flex;
        align-items: center;
        justify-content: center;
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
  private readonly reducedMotion =
    typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;

  /** Colours and sizes ease towards their target so state changes never jump. */
  private current: OrbPalette = {
    light: [...PALETTES.idle.light],
    mid: [...PALETTES.idle.mid],
    deep: [...PALETTES.idle.deep],
    halo: [...PALETTES.idle.halo],
    glow: PALETTES.idle.glow,
  };
  private sizeRatio = 0.34;
  private ringStrength = 0;
  private spin = 0;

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
    const isCompact = this.compact();
    const rawLevel = Math.max(0, Math.min(1, this.getLevel()()));
    this.smoothLevel = this.smoothLevel * 0.72 + rawLevel * 0.28;
    const lvl = this.smoothLevel;
    const motion = this.reducedMotion ? 0 : 1;

    // Ease colours, size and ring strength towards the targets of the current state.
    const target = isMuted && (state === 'idle' || state === 'thinking') ? PALETTES.muted : PALETTES[state];
    const ease = 0.09;
    for (const key of ['light', 'mid', 'deep', 'halo'] as const) {
      for (let i = 0; i < 3; i++) {
        this.current[key][i] += (target[key][i] - this.current[key][i]) * ease;
      }
    }
    this.current.glow += (target.glow - this.current.glow) * ease;
    // The small orb in the top bar fills more of its box so it stays readable at 44 px.
    this.sizeRatio += ((isCompact ? 0.36 : 0.34) - this.sizeRatio) * 0.14;
    this.ringStrength += ((state === 'speaking' ? 1 : 0) - this.ringStrength) * 0.07;
    const { light, mid, deep, halo: haloColor, glow } = this.current;

    const minDim = Math.min(w, h);
    let radius = minDim * this.sizeRatio;
    if (state === 'idle') {
      radius += Math.sin(t * 1.7) * (minDim * 0.008) * motion;
    } else if (state === 'listening') {
      radius += Math.sin(t * 4.5) * (minDim * 0.006) * motion + lvl * (minDim * 0.035);
    } else if (state === 'thinking') {
      radius += Math.sin(t * 2.6) * (minDim * 0.014) * motion;
    } else if (state === 'speaking') {
      radius += Math.sin(t * 6.0) * (minDim * 0.004) * motion + lvl * (minDim * 0.035);
    }

    // 1. Rings that leave the sphere while the assistant speaks.
    if (this.ringStrength > 0.02 && motion) {
      const reach = Math.min(minDim * 0.5, radius * 1.36) - radius;
      ctx.lineWidth = Math.max(1, minDim * 0.006);
      for (let i = 0; i < 2; i++) {
        const phase = (t * 0.5 + i / 2) % 1;
        const alpha = (1 - phase) * (1 - phase) * (0.16 + lvl * 0.22) * this.ringStrength;
        ctx.strokeStyle = rgba(haloColor, alpha);
        ctx.beginPath();
        ctx.arc(cx, cy, radius + phase * reach, 0, Math.PI * 2);
        ctx.stroke();
      }
    }

    // 2. Soft glow around the sphere; it widens with the voice level while listening.
    const glowBoost = state === 'listening' ? lvl * 0.3 : 0;
    const glowRadius = Math.min(minDim * 0.5, radius * (1.36 + glowBoost));
    const halo = ctx.createRadialGradient(cx, cy, radius * 0.6, cx, cy, glowRadius);
    halo.addColorStop(0, rgba(haloColor, Math.min(0.6, glow + glowBoost * 0.5)));
    halo.addColorStop(0.62, rgba(haloColor, (glow + glowBoost * 0.5) * 0.4));
    halo.addColorStop(1, rgba(haloColor, 0));
    ctx.fillStyle = halo;
    ctx.beginPath();
    ctx.arc(cx, cy, glowRadius, 0, Math.PI * 2);
    ctx.fill();

    // 3. The sphere: a diagonal light-to-deep body, a deep lower right and a light upper left.
    ctx.save();
    ctx.beginPath();
    ctx.arc(cx, cy, radius, 0, Math.PI * 2);
    ctx.clip();

    const body = ctx.createLinearGradient(
      cx - radius * 0.82,
      cy - radius * 0.57,
      cx + radius * 0.82,
      cy + radius * 0.57,
    );
    body.addColorStop(0, rgba(light, 1));
    body.addColorStop(0.46, rgba(mid, 1));
    body.addColorStop(1, rgba(deep, 1));
    ctx.fillStyle = body;
    ctx.fillRect(cx - radius, cy - radius, radius * 2, radius * 2);

    const lightSide = ctx.createRadialGradient(
      cx - radius * 0.4,
      cy - radius * 0.52,
      0,
      cx - radius * 0.4,
      cy - radius * 0.52,
      radius * 1.12,
    );
    lightSide.addColorStop(0, rgba(light, 1));
    lightSide.addColorStop(1, rgba(light, 0));
    ctx.fillStyle = lightSide;
    ctx.fillRect(cx - radius, cy - radius, radius * 2, radius * 2);

    const deepSide = ctx.createRadialGradient(
      cx + radius * 0.36,
      cy + radius * 0.52,
      0,
      cx + radius * 0.36,
      cy + radius * 0.52,
      radius * 1.16,
    );
    deepSide.addColorStop(0, rgba(deep, 0.78));
    deepSide.addColorStop(1, rgba(deep, 0));
    ctx.fillStyle = deepSide;
    ctx.fillRect(cx - radius, cy - radius, radius * 2, radius * 2);

    // 4. The highlight. While thinking it circles slowly around the sphere's centre.
    if (state === 'thinking' && motion) {
      this.spin += 0.02;
    } else {
      // Return to the resting position by the shortest way.
      const rest = Math.round(this.spin / (Math.PI * 2)) * Math.PI * 2;
      this.spin += (rest - this.spin) * 0.08;
    }
    const restAngle = -2.19; // upper left
    const shineDist = radius * 0.46;
    const sx = cx + Math.cos(restAngle + this.spin) * shineDist;
    const sy = cy + Math.sin(restAngle + this.spin) * shineDist;
    ctx.translate(sx, sy);
    ctx.rotate(-0.42 + this.spin);
    ctx.scale(1, 0.72);
    const shine = ctx.createRadialGradient(0, 0, 0, 0, 0, radius * 0.46);
    shine.addColorStop(0, `rgba(255, 255, 255, ${isMuted && state === 'idle' ? 0.5 : 0.72})`);
    shine.addColorStop(1, 'rgba(255, 255, 255, 0)');
    ctx.fillStyle = shine;
    ctx.beginPath();
    ctx.arc(0, 0, radius * 0.46, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();

    ctx.restore();
  }
}
