# /// script
# requires-python = ">=3.10"
# dependencies = ["playwright>=1.50,<2"]
# ///
"""Capture the gallery stage from headless Google Chrome, using the story's real clock."""
import argparse
import base64
import math
import re
import subprocess
import time
from pathlib import Path

from playwright.sync_api import sync_playwright


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question", help="FAQ id, e.g. switching-01")
    parser.add_argument("output", type=Path, help="PNG still or MP4 loop")
    parser.add_argument("--locale", choices=("de", "fr", "it", "en"), default="en")
    parser.add_argument("--phone", action="store_true", help="Emulate a 390 × 844 viewport")
    parser.add_argument("--step", type=int, default=1, help="One-based step for a PNG still")
    parser.add_argument("--base", default="http://127.0.0.1:4300")
    args = parser.parse_args()
    suffix = args.output.suffix.lower()
    if suffix not in (".png", ".mp4") or not re.fullmatch(r"[a-z]+-[0-9]{2}", args.question):
        parser.error("Use a topic-number id and a .png or .mp4 output path.")
    if args.output.exists():
        parser.error(f"Output already exists: {args.output}")
    if suffix == ".mp4" and args.step != 1:
        parser.error("--step selects a PNG still. MP4 records the whole story.")

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": 390, "height": 844} if args.phone else
                                {"width": 1280, "height": 800}, is_mobile=args.phone)
        page.goto(f"{args.base.rstrip('/')}/figures/?lang={args.locale}#faq={args.question}")
        seconds = page.evaluate("""async ([id, locale]) => {
          const { findFaq } = await import('../element/orb-faq.js');
          return findFaq(id)?.steps(locale).map(step => step.seconds);
        }""", [args.question, args.locale])
        if not seconds or not 1 <= args.step <= len(seconds):
            parser.error("Unknown question or step outside this story.")
        page.locator(f'[data-faq="{args.question}"]').wait_for()
        page.locator("#orb").click()
        stage = page.locator(".layout > .stage")
        stage.scroll_into_view_if_needed()
        page.evaluate("document.fonts.ready")
        time.sleep(1.6)  # Let the orb reform before the first cue arrives.
        clip = stage.evaluate("""el => {
          const r = el.getBoundingClientRect();
          return {x: r.left + scrollX, y: r.top + scrollY, width: r.width, height: r.height, scale: 1};
        }""")
        cdp = page.context.new_cdp_session(page)

        def frame():
            result = cdp.send("Page.captureScreenshot", {"format": "png", "clip": clip})
            return base64.b64decode(result["data"])

        # Dispatch the actual gallery button without scrolling its controls into the clip.
        page.locator(f'[data-faq="{args.question}"]').evaluate("button => button.click()")
        if suffix == ".png":
            page.wait_for_function("step => document.querySelector('#step').textContent.startsWith(step + ' /')",
                                   arg=args.step, timeout=70_000)
            time.sleep(1.5)
            args.output.write_bytes(frame())
        else:
            fps = 20
            total = math.ceil(sum(seconds) * fps)
            command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-n", "-f", "image2pipe",
                       "-framerate", str(fps), "-i", "-", "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2",
                       "-c:v", "libx264", "-pix_fmt", "yuv420p", str(args.output)]
            start = time.monotonic()
            with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
                written = 0
                while written < total:
                    time.sleep(max(0, start + written / fps - time.monotonic()))
                    image = frame()
                    # Preserve wall-clock timing even if a capture takes longer than a frame.
                    due = min(total, int((time.monotonic() - start) * fps) + 1)
                    for _ in range(written, due):
                        encoder.stdin.write(image)
                    written = due
                encoder.stdin.close()
                if encoder.wait():
                    raise RuntimeError("ffmpeg could not encode the capture")
        browser.close()
    print(args.output.resolve())


if __name__ == "__main__":
    main()
