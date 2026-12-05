"""Build Cassie_PitchDeck.pptx from deck.html, keeping the deck's motion.

Every slide is a 1920 x 1080 picture of the HTML slide. On top of that, as PowerPoint objects
that start on their own when the slide opens:
- every `.draw` line (the underline under "does") is a navy bar that wipes in from the left;
- on the solution slide the phone area is a video (the 3D phone with the real app clip, frame
  by frame from Chrome) that plays once and stays on its last frame;
- every moving orb (opening and end slide) is a seamless video loop of the real orb.

Run from docs/pitch:  uvx --with playwright --with python-pptx --with pillow python make_pptx.py
With `--demo demovid.mp4` the empty slide carries the demo film full-size, with sound, starting
when the slide opens (the film is not in the repo; `--out` writes the deck somewhere else).
Needs Google Chrome (H.264) and ffmpeg.
"""
import argparse
import pathlib
import subprocess
import tempfile

from lxml import etree
from playwright.sync_api import sync_playwright
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Emu
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
W, H, SCALE, FPS = 1280, 720, 1.5, 30
CLIP = (0, 0, 560, 720)  # phone area on the solution slide, in CSS px (x, y, w, h)
NAVY = RGBColor(0x00, 0x32, 0x7D)
OUT = HERE / "Cassie_PitchDeck.pptx"
ORB_LOOP, ORB_FADE = 14, 1  # seconds of orb per loop, and the cross-fade that hides the seam
P = "http://schemas.openxmlformats.org/presentationml/2006/main"

# One automatic step when the slide opens; {effects} run together inside it.
TIMING = """<p:timing xmlns:p="{P}"><p:tnLst><p:par>
<p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>
<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>
<p:par><p:cTn id="3" fill="hold"><p:stCondLst><p:cond delay="indefinite"/><p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond></p:stCondLst><p:childTnLst>
<p:par><p:cTn id="4" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>
{effects}
</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par>
</p:childTnLst></p:cTn>
<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>
<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq>
{media}
</p:childTnLst></p:cTn></p:par></p:tnLst>{build}</p:timing>"""

PLAY = """<p:par><p:cTn id="{id}" presetID="1" presetClass="mediacall" presetSubtype="0" fill="hold" nodeType="afterEffect">
<p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>
<p:cmd type="call" cmd="playFrom(0.0)"><p:cBhvr><p:cTn id="{id1}" dur="{dur}" fill="hold"/><p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr></p:cmd>
</p:childTnLst></p:cTn></p:par>"""

MEDIA = """<p:video><p:cMediaNode vol="80000"{mute}><p:cTn id="{id}"{repeat} fill="hold" display="0"><p:stCondLst><p:cond delay="indefinite"/></p:stCondLst></p:cTn>
<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cMediaNode></p:video>"""

# Wipe from the left, eased slow-fast-slow like the CSS animation (.8 s after .35 s).
WIPE = """<p:par><p:cTn id="{id}" presetID="22" presetClass="entr" presetSubtype="8" fill="hold" grpId="0" nodeType="afterEffect">
<p:stCondLst><p:cond delay="350"/></p:stCondLst><p:childTnLst>
<p:set><p:cBhvr><p:cTn id="{id1}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn><p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>
<p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set>
<p:animEffect transition="in" filter="wipe(left)"><p:cBhvr><p:cTn id="{id2}" dur="800" accel="50000" decel="50000"/><p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr></p:animEffect>
</p:childTnLst></p:cTn></p:par>"""


def seek(video, t):
    video.evaluate("(v, t) => new Promise(r => { v.onseeked = () => r(); v.currentTime = t; })", t)


def encode(frames, mp4):
    """H.264 from a list of PNG frames (even size, as yuv420p needs)."""
    listing = mp4.with_suffix(".txt")
    listing.write_text("".join(f"file '{f}'\nduration {1 / FPS}\n" for f in frames))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(listing), "-r", str(FPS),
                    "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
                    "-movflags", "+faststart", str(mp4)], check=True)


def record_orb(page, box, tmp, tag):
    """The real orb, stepped frame by frame through window.orbClock, made into a seamless loop:
    the first ORB_FADE seconds fade in from what comes right after the loop's end."""
    clip = {"x": box["x"], "y": box["y"], "width": box["width"], "height": box["height"]}
    n, fade = ORB_LOOP * FPS, ORB_FADE * FPS
    raw = []
    for f in range(n + fade):
        page.evaluate("t => new Promise(r => { window.orbClock = t; requestAnimationFrame(() => requestAnimationFrame(r)); })", f / FPS)
        fp = tmp / f"{tag}-raw{f:04d}.png"
        page.screenshot(path=fp, clip=clip)
        raw.append(fp)
    page.evaluate("delete window.orbClock")
    frames = []
    for k in range(n):
        fp = raw[k]
        if k < fade:
            fp = tmp / f"{tag}-loop{k:04d}.png"
            Image.blend(Image.open(raw[n + k]).convert("RGB"), Image.open(raw[k]).convert("RGB"), k / fade).save(fp)
        frames.append(fp)
    mp4 = tmp / f"{tag}.mp4"
    encode(frames, mp4)
    return mp4, frames[0]


