"""Generate docs/latency.svg: time from the caller's last word to Cassie's first sound and first real word,
today vs the target (numbers from hackathon/ideation/realtime/synthesis.md; estimates until measured).

    python3 docs/latency_sketch.py docs/latency.svg

Standard library only.
"""
import sys

W, H = 1000, 470
X0, PX = 190, 150          # x of t = 0 s, pixels per second
FONT = "-apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
INK, SUB, GRID = "#111827", "#4B5563", "#E5E7EB"
FILL = {"wait": "#E5E7EB", "stt": "#DBEAFE", "llm": "#EDE9FE", "drop": "#FEE2E2", "clip": "#D1FAE5"}
EDGE = {"wait": "#9CA3AF", "stt": "#60A5FA", "llm": "#A78BFA", "drop": "#F87171", "clip": "#34D399"}
out = []


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text(x, y, s, size=12.5, weight=400, color=INK, anchor="middle"):
    out.append(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FONT}" font-size="{size}" font-weight="{weight}" '
               f'fill="{color}" text-anchor="{anchor}">{esc(s)}</text>')


def bar(t0, t1, y, kind, label="", dashed=False, h=30):
    x, w = X0 + t0 * PX, (t1 - t0) * PX
    da = ' stroke-dasharray="5 4"' if dashed else ""
    fill = "#FFFFFF" if dashed else FILL[kind]
    out.append(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" fill="{fill}" stroke="{EDGE[kind]}" '
               f'stroke-width="1.2"{da}/>')
    if label:
        text(x + w / 2, y + h / 2 + 4.5, label, 11.5, 500, INK)


def mark(t, y, label, color, anchor="start"):
    x = X0 + t * PX
    out.append(f'<line x1="{x:.1f}" y1="{y - 18}" x2="{x:.1f}" y2="{y + 30}" stroke="{color}" stroke-width="2"/>')
    text(x + (5 if anchor == "start" else -5), y - 7, label, 12, 700, color, anchor=anchor)


SOUND, WORD = "#047857", "#B91C1C"
text(40, 32, "Caller's last word → Cassie's first sound and first real word", 18, 700, anchor="start")
text(40, 52, "Warm machine, prepared or calculated answer. Estimates built from measured steps; "
     "measure on the demo setup.", 12, 400, SUB, anchor="start")

AY = 375
for s in range(6):
    x = X0 + s * PX
    out.append(f'<line x1="{x}" y1="80" x2="{x}" y2="{AY}" stroke="{GRID}" stroke-width="1"/>')
    text(x, AY + 18, f"{s} s", 12, 400, SUB)
out.append(f'<line x1="{X0}" y1="{AY}" x2="{X0 + 5 * PX}" y2="{AY}" stroke="{SUB}" stroke-width="1"/>')

rows = [
    (110, "Today", "demo-one as it runs", [
        (0, 0.75, "wait", "silence 0.75"), (0.75, 2.05, "stt", "upload + STT, 2 passes 1.3"),
        (2.05, 2.95, "drop", "8B phrase + TTS 0.9"), (2.95, 3.85, "llm", "70B 0.9"), (3.85, 4.3, "stt", "TTS 0.45")],
     [(2.95, "first sound 3.0 s", SOUND, "end"), (4.5, "first word 4.5 s", WORD, "end")], None),
    (205, "Target", "safe for Saturday", [
        (0, 0.45, "wait", "0.45"), (0.45, 1.35, "stt", "STT 1 pass 0.9"), (1.35, 2.05, "llm", "70B + check 0.7"),
        (2.05, 2.12, "clip", "")],
     [(0.45, "mhm 0.45 s", SOUND, "start"), (2.12, "first word 2.1 s", WORD, "start")], (2.12, 3.1)),
    (300, "Stretch", "streaming STT", [
        (0, 0.25, "wait", ""), (0.25, 0.55, "stt", "STT"), (0.55, 1.05, "llm", "70B 0.5"), (1.05, 1.12, "clip", "")],
     [(0.45, "mhm", SOUND, "end"), (1.12, "first word 1.1 s", WORD, "start")], (1.12, 2.1)),
]
for y, name, sub, bars, marks, writer in rows:
    text(40, y + 13, name, 14, 700, anchor="start")
    text(40, y + 29, sub, 11.5, 400, SUB, anchor="start")
    for t0, t1, kind, label in bars:
        bar(t0, t1, y, kind, label)
    if writer:
        bar(writer[0], writer[1], y, "llm", "+1 s if the 70B writes", dashed=True)
    for t, label, color, anchor in marks:
        mark(t, y, label, color, anchor)

# legend
LY = 430
items = [("wait", "end-of-turn wait"), ("stt", "STT / TTS"), ("llm", "70B + checks"),
         ("clip", "pre-rendered dialect clip"), ("drop", "8B thinking phrase (dropped)")]
x = 40
for kind, label in items:
    out.append(f'<rect x="{x}" y="{LY - 11}" width="14" height="14" fill="{FILL[kind]}" stroke="{EDGE[kind]}"/>')
    text(x + 20, LY, label, 12, 400, INK, anchor="start")
    x += 20 + 6.6 * len(label) + 26

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
       f'aria-label="Latency from the caller\'s last word: today first sound 3.0 s and first word 4.5 s; target first '
       f'sound 0.45 s and first word 2.1 s; with streaming STT 1.1 s">\n'
       f'<rect x="0" y="0" width="{W}" height="{H}" fill="#FFFFFF"/>\n' + "\n".join(out) + "\n</svg>\n")
open(sys.argv[1], "w").write(svg)
print("ok", len(svg))
