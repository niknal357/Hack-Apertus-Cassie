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
  /** Colour of the glow and of the rings. */
  halo: Rgb;
  /** Strength of the glow around the sphere, 0 to 1. */
  glow: number;
}

/*
 * One sphere in the brand's blues (cyan highlight, navy shadow side, as in the team's assistant
 * mockup). Each state has its own tone inside that family, so a glance tells them apart:
 *   waiting    the logo cyan over navy, calm, slow breath
 *   listening  light cyan without the navy shadow side, bright glow that follows the microphone
 *   thinking   periwinkle towards the login indigo, the highlight circles
 *   speaking   deep blue towards the indigo of the myCSS login gradient, rings leave the sphere
 *   muted      grey
 * Brand values (styles.scss): cyan #00A4E0, light cyan #3EB3E2, interactive blue #0078BB,
 * navy #00327D, login gradient #2E3B94 to #0065AA. The light cyan and periwinkle tones are lighter
 * variants of these, not new brand colours.
 */
type OrbTone = 'idle' | 'listening' | 'thinking' | 'speaking' | 'muted';

const PALETTES: Record<OrbTone, OrbPalette> = {
  idle: { light: [86, 190, 232], mid: [0, 164, 224], deep: [0, 50, 125], halo: [0, 164, 224], glow: 0.24 },
  listening: { light: [184, 232, 248], mid: [12, 176, 222], deep: [0, 120, 187], halo: [40, 180, 226], glow: 0.4 },
  thinking: { light: [184, 206, 248], mid: [88, 128, 224], deep: [42, 66, 166], halo: [92, 132, 226], glow: 0.26 },
  speaking: { light: [96, 164, 240], mid: [20, 92, 196], deep: [46, 59, 148], halo: [36, 96, 204], glow: 0.34 },
  muted: { light: [230, 235, 242], mid: [179, 194, 216], deep: [128, 152, 190], halo: [179, 194, 216], glow: 0.08 },
};

const STATES = ['idle', 'listening', 'thinking', 'speaking'] as const;

