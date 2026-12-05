"""Generate docs/architecture.svg: the team's voice pipeline (whiteboard of 4 Dec 2026), plain and labelled.

    python3 docs/architecture_sketch.py docs/architecture.svg

Standard library only. Each box: name, owner, what it does, time per step (measured unless marked ~).
"""
import sys

W, H = 1000, 1010
FONT = "-apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
INK, SUB, LINE, BOX = "#111827", "#4B5563", "#374151", "#FFFFFF"
ACCENT = "#B45309"      # dialect code line
out = []


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text(x, y, s, size=13, weight=400, color=INK, anchor="start"):
    out.append(f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" font-weight="{weight}" '
               f'fill="{color}" text-anchor="{anchor}">{esc(s)}</text>')


def box(x, y, w, h, title, owner, lines, dashed=False):
    da = ' stroke-dasharray="5 4"' if dashed else ""
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{BOX}" stroke="{LINE}" '
               f'stroke-width="1.3"{da}/>')
    text(x + 12, y + 21, title, 14.5, 700)
    if owner:
        text(x + w - 12, y + 21, owner, 12, 600, SUB, anchor="end")
    for i, l in enumerate(lines):
        text(x + 12, y + 41 + 17 * i, l, 12.5, 400, SUB)


def path(pts, label=None, lx=0, ly=0, color=LINE, dashed=False, anchor="start", head=True):
    d = "M" + " L".join(f"{x},{y}" for x, y in pts)
    da = ' stroke-dasharray="6 4"' if dashed else ""
    mk = f' marker-end="url(#{"a2" if color == ACCENT else "a1"})"' if head else ""
    out.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="1.5"{da}{mk}/>')
    if label:
        text(lx, ly, label, 11.5, 400, color if color == ACCENT else SUB, anchor=anchor)


# columns
L, C, R = 60, 370, 680
BW = 260

text(40, 34, "Cassie voice pipeline: one turn", 18, 700)
text(40, 54, "Team layout of 4 Dec 2026. Times per step: measured unless marked ~ (estimate). "
     "Details: ARCHITECTURE.md", 12, 400, SUB)

# row A: caller
box(C, 72, BW, 44, "Caller speaks", "", [])
text(C + 12, 108, "Swiss German, one of 8 dialects", 12.5, 400, SUB)

# row B
box(L, 160, BW, 88, "Dialect", "Samuel", ["profile canton or setting, kept per call", "opt-in voice classifier suggests BE/VS/SG",
                                          "caller confirms · 21-32 ms GPU per turn"], dashed=True)
box(C, 160, BW, 88, "STT", "Sy101", ["Swiss German Whisper → Standard German", "browser VAD ends the turn",
                                     "1.2 s GPU today · ~0.3-0.9 s target"])
# row C
box(L, 300, BW, 72, "RAG", "Samuel", ["CSS source cards, local lookup", "~0 ms"])
box(R, 300, BW, 72, "Request check", "niknal", ["emergency regex + 8B few-shot", "parallel to 70B · 0.14 s (p90 0.26)"])
# row D
box(C, 410, BW, 104, "Apertus v1.5 70B", "Samuel",
    ["harness: 70B reads → code routes, calculates", "→ prepared sentence, or 70B writes", "first token 0.39 s warm / 1.53 cold",
     "99 % of dev turns: prepared sentences"])
# row E
box(L, 560, BW, 72, "Response check", "Samuel · niknal", ["code checks every sentence (~0 ms)",
                                                          "8B only on 70B-written ones · 0.12 s"])
box(R, 560, BW, 72, "Screen", "Benaja", ["orb · captions · cost cards", "cards appear before the voice"])
# row F
box(C, 670, BW, 88, "Translator", "Benaja", ["Apertus 1.5B + LoRA, Std German → dialect",
                                             "0.25 s per sentence (M4)", "prepared sentences: translated in advance"])
