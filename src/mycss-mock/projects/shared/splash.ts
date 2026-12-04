/**
 * Shortest time the loading screen stays visible, counted from page start, in milliseconds.
 * The mockups load almost instantly, so without this the loading screen (which fades in
 * after 0.5 s, as in the real portal) would never be seen. Set to 0 to disable.
 */
const MIN_VISIBLE_MS = 1400;
const FADE_MS = 300;

/**
 * Fades out and removes the loading screen that index.html shows while the app starts.
 * Call it once the app has rendered.
 */
export function hideSplash(): void {
  const splash = document.getElementById('splash');
  if (!splash) {
    return;
  }
  const wait = Math.max(0, MIN_VISIBLE_MS - performance.now());
  setTimeout(() => {
    splash.classList.add('splash--hidden');
    setTimeout(() => splash.remove(), FADE_MS);
  }, wait);
}
