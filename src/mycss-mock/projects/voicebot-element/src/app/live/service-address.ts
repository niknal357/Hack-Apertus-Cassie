/**
 * Where the voice service is (the Java backend, src/voicebot-api): its health address and its
 * WebSocket.
 *
 * Without `service-url` it is the page's own site, as on the myCSS web portal, where the
 * gateway in front routes `/api/` and `/ws` to the backend. Inside the myCSS app the page comes
 * from the app itself (an Ionic WebView), so the app names the backend with `service-url`.
 *
 * The speech detector's files (`assets/vad/`, `assets/onnx/`, served by the backend with the
 * site) are asked for in the same place: on the page's own site at the root, whatever the depth
 * of the page, or at `service-url`, so that such a host does not have to carry them.
 */
export interface ServiceAddress {
  /** `GET` answers `{ "status": "ok", ... }` where the voice service runs. */
  readonly health: string;
  /** The conversation's WebSocket (protocol: demo-one/docs/protocol.md). */
  readonly socket: string;
  /** The folder with the speech detector's model and worklet. */
  readonly vad: string;
  /** The folder with the speech detector's WebAssembly runtime. */
  readonly onnx: string;
}

/** The part of `location` that decides the address. */
export interface PageAddress {
  readonly protocol: string;
  readonly host: string;
  readonly href: string;
}

export function serviceAddress(serviceUrl: string, page: PageAddress): ServiceAddress {
  const own: ServiceAddress = {
    health: '/api/health',
    socket: `${page.protocol === 'https:' ? 'wss://' : 'ws://'}${page.host}/ws`,
    vad: '/assets/vad/',
    onnx: '/assets/onnx/',
  };
  const named = (serviceUrl ?? '').trim();
  if (!named) return own;
  let base: URL;
  try {
    base = new URL(named, page.href);
  } catch {
    return own;
  }
  if (base.protocol !== 'https:' && base.protocol !== 'http:') return own;
  const path = base.pathname.replace(/\/+$/, '');
  return {
    health: `${base.origin}${path}/api/health`,
    socket: `${base.protocol === 'https:' ? 'wss://' : 'ws://'}${base.host}${path}/ws`,
    vad: `${base.origin}${path}/assets/vad/`,
    onnx: `${base.origin}${path}/assets/onnx/`,
  };
}
