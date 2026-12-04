// Minimal static file server for dist/site (no dependencies). Usage: node scripts/serve-site.mjs [port]
// Requests under /api/ go on to the gen-ui backend (GENUI_URL), and /api/say and /api/voice to
// the speech service (SAY_URL, scripts/say-server.py), so that pages such as the showcase
// can ask the live model and its voice from the same origin, without CORS.
import { createReadStream, existsSync, statSync } from 'node:fs';
import { createServer, request as httpRequest } from 'node:http';
import { request as httpsRequest } from 'node:https';
import { dirname, extname, join, normalize, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const site = join(dirname(fileURLToPath(import.meta.url)), '..', 'dist', 'site');
const port = Number(process.argv[2] ?? process.env.PORT ?? 4300);
const backend = new URL(process.env.GENUI_URL ?? 'http://127.0.0.1:8790');
const speech = new URL(process.env.SAY_URL ?? 'http://127.0.0.1:8791');
for (const address of [backend, speech]) {
  if (address.protocol !== 'http:' && address.protocol !== 'https:') {
    throw new Error(`GENUI_URL and SAY_URL must be http or https addresses, not ${address.href}`);
  }
}
/** Where the speech service has what the pages ask for. */
const SPEECH = { '/api/say': '/say', '/api/voice': '/config' };
const types = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.json': 'application/json',
  '.png': 'image/png',
  '.woff2': 'font/woff2',
  '.txt': 'text/plain; charset=utf-8',
};

createServer((req, res) => {
  let url;
  let path;
  try {
    url = new URL(req.url ?? '/', 'http://localhost');
    path = decodeURIComponent(url.pathname);
  } catch {
    res.writeHead(400, { 'Content-Type': 'text/plain' }).end('Bad request');
    return;
  }
  if (url.pathname.startsWith('/api/')) {
    proxy(req, res, url);
    return;
  }
  let file = normalize(join(site, path));
  if (file !== site && !file.startsWith(site + sep)) {
    res.writeHead(403).end();
    return;
  }
  if (existsSync(file) && statSync(file).isDirectory()) {
    if (!path.endsWith('/')) {
      res.writeHead(301, { Location: `${url.pathname}/${url.search}` }).end();
      return;
    }
    file = join(file, 'index.html');
  }
  if (!existsSync(file)) {
    res.writeHead(404, { 'Content-Type': 'text/plain' }).end('Not found');
    return;
  }
  res.writeHead(200, {
    'Content-Type': types[extname(file)] ?? 'application/octet-stream',
    'X-Robots-Tag': 'noindex, nofollow',
    'Cache-Control': 'no-cache',
  });
  createReadStream(file).pipe(res);
}).listen(port, '127.0.0.1', () => console.log(`Serving ${site} at http://127.0.0.1:${port}/`));

/** Passes a request on to the backend and streams its answer back as it comes, line by line. */
function proxy(req, res, url) {
  const headers = {};
  if (req.headers['content-type']) headers['content-type'] = req.headers['content-type'];
  if (req.headers['content-length']) headers['content-length'] = req.headers['content-length'];
  const said = Object.hasOwn(SPEECH, url.pathname);
  const to = said
    ? new URL(SPEECH[url.pathname], speech)
    : new URL(url.pathname + url.search, backend);
  const out = (to.protocol === 'https:' ? httpsRequest : httpRequest)(
    to,
    { method: req.method, headers },
    (answer) => {
      res.writeHead(answer.statusCode ?? 502, {
        'Content-Type': answer.headers['content-type'] ?? 'application/octet-stream',
        'Cache-Control': 'no-cache',
      });
      answer.pipe(res);
    },
  );
  out.on('error', () => {
    if (!res.headersSent) {
      res
        .writeHead(502, { 'Content-Type': 'text/plain' })
        .end(`The ${said ? 'speech service' : 'gen-ui backend'} cannot be reached.`);
    } else {
      res.destroy();
    }
  });
  // The page stops reading when the answer is long enough: the backend can stop too.
  res.on('close', () => {
    if (!res.writableFinished) out.destroy();
  });
  req.pipe(out);
}
