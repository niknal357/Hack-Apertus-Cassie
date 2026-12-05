// Cassie's real orb, moving, for the deck: every <canvas class="orb-live"> gets its own OrbField
// (the voicebot's own code) and is redrawn each frame while its slide is on screen.
// Build: npx esbuild@0.24.0 orb-live.ts --bundle --format=iife --minify --outfile=assets/orb-live.js
import { OrbField } from '../../src/mycss-mock/projects/voicebot-element/src/app/orb/orb-field';

const ORB_STILL_TIME = 12; // the same moment the still orb.svg shows, so the PDF and the live orb match
const BREATH_SECONDS = 7; // one slow swell of movement and back

document.querySelectorAll<HTMLCanvasElement>('canvas.orb-live').forEach((canvas) => {
  const ctx = canvas.getContext('2d');
  if (!ctx) return;
  const field = new OrbField();
  const size = canvas.parentElement?.clientWidth || 210; // the canvas itself is hidden until it runs
  const scale = Math.min(3, window.devicePixelRatio || 1);
  canvas.width = canvas.height = Math.round(size * scale);
  ctx.scale(scale, scale);
  const start = performance.now();
  let visible = false;
  let frame = 0;
  const tick = (now: number) => {
    // make_pptx.py sets `orbClock` to step the orb frame by frame for the PowerPoint video.
    const clock = (window as { orbClock?: number }).orbClock;
    const t = typeof clock === 'number' ? clock : (now - start) / 1000;
    // A gentle, never-ending swell: the orb is always alive, never loud.
    const energy = 0.18 * (0.5 - 0.5 * Math.cos((2 * Math.PI * t) / BREATH_SECONDS));
    ctx.clearRect(0, 0, size, size);
    field.draw(ctx as never, size / 2, size / 2, size * 0.4, ORB_STILL_TIME + t, Number.POSITIVE_INFINITY, energy);
    frame = visible ? requestAnimationFrame(tick) : 0;
  };
  new IntersectionObserver((es) => es.forEach((e) => {
    visible = e.isIntersecting;
    if (visible && !frame) frame = requestAnimationFrame(tick);
  })).observe(canvas);
  canvas.classList.add('on');
});
