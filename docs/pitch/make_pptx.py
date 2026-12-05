"""Build Cassie_PitchDeck.pptx from deck.html, with the app clip playing on the solution slide.

Every slide is a 1920 x 1080 picture of the HTML slide. On the solution slide the phone area
is a video (the 3D phone with the real app clip, frame by frame from Chrome) that starts on
its own when the slide opens and stays on its last frame.

Run from docs/pitch:  uvx --with playwright --with python-pptx python make_pptx.py
Needs Google Chrome (H.264) and ffmpeg.
"""
import copy
import pathlib
import subprocess
import tempfile

from lxml import etree
from playwright.sync_api import sync_playwright
from pptx import Presentation
from pptx.util import Emu

HERE = pathlib.Path(__file__).resolve().parent
W, H, SCALE, FPS = 1280, 720, 1.5, 30
CLIP = (0, 0, 560, 720)  # phone area on the solution slide, in CSS px (x, y, w, h)
OUT = HERE / "Cassie_PitchDeck.pptx"

AUTOPLAY = """<p:timing xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:tnLst><p:par>
<p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>
<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>
<p:par><p:cTn id="3" fill="hold"><p:stCondLst><p:cond delay="indefinite"/><p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond></p:stCondLst><p:childTnLst>
<p:par><p:cTn id="4" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>
<p:par><p:cTn id="5" presetID="1" presetClass="mediacall" presetSubtype="0" fill="hold" nodeType="afterEffect">
<p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>
<p:cmd type="call" cmd="playFrom(0.0)"><p:cBhvr><p:cTn id="6" dur="{dur}" fill="hold"/><p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr></p:cmd>
</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par>
</p:childTnLst></p:cTn>
<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>
<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq>
<p:video><p:cMediaNode vol="80000" mute="1"><p:cTn id="7" fill="hold" display="0"><p:stCondLst><p:cond delay="indefinite"/></p:stCondLst></p:cTn>
<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cMediaNode></p:video>
</p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>"""


def capture(tmp: pathlib.Path):
    shots, frames = [], []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=SCALE)
        page.goto((HERE / "deck.html").as_uri())
        page.evaluate("document.fonts.ready")
        page.add_style_tag(content="html, body { overflow: hidden !important; }")
        n = page.locator("section.slide").count()
        for i in range(n):
            page.evaluate(f"window.scrollTo(0, {i * H})")
            page.wait_for_timeout(150)
            video = page.locator(f"section.slide:nth-of-type({i + 1}) video.app")
            if video.count():
                video.evaluate("v => { v.pause(); v.removeAttribute('poster'); }")
                dur = video.evaluate("v => v.duration")
                for f in range(int(dur * FPS) + 1):
                    t = min(f / FPS, dur - 0.001)
                    video.evaluate("(v, t) => new Promise(r => { v.onseeked = () => r(); v.currentTime = t; })", t)
                    p = tmp / f"f{f:04d}.png"
                    page.screenshot(path=p, clip=dict(zip(("x", "y", "width", "height"), CLIP)))
                    frames.append(p)
                video.evaluate("(v, t) => new Promise(r => { v.onseeked = () => r(); v.currentTime = t; })", 0)
                vid_slide, vid_dur = i, dur
            p = tmp / f"slide{i}.png"
            page.screenshot(path=p)
            shots.append(p)
        browser.close()
    return shots, frames, vid_slide, vid_dur


def main():
    with tempfile.TemporaryDirectory() as t:
        tmp = pathlib.Path(t)
        shots, frames, vid_slide, vid_dur = capture(tmp)
        mp4 = tmp / "phone.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(tmp / "f%04d.png"),
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-movflags", "+faststart", str(mp4)], check=True)

        prs = Presentation()
        prs.slide_width, prs.slide_height = Emu(12192000), Emu(6858000)  # 13.333 x 7.5 in, 16:9
        px = prs.slide_width / W
        blank = prs.slide_layouts[6]
        for i, shot in enumerate(shots):
            slide = prs.slides.add_slide(blank)
            slide.shapes.add_picture(str(shot), 0, 0, prs.slide_width, prs.slide_height)
            if i == vid_slide:
                x, y, w, h = (round(v * px) for v in CLIP)
                movie = slide.shapes.add_movie(str(mp4), x, y, w, h, poster_frame_image=str(frames[0]), mime_type="video/mp4")
                movie.name = "Cassie app clip"
                old = slide._element.find("{http://schemas.openxmlformats.org/presentationml/2006/main}timing")
                if old is not None:
                    slide._element.remove(old)
                slide._element.append(etree.fromstring(AUTOPLAY.format(spid=movie.shape_id, dur=round(vid_dur * 1000))))
        prs.save(OUT)
    print(f"{OUT.name}: {len(shots)} slides, clip on slide {vid_slide + 1}")


if __name__ == "__main__":
    main()
