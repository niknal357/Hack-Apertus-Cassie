"""Generate docs/architecture.svg, the hand-sketched version of the team whiteboard (rough.js-style strokes).

    python3 docs/architecture_sketch.py docs/architecture.svg

Standard library only. Edit the node(...) and arrow(...) calls below; the random seed keeps the wobble stable.
"""
import math
import random
import sys

rng = random.Random(7)
W, H = 1000, 1300
SANS = "Inter, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
HAND = "'Bradley Hand', 'Segoe Print', 'Chalkboard SE', 'Comic Sans MS', cursive"

C = {  # owner colours: stroke, fill
    "audio": ("#2F6FDE", "#EAF1FD"),     # Sy101
    "core": ("#7A4FD6", "#F2EDFD"),      # Samuel
    "check": ("#C2780A", "#FFF3DE"),     # niknal
    "voice": ("#0F8468", "#E4F5EF"),     # Benaja
    "caller": ("#1F2933", "#FFFFFF"),
    "ghost": ("#9AA5B1", "#F5F5F2"),
}
INK, SUB = "#1F2933", "#52606D"
out = []


def j(a=1.4):
    return rng.uniform(-a, a)


def rough_rect(x, y, w, h, r, stroke, fill, dash=False, width=2.0):
    def path(o):
        pts = [(x + r, y), (x + w - r, y), (x + w, y + r), (x + w, y + h - r), (x + w - r, y + h), (x + r, y + h),
               (x, y + h - r), (x, y + r)]
        p = [(px + j(o), py + j(o)) for px, py in pts]
        d = f"M{p[0][0]:.1f},{p[0][1]:.1f} L{p[1][0]:.1f},{p[1][1]:.1f} Q{x + w + j(o):.1f},{y + j(o):.1f} {p[2][0]:.1f},{p[2][1]:.1f}"
        d += f" L{p[3][0]:.1f},{p[3][1]:.1f} Q{x + w + j(o):.1f},{y + h + j(o):.1f} {p[4][0]:.1f},{p[4][1]:.1f}"
        d += f" L{p[5][0]:.1f},{p[5][1]:.1f} Q{x + j(o):.1f},{y + h + j(o):.1f} {p[6][0]:.1f},{p[6][1]:.1f}"
        d += f" L{p[7][0]:.1f},{p[7][1]:.1f} Q{x + j(o):.1f},{y + j(o):.1f} {p[0][0] + j(o):.1f},{p[0][1] + j(o):.1f}"
        return d
    da = ' stroke-dasharray="7 6"' if dash else ""
    out.append(f'<path d="{path(0.6)} Z" fill="{fill}" stroke="none"/>')
    out.append(f'<path d="{path(1.5)}" fill="none" stroke="{stroke}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"{da}/>')
    out.append(f'<path d="{path(2.2)}" fill="none" stroke="{stroke}" stroke-width="{width * 0.55:.2f}" stroke-opacity="0.45" stroke-linecap="round"{da}/>')


def text(x, y, s, size=15, weight=400, color=INK, anchor="middle", font=SANS, italic=False, rotate=None):
    st = ' font-style="italic"' if italic else ""
    tr = f' transform="rotate({rotate} {x} {y})"' if rotate is not None else ""
    s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    out.append(f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" font-weight="{weight}" '
               f'fill="{color}" text-anchor="{anchor}"{st}{tr}>{s}</text>')


def node(cx, cy, w, h, title, sub, owner, kind, dash=False, tag=None):
    s, f = C[kind]
    x, y = cx - w / 2, cy - h / 2
    rough_rect(x, y, w, h, 14, s, f, dash=dash)
    lines = sub if isinstance(sub, list) else [sub]
    ty = cy - 6 * len(lines) + 2
    text(cx, ty, title, 19, 700, INK)
    for i, l in enumerate(lines):
        text(cx, ty + 21 + 17 * i, l, 13, 400, SUB)
    if owner:
        # owner chip on the top edge
        cw = 9 + 7.3 * len(owner)
        rough_rect(x + w - cw - 10, y - 12, cw, 22, 10, s, "#FFFFFF", width=1.4)
        text(x + w - cw / 2 - 10, y + 4, owner, 12, 600, s)
    if tag:
        text(x + 12, y - 6, tag, 12, 600, s, anchor="start", font=HAND)


