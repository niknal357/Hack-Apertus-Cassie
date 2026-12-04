// Builds the custom element first, then the two host mockups, and assembles one static
// site in dist/site:  /  (index with links),  /web/,  /web/voice-agent/,  /mobile/,  /element/.
import { build as bundle } from 'esbuild';
import { execFileSync } from 'node:child_process';
import { cpSync, existsSync, mkdirSync, readdirSync, rmSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const dist = join(root, 'dist');
// The CLI's own entry file, run by this Node: node_modules/.bin/ng is a shell script that Windows cannot execute.
const ng = join(root, 'node_modules', '@angular', 'cli', 'bin', 'ng.js');
// NG_CLI_ANALYTICS=false keeps the Angular CLI from asking a question during unattended builds.
const env = { ...process.env, NG_CLI_ANALYTICS: 'false' };
const build = (project) =>
  execFileSync(process.execPath, [ng, 'build', project], { cwd: root, stdio: 'inherit', env });

rmSync(dist, { recursive: true, force: true });

build('voicebot-element');
// The hosts load the element under a stable file name.
cpSync(
  join(dist, 'voicebot-element', 'browser', 'main.js'),
  join(dist, 'voicebot-element', 'css-voicebot.js'),
);

build('mycss-web');
build('mycss-mobile');

const site = join(dist, 'site');
mkdirSync(site, { recursive: true });
cpSync(join(dist, 'mycss-web', 'browser'), join(site, 'web'), { recursive: true });
cpSync(join(dist, 'mycss-mobile', 'browser'), join(site, 'mobile'), { recursive: true });
// The voice agent is a page of its own, one level below the web login.
cpSync(join(dist, 'voicebot-element', 'browser'), join(site, 'web', 'voice-agent'), {
  recursive: true,
});
cpSync(join(dist, 'voicebot-element', 'browser'), join(site, 'element'), { recursive: true });
cpSync(join(dist, 'voicebot-element', 'css-voicebot.js'), join(site, 'element', 'css-voicebot.js'));
// Keep the third-party licence notices next to the bundles they belong to.
for (const [project, folder] of [
  ['mycss-web', 'web'],
  ['mycss-mobile', 'mobile'],
  ['voicebot-element', 'element'],
  ['voicebot-element', 'web/voice-agent'],
]) {
  const licences = join(dist, project, '3rdpartylicenses.txt');
  if (existsSync(licences)) {
    cpSync(licences, join(site, folder, '3rdpartylicenses.txt'));
  }
}
// The element contains pictogram outlines from Ionicons (MIT): its licence goes with every copy.
for (const folder of ['element', 'web', 'web/voice-agent', 'mobile']) {
  cpSync(
    join(root, 'node_modules', 'ionicons', 'LICENSE'),
    join(site, folder, 'ionicons-licence.txt'),
  );
}
cpSync(join(root, 'site'), site, { recursive: true });
// The live voice (live/voice-session.service.ts) finds the speech detector and its runtime at
// /assets/vad/ and /assets/onnx/, whatever the depth of the page that shows the element.
const modules = join(root, 'node_modules');
for (const [from, pattern, to] of [
  ['@ricky0123/vad-web/dist', /^(vad\.worklet\.bundle\.min\.js|silero_vad_v5\.onnx)$/, 'vad'],
  ['onnxruntime-web/dist', /^ort-wasm-simd-threaded.*\.(wasm|mjs)$/, 'onnx'],
]) {
  const out = join(site, 'assets', to);
  mkdirSync(out, { recursive: true });
  for (const name of readdirSync(join(modules, from))) {
    if (pattern.test(name)) cpSync(join(modules, from, name), join(out, name));
  }
}
// Only the figures gallery imports the FAQ stories.
await bundle({
  entryPoints: [join(root, 'projects/voicebot-element/src/app/orb/figures/faq/index.ts')],
  outfile: join(site, 'element', 'orb-faq.js'),
  bundle: true,
  format: 'esm',
  minify: true,
  target: 'es2022',
});
// The notice on trademarks, the font, the pictograms and the test voice goes with the site.
cpSync(join(root, 'NOTICE.md'), join(site, 'NOTICE.md'));

console.log(`\nSite ready: ${site}`);
