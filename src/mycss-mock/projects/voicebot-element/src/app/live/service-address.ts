/**
 * Where the voice service is (the Java backend, src/voicebot-api): its health address and its
 * WebSocket.
 *
 * Without `service-url` it is the page's own site, as on the myCSS web portal, where the
 * gateway in front routes `/api/` and `/ws` to the backend. Inside the myCSS app the page comes
 * from the app itself (an Ionic WebView), so the app names the backend with `service-url`.
 */
export interface ServiceAddress {
  /** `GET` answers `{ "status": "ok", ... }` where the voice service runs. */
  readonly health: string;
  /** The conversation's WebSocket (protocol: demo-one/docs/protocol.md). */
  readonly socket: string;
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
  };
}