def arrow(d_pts, color=INK, dash=False, width=2.0, head=True, label=None, lpos=None, lcolor=None, lanchor="start",
          lrot=None):
    """d_pts: list of (x, y); drawn as a smooth Catmull-Rom curve with a little wobble."""
    pts = [(px + j(0.8), py + j(0.8)) for px, py in d_pts]
    pts[0], pts[-1] = d_pts[0], d_pts[-1]
    d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    if len(pts) == 2:
        (x0, y0), (x1, y1) = pts
        mx, my = (x0 + x1) / 2 + j(2.5), (y0 + y1) / 2 + j(2.5)
        d += f" Q{mx:.1f},{my:.1f} {x1:.1f},{y1:.1f}"
    else:
        for i in range(len(pts) - 1):
            p0 = pts[i - 1] if i > 0 else pts[i]
            p1, p2 = pts[i], pts[i + 1]
            p3 = pts[i + 2] if i + 2 < len(pts) else p2
            c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
            c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
            d += f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
    da = ' stroke-dasharray="7 6"' if dash else ""
    out.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round"{da}/>')
    if head:
        (xa, ya), (xb, yb) = d_pts[-2], d_pts[-1]
        ang = math.atan2(yb - ya, xb - xa)
        for s_ in (-1, 1):
            a = ang + math.pi + s_ * 0.45
            hx, hy = xb + 13 * math.cos(a) + j(0.6), yb + 13 * math.sin(a) + j(0.6)
            out.append(f'<path d="M{xb:.1f},{yb:.1f} L{hx:.1f},{hy:.1f}" stroke="{color}" stroke-width="{width}" '
                       f'stroke-linecap="round" fill="none"/>')
    if label:
        lx, ly = lpos
        text(lx, ly, label, 15, 400, lcolor or SUB, anchor=lanchor, font=HAND, rotate=lrot)


def dot(x, y, color=INK):
    out.append(f'<circle cx="{x}" cy="{y}" r="5" fill="{color}"/>')


# ---------------------------------------------------------------- paper + title
out.append(f'<rect x="0" y="0" width="{W}" height="{H}" rx="22" fill="#FCFBF7"/>')
for gy in range(40, H, 28):  # faint notebook lines
    out.append(f'<line x1="24" y1="{gy}" x2="{W - 24}" y2="{gy}" stroke="#ECE9E0" stroke-width="1"/>')
text(40, 58, "Cassie · voice pipeline", 34, 700, INK, anchor="start", font=HAND)
text(42, 84, "Hack Apertus Basel · CSS · team layout, 4 Dec 2026", 14, 400, SUB, anchor="start")

# ---------------------------------------------------------------- nodes
node(500, 150, 250, 64, "Caller speaks", "Swiss German, 8 dialects", None, "caller")
node(195, 290, 270, 92, "Detect dialect / language", ["probability per dialect", "profile canton + audio"], "Samuel", "core",
     dash=True, tag="in progress")
node(560, 290, 250, 92, "STT", ["Swiss German Whisper", "→ Standard German text"], "Sy101", "audio")
node(195, 470, 230, 80, "RAG", ["CSS source cards"], "Samuel", "core")
node(820, 470, 250, 80, "Request checker", ["emergency · medical", "in parallel with 70B"], "niknal", "check")
node(500, 630, 300, 100, "Apertus v1.5 70B", ["reads + writes Standard German", "code routes and calculates"], "Samuel", "core")
node(195, 800, 250, 84, "Animations / visuals", ["orb · captions · cards"], "Benaja", "voice")
node(820, 800, 250, 84, "Response checker", ["each sentence", "before it is spoken"], "niknal", "check")
node(560, 960, 270, 90, "Translator", ["Apertus 1.5B / 4B + LoRA", "Standard German → dialect"], "Benaja", "voice")
node(560, 1110, 250, 84, "TTS", ["dialect voice", "sentence by sentence"], "Sy101", "audio")
node(500, 1238, 300, 64, "Caller hears + sees", "answer in their own dialect", None, "caller")

# crossed-out Standard German TTS (dropped on the whiteboard)
rough_rect(245, 1080, 170, 58, 12, C["ghost"][0], C["ghost"][1], dash=True, width=1.6)
text(330, 1105, "Standard German TTS", 14, 600, "#7B8794")
text(330, 1124, "dropped", 12, 400, "#9AA5B1", font=HAND)
arrow([(252, 1088), (408, 1132)], color="#D64545", head=False, width=2.4)
arrow([(252, 1132), (408, 1088)], color="#D64545", head=False, width=2.4)