# row G
box(C, 800, BW, 72, "TTS", "Sy101", ["css-tts: Qwen3-TTS voice clone (NVIDIA GPU)", "about 1.2 s for a short sentence"])
box(R, 800, BW, 72, "Filler clips", "Benaja", ["dialect \"mhm\" etc., voiced once per dialect", "play at end of turn · 0 ms"])
# row H
box(C, 915, BW, 44, "Caller hears + sees", "", [])
text(C + 12, 951, "answer in their own dialect", 12.5, 400, SUB)

# edges: caller
path([(C + 130, 116), (C + 130, 160)], "audio", C + 138, 143)
path([(C, 94), (L + 130, 94), (L + 130, 160)], "audio", L + 138, 112)
# STT -> RAG / request check / 70B
path([(C + 130, 248), (C + 130, 410)], "Standard German text", C + 138, 395)
path([(C + 130, 274), (L + 130, 274), (L + 130, 300)])
path([(C + 130, 274), (R + 130, 274), (R + 130, 300)])
out.append(f'<circle cx="{C + 130}" cy="274" r="3.5" fill="{LINE}"/>')
# RAG -> 70B, request check -> 70B
path([(L + 130, 372), (L + 130, 450), (C, 450)], "source cards", L + 138, 440)
path([(R + 130, 372), (R + 130, 450), (C + BW, 450)], "ok / stop and hand over", R + 122, 440, anchor="end")
# 70B -> response check, screen, translator
path([(C + 130, 514), (C + 130, 670)], "Standard German, sentence by sentence", C + 138, 655)
path([(C + 130, 538), (L + 130, 538), (L + 130, 560)])
path([(C + 130, 538), (R + 130, 538), (R + 130, 560)])
out.append(f'<circle cx="{C + 130}" cy="538" r="3.5" fill="{LINE}"/>')
# response check -> translator
path([(L + 130, 632), (L + 130, 694), (C, 694)], "release / block", L + 138, 686)
# translator -> TTS -> caller
path([(C + 130, 758), (C + 130, 800)], "dialect text", C + 138, 784)
path([(C + 130, 872), (C + 130, 915)], "audio", C + 138, 899)
# screen -> caller, filler -> caller
path([(R + BW, 596), (R + BW + 30, 596), (R + BW + 30, 930), (C + BW, 930)], "screen", R + BW + 24, 760,
     anchor="end")
path([(R + 130, 872), (R + 130, 945), (C + BW, 945)], "audio, first", R + 138, 900)
# dialect code -> translator + TTS
path([(L, 204), (L - 28, 204), (L - 28, 730), (C, 730)], color=ACCENT, dashed=True)
path([(L - 28, 730), (L - 28, 836), (C, 836)], color=ACCENT, dashed=True)
text(L - 20, 724, "dialect code", 11.5, 600, ACCENT)
text(L - 20, 830, "dialect code (voice)", 11.5, 600, ACCENT)

text(40, 990, "The caller hears only dialect: the Standard German TTS on the whiteboard was dropped. "
     "Dashed box = optional or in progress.", 12, 400, SUB)

defs = (f'<defs>'
        f'<marker id="a1" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        f'<path d="M0,0 L10,5 L0,10 z" fill="{LINE}"/></marker>'
        f'<marker id="a2" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        f'<path d="M0,0 L10,5 L0,10 z" fill="{ACCENT}"/></marker></defs>')
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
       f'aria-label="Cassie voice pipeline: caller audio to STT and dialect setting; Standard German text to RAG, '
       f'request check and Apertus 70B with harness; answer to screen, response check and translator; dialect text '
       f'to TTS; filler clips and audio back to the caller">\n{defs}\n'
       f'<rect x="0" y="0" width="{W}" height="{H}" fill="#FFFFFF"/>\n' + "\n".join(out) + "\n</svg>\n")
open(sys.argv[1], "w").write(svg)
print("ok", len(svg))