def capture(tmp: pathlib.Path):
    slides = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=SCALE)
        page.goto((HERE / "deck.html").as_uri())
        page.evaluate("document.fonts.ready")
        # Lines that draw themselves become PowerPoint shapes, so the picture leaves them out.
        page.add_style_tag(content="html, body { overflow: hidden !important; } .draw { visibility: hidden !important; }")
        for i in range(page.locator("section.slide").count()):
            page.evaluate(f"window.scrollTo(0, {i * H})")
            page.wait_for_timeout(150)
            sec = page.locator("section.slide").nth(i)
            # Drawn size (without the animation's scaleX), in this slide's viewport coordinates.
            info = {"lines": sec.locator(".draw").evaluate_all(
                "els => els.map(e => { e.style.animation = 'none'; e.style.transform = 'none';"
                " const r = e.getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; })"), "videos": []}
            video = sec.locator("video.app")
            if video.count():
                video.evaluate("v => { v.pause(); v.removeAttribute('poster'); }")
                dur = video.evaluate("v => v.duration")
                frames = []
                for f in range(int(dur * FPS) + 1):
                    seek(video, min(f / FPS, dur - 0.001))
                    fp = tmp / f"phone{f:04d}.png"
                    page.screenshot(path=fp, clip=dict(zip(("x", "y", "width", "height"), CLIP)))
                    frames.append(fp)
                seek(video, 0)
                mp4 = tmp / f"phone{i}.mp4"
                encode(frames, mp4)
                info["videos"].append(dict(mp4=mp4, poster=frames[0], dur=dur, rect=CLIP, name="Cassie app clip", loop=False))
            orbs = sec.locator(".orb-s")
            for k in range(orbs.count()):
                box = orbs.nth(k).bounding_box()
                mp4, poster = record_orb(page, box, tmp, f"orb{i}-{k}")
                info["videos"].append(dict(mp4=mp4, poster=poster, dur=ORB_LOOP, name="Cassie orb", loop=True,
                                           rect=(box["x"], box["y"], box["width"], box["height"])))
            info["empty"] = sec.evaluate("s => s.children.length === 0")
            info["shot"] = tmp / f"slide{i}.png"
            page.screenshot(path=info["shot"])
            slides.append(info)
        browser.close()
    return slides


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", type=pathlib.Path, help="video for the first empty slide (full size, with sound)")
    ap.add_argument("--demo-poster", type=float, default=1.0, help="second of the demo shown before it plays")
    ap.add_argument("--out", type=pathlib.Path, default=OUT)
    args = ap.parse_args()
    with tempfile.TemporaryDirectory() as t:
        slides = capture(pathlib.Path(t))
        if args.demo:
            empty = next(s for s in slides if s["empty"])
            poster = pathlib.Path(t) / "demo-poster.png"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(args.demo_poster), "-i", str(args.demo),
                            "-frames:v", "1", str(poster)], check=True)
            dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                        str(args.demo)], capture_output=True, text=True, check=True).stdout)
            empty["videos"].append(dict(mp4=args.demo, poster=poster, dur=dur, rect=(0, 0, W, H), name="Demo film",
                                        loop=False, sound=True))
        prs = Presentation()
        prs.slide_width, prs.slide_height = Emu(12192000), Emu(6858000)  # 13.333 x 7.5 in, 16:9
        px = prs.slide_width / W
        for info in slides:
            slide = prs.slides.add_slide(prs.slide_layouts[6])
            slide.shapes.add_picture(str(info["shot"]), 0, 0, prs.slide_width, prs.slide_height)
            effects, media, build, nid = [], [], "", 5
            for x, y, w, h in info["lines"]:
                bar = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, *(round(v * px) for v in (x, y, w, h)))
                bar.adjustments[0] = 0.5
                bar.fill.solid()
                bar.fill.fore_color.rgb = NAVY
                bar.line.fill.background()
                bar.shadow.inherit = False
                bar.name = "Underline"
                effects.append(WIPE.format(id=nid, id1=nid + 1, id2=nid + 2, spid=bar.shape_id))
                build += f'<p:bldP spid="{bar.shape_id}" grpId="0" animBg="1"/>'
                nid += 3
            for v in info["videos"]:
                x, y, w, h = (round(c * px) for c in v["rect"])
                movie = slide.shapes.add_movie(str(v["mp4"]), x, y, w, h, poster_frame_image=str(v["poster"]), mime_type="video/mp4")
                movie.name = v["name"]
                effects.append(PLAY.format(id=nid, id1=nid + 1, dur=round(v["dur"] * 1000), spid=movie.shape_id))
                media.append(MEDIA.format(id=nid + 2, spid=movie.shape_id, repeat=' repeatCount="indefinite"' if v["loop"] else "",
                                           mute="" if v.get("sound") else ' mute="1"'))
                nid += 3
            if effects:
                old = slide._element.find(f"{{{P}}}timing")
                if old is not None:
                    slide._element.remove(old)
                slide._element.append(etree.fromstring(TIMING.format(
                    P=P, effects="\n".join(effects), media="\n".join(media), build=f"<p:bldLst>{build}</p:bldLst>" if build else "")))
        prs.save(args.out)
    print(f"{args.out}: {len(slides)} slides")


if __name__ == "__main__":
    main()
