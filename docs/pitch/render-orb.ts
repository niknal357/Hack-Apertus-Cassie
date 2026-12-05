import { OrbField } from '../../src/mycss-mock/projects/voicebot-element/src/app/orb/orb-field';
import { writeFileSync } from 'node:fs';
import { figureFromCue } from '../../src/mycss-mock/projects/voicebot-element/src/app/orb/figures';
const f = (n: number) => +n.toFixed(2);
class SvgCtx {
  fillStyle: any = '#000'; globalAlpha = 1; d = ''; out: string[] = [];
  beginPath() { this.d = ''; }
  moveTo(x: number, y: number) { this.d += `M${f(x)} ${f(y)}`; }
  lineTo(x: number, y: number) { this.d += `L${f(x)} ${f(y)}`; }
  quadraticCurveTo(a: number, b: number, x: number, y: number) { this.d += `Q${f(a)} ${f(b)} ${f(x)} ${f(y)}`; }
  closePath() { this.d += 'Z'; }
  arc(x: number, y: number, r: number) { this.ellipse(x, y, r, r, 0); }
  ellipse(x: number, y: number, rx: number, ry: number, rot: number) {
    const c = Math.cos(rot), s = Math.sin(rot);
    const p = (t: number) => [x + rx * Math.cos(t) * c - ry * Math.sin(t) * s, y + rx * Math.cos(t) * s + ry * Math.sin(t) * c];
    const [ax, ay] = p(0), [bx, by] = p(Math.PI);
    const deg = f(rot * 180 / Math.PI);
    this.d += `M${f(ax)} ${f(ay)}A${f(rx)} ${f(ry)} ${deg} 1 1 ${f(bx)} ${f(by)}A${f(rx)} ${f(ry)} ${deg} 1 1 ${f(ax)} ${f(ay)}Z`;
  }
  fill() { if (this.d) this.out.push(`<path d="${this.d}" fill="${this.fillStyle}"${this.globalAlpha < 1 ? ` fill-opacity="${this.globalAlpha}"` : ''}/>`); }
}
const [time, energy, file] = [Number(process.argv[2] ?? 12), Number(process.argv[3] ?? 0), process.argv[4] ?? 'orb.svg'];
const orb = new OrbField();
const ctx = new SvgCtx();
// settle the field over a few frames so the motion state is natural
const cue = process.argv[5] ? JSON.parse(process.argv[5]) : null;
if (cue) { orb.update(time - 4); orb.show(figureFromCue(cue), time - 4, 0); }
for (let t = time - 2; t < time; t += 1 / 30) orb.update(t, Number.POSITIVE_INFINITY, energy);
orb.draw(ctx as any, 500, 500, 400, time, Number.POSITIVE_INFINITY, energy);
writeFileSync(file, `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000">${ctx.out.join('')}</svg>`);
console.log(file, ctx.out.length);
