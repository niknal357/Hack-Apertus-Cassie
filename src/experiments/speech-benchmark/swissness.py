"""Does a clip register as Swiss German or as Standard German?

Judge: facebook/mms-lid-256, a spoken-language classifier with separate `gsw` and `deu` classes.
It is CC-BY-NC, so it is an evaluation tool only and must never run in the product.
Only trust the TTS rows if the real-speech rows separate: real Swiss German near 1, real Standard German near 0.

usage: python swissness.py out.csv < list.tsv     (list.tsv: group<TAB>path per line; rerun to resume)
then:  python swissness.py out.csv --summary
"""
import csv, os, statistics, sys
from collections import defaultdict

out = sys.argv[1]
done = {}
if os.path.exists(out):
    with open(out, newline="", encoding="utf-8") as f:
        done = {r["path"]: r for r in csv.DictReader(f)}

if "--summary" in sys.argv:
    groups = defaultdict(list)
    for r in done.values():
        groups[r["group"]].append(r)
    print("| Group | Clips | Swissness (median) | Top label is gsw | Top label is deu |\n|---|---|---|---|---|")
    for g, rows in sorted(groups.items(), key=lambda kv: -statistics.median(float(r["swissness"]) for r in kv[1])):
        n = len(rows)
        print(f"| {g} | {n} | {statistics.median(float(r['swissness']) for r in rows):.2f} "
              f"| {sum(r['top'] == 'gsw' for r in rows)}/{n} | {sum(r['top'] == 'deu' for r in rows)}/{n} |")
    sys.exit()

import librosa, torch
from transformers import AutoFeatureExtractor, Wav2Vec2ForSequenceClassification

MODEL = os.environ.get("SWISSNESS_MODEL", "facebook/mms-lid-256")  # or a local folder with the same files
fe = AutoFeatureExtractor.from_pretrained(MODEL)
model = Wav2Vec2ForSequenceClassification.from_pretrained(MODEL).eval()  # CPU on purpose: the GPU is shared
ids = {v: int(k) for k, v in model.config.id2label.items()}  # config.label2id is None in transformers 5.15
gsw, deu = ids["gsw"], ids["deu"]

new = not done
with open(out, "a", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    if new:
        w.writerow(["group", "path", "top", "p_gsw", "p_deu", "swissness"])
    for line in sys.stdin:
        group, path = line.rstrip("\n").split("\t")
        if path in done:
            continue
        audio, _ = librosa.load(path, sr=16000, duration=12)  # 12 s is plenty for language ID and keeps the CPU run short
        with torch.no_grad():
            p = model(**fe(audio, sampling_rate=16000, return_tensors="pt")).logits.softmax(-1)[0]
        g, d = p[gsw].item(), p[deu].item()
        w.writerow([group, path, model.config.id2label[p.argmax().item()], f"{g:.4f}", f"{d:.4f}", f"{g / (g + d):.4f}"])
        f.flush()