# ---------------------------------------------------------------- edges
# caller -> STT and -> detect
arrow([(530, 182), (552, 244)], label="audio", lpos=(553, 222))
arrow([(398, 182), (320, 205), (262, 244)], label="audio", lpos=(300, 196), lanchor="end")
# STT -> junction
arrow([(560, 336), (560, 372)], head=False)
dot(560, 376)
arrow([(552, 380), (420, 400), (300, 430)], label="text", lpos=(410, 393), lanchor="middle")       # -> RAG
arrow([(568, 380), (680, 400), (735, 428)], label="text", lpos=(660, 392), lanchor="middle")        # -> request checker
arrow([(548, 372), (380, 362), (262, 336)], dash=True, width=1.6, label="text helps too", lpos=(400, 352),
      lanchor="middle")                                                                              # -> detect
arrow([(560, 380), (540, 470), (520, 578)], label="Standard German", lpos=(548, 520))                # -> 70B
# RAG -> 70B
arrow([(195, 510), (230, 590), (348, 625)], label="sources", lpos=(215, 585), lanchor="end")
# request checker -> 70B (verdict)
arrow([(820, 510), (790, 600), (652, 628)], color=C["check"][0], dash=True, width=1.6, label="ok / hand over",
      lpos=(760, 590), lcolor=C["check"][0])
# 70B -> junction 2
arrow([(500, 680), (500, 712)], head=False)
dot(500, 716)
arrow([(492, 720), (380, 730), (322, 760)], label="text", lpos=(400, 742), lanchor="middle")        # -> visuals
arrow([(508, 720), (630, 730), (692, 762)], label="text", lpos=(620, 742), lanchor="middle")        # -> response checker
arrow([(500, 720), (515, 830), (540, 912)], label="Standard German", lpos=(380, 860))               # -> translator
# response checker -> translator (verdict)
arrow([(820, 842), (800, 925), (697, 952)], color=C["check"][0], dash=True, width=1.6, label="ok per sentence",
      lpos=(812, 918), lcolor=C["check"][0])
# translator -> TTS -> caller
arrow([(560, 1006), (560, 1066)], label="Swiss German", lpos=(572, 1043))
arrow([(560, 1153), (530, 1204)], label="audio", lpos=(553, 1186))
# visuals -> caller (screen)
arrow([(195, 843), (150, 1000), (190, 1190), (348, 1236)], label="screen", lpos=(140, 1100), lanchor="end")

# dialect probabilities: over the top, down the right side, into translator + TTS
pv = C["core"][0]
arrow([(110, 244), (88, 170), (190, 104), (500, 98), (840, 104), (955, 190), (968, 600), (950, 1000)], color=pv, dash=True,
      width=2.2, head=False)
dot(950, 1004, pv)
arrow([(946, 1008), (840, 1000), (697, 972)], color=pv, dash=True, width=2.2)
arrow([(950, 1008), (900, 1080), (687, 1108)], color=pv, dash=True, width=2.2)
text(978, 640, "dialect probabilities → translator + voice", 16, 400, pv, font=HAND, rotate=90)

# ---------------------------------------------------------------- legend (moved below the canvas content)
out_legend = []
LY = H + 10
def chip(x, kind, label):
    s, f = C[kind]
    out.append(f'<rect x="{x}" y="{LY}" width="18" height="18" rx="5" fill="{f}" stroke="{s}" stroke-width="2"/>')
    text(x + 26, LY + 14, label, 14, 400, INK, anchor="start")

H2 = H + 50
chip(40, "audio", "Sy101 · STT + TTS + browser audio")
chip(330, "core", "Samuel · backend, RAG, dialect")
chip(590, "check", "niknal · checks")
chip(740, "voice", "Benaja · translator + UI")
text(40, LY + 40, "dashed = in progress or advisory signal   ·   red cross = dropped on the whiteboard", 13, 400, SUB,
     anchor="start")

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H2 + 30}" width="{W}" height="{H2 + 30}" '
       f'role="img" aria-label="Cassie voice pipeline: caller audio to dialect detection and STT, Standard German text to RAG, '
       f'request checker and Apertus 70B, answer to visuals, response checker and translator, Swiss German to TTS and back '
       f'to the caller">\n'
       f'<rect x="0" y="0" width="{W}" height="{H2 + 30}" rx="22" fill="#FCFBF7"/>\n' + "\n".join(out) + "\n</svg>\n")
open(sys.argv[1], "w").write(svg)
print("ok", len(svg))