/** Share of the way to the target covered in `dt` seconds, for a move that takes about `tau`. */
const approach = (dt: number, tau: number): number => 1 - Math.exp(-dt / tau);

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
  /** How much of each state's own movement is in the picture right now (0 to 1, eased). */
  private weight: Record<(typeof STATES)[number], number> = {
    idle: 1,
    listening: 0,
    thinking: 0,
    speaking: 0,
  };
  private sizeRatio = 0.34;
  private spin = 0;
  /** Clock of the slow drift inside the sphere; it runs faster while something happens. */
  private flow = 0;
  private lastT = 0;
  /** Frames since the box last changed its size (the orb travels and shrinks with cards). */
  private stableFrames = 0;
  private lastBoxW = 0;
  private lastBoxH = 0;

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

    // Size of the bitmap. While the box travels and changes its size every frame, the bitmap is
    // not re-allocated each time: it only grows when it has to and is fitted once the box rests.
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const targetW = Math.round(rect.width * dpr);
    const targetH = Math.round(rect.height * dpr);
    if (Math.abs(rect.width - this.lastBoxW) < 0.5 && Math.abs(rect.height - this.lastBoxH) < 0.5) {
      this.stableFrames++;
    } else {
      this.stableFrames = 0;
    }
    this.lastBoxW = rect.width;
    this.lastBoxH = rect.height;
    if (canvas.width < targetW || canvas.height < targetH) {
      canvas.width = Math.max(canvas.width, targetW);
      canvas.height = Math.max(canvas.height, targetH);
    } else if (this.stableFrames === 12 && (canvas.width !== targetW || canvas.height !== targetH)) {
      canvas.width = targetW;
      canvas.height = targetH;
    }

    const ctx = canvas.getContext('2d');
    if (!ctx) {
      return;
    }

    const dt = Math.min(0.05, Math.max(0, t - this.lastT));
    this.lastT = t;

    ctx.save();
    ctx.setTransform(canvas.width / rect.width, 0, 0, canvas.height / rect.height, 0, 0);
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

    // Ease colours, size and each state's movement towards the targets of the current state.
    const tone: OrbTone = isMuted && (state === 'idle' || state === 'thinking') ? 'muted' : state;
    const target = PALETTES[tone];
    const colourStep = approach(dt, 0.26);
    for (const key of ['light', 'mid', 'deep', 'halo'] as const) {
      for (let i = 0; i < 3; i++) {
        this.current[key][i] += (target[key][i] - this.current[key][i]) * colourStep;
      }
    }
    this.current.glow += (target.glow - this.current.glow) * colourStep;
    const weightStep = approach(dt, 0.32);
    for (const s of STATES) {
      this.weight[s] += ((s === state ? 1 : 0) - this.weight[s]) * weightStep;
    }
    const wt = this.weight;
    // The small orb in the top bar fills more of its box so it stays readable at 44 px.
    this.sizeRatio += ((isCompact ? 0.36 : 0.34) - this.sizeRatio) * approach(dt, 0.12);
    const { light, mid, deep, halo: haloColor, glow } = this.current;

    // Each state moves in its own way; the weights blend them, so a change of state never jumps.
    const minDim = Math.min(w, h);
    const radius =
      minDim * this.sizeRatio +
      minDim *
        (wt.idle * Math.sin(t * 1.5) * 0.009 * motion +
          wt.listening * (Math.sin(t * 4.5) * 0.006 * motion + lvl * 0.04) +
          wt.thinking * Math.sin(t * 2.6) * 0.014 * motion +
          wt.speaking * (Math.sin(t * 6.0) * 0.004 * motion + lvl * 0.035));

    // 1. Rings that leave the sphere while the assistant speaks.
    if (wt.speaking > 0.02 && motion) {
      const reach = Math.min(minDim * 0.5, radius * 1.4) - radius;
      ctx.lineWidth = Math.max(1, minDim * 0.006);
      for (let i = 0; i < 3; i++) {
        const phase = (t * 0.42 + i / 3) % 1;
        const alpha = (1 - phase) * (1 - phase) * (0.18 + lvl * 0.24) * wt.speaking;
        ctx.strokeStyle = rgba(haloColor, alpha);
        ctx.beginPath();
        ctx.arc(cx, cy, radius + phase * reach, 0, Math.PI * 2);
        ctx.stroke();
      }
    }

    // 2. Soft glow around the sphere. It breathes while waiting and widens with the voice level
    //    while listening.
    const glowBoost = wt.listening * lvl * 0.3;
    const breath = wt.idle * (0.5 + 0.5 * Math.sin(t * 1.5)) * 0.06 * motion;
    const glowRadius = Math.min(minDim * 0.5, radius * (1.36 + glowBoost + breath * 0.6));
    const glowAlpha = Math.min(0.62, glow + glowBoost * 0.5 + breath);
    const halo = ctx.createRadialGradient(cx, cy, radius * 0.6, cx, cy, glowRadius);
    halo.addColorStop(0, rgba(haloColor, glowAlpha));
    halo.addColorStop(0.62, rgba(haloColor, glowAlpha * 0.4));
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

    // 4. Two soft patches that drift inside the sphere, so it never stands completely still.
    //    They move faster while the assistant listens, thinks or speaks.
    const activity = wt.listening * (0.5 + lvl) + wt.thinking * 0.9 + wt.speaking * (0.6 + lvl);
    this.flow += dt * (0.45 + activity * 1.3) * motion;
    const f = this.flow;
    const drift = (
      colour: Rgb,
      alpha: number,
      ax: number,
      ay: number,
      phase: number,
      size: number,
    ): void => {
      const px = cx + Math.cos(f * ax + phase) * radius * 0.42;
      const py = cy + Math.sin(f * ay + phase * 1.7) * radius * 0.42;
      const patch = ctx.createRadialGradient(px, py, 0, px, py, radius * size);
      patch.addColorStop(0, rgba(colour, alpha));
      patch.addColorStop(1, rgba(colour, 0));
      ctx.fillStyle = patch;
      ctx.fillRect(cx - radius, cy - radius, radius * 2, radius * 2);
    };
    drift(light, 0.34, 0.9, 1.3, 0.6, 0.7);
    drift(deep, 0.26, 0.7, 1.1, 3.4, 0.78);

    // 5. The highlight. While thinking it circles slowly around the sphere's centre.
    if (state === 'thinking' && motion) {
      this.spin += dt * 1.25;
    } else {
      // Return to the resting position by the shortest way.
      const rest = Math.round(this.spin / (Math.PI * 2)) * Math.PI * 2;
      this.spin += (rest - this.spin) * approach(dt, 0.2);
    }
    const restAngle = -2.19; // upper left
    const shineDist = radius * 0.46;
    const sx = cx + Math.cos(restAngle + this.spin) * shineDist;
    const sy = cy + Math.sin(restAngle + this.spin) * shineDist;
    ctx.translate(sx, sy);
    ctx.rotate(-0.42 + this.spin);
    ctx.scale(1, 0.72);
    const shine = ctx.createRadialGradient(0, 0, 0, 0, 0, radius * 0.46);
    shine.addColorStop(0, `rgba(255, 255, 255, ${tone === 'muted' ? 0.5 : 0.72})`);
    shine.addColorStop(1, 'rgba(255, 255, 255, 0)');
    ctx.fillStyle = shine;
    ctx.beginPath();
    ctx.arc(0, 0, radius * 0.46, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();

    ctx.restore();
  }
}
