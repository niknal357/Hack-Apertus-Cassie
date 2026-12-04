"""Build chat-format parallel data (DE<->8 Swiss dialects) from open HF datasets.

Usage: python prep_real.py RAW_DIR OUT_DIR
Inputs (in RAW_DIR): wikipairs.parquet (absolak/swiss-german-wiki-pairs, CC-BY-SA-4.0),
city.parquet (i4ds/swiss-german-city-sentences_val).

Outputs (OUT_DIR):
  train/valid/test.jsonl   as before (test = city + wiki de2gsw rows)
  test_human.jsonl         city test rows only, de2gsw: human German source + human dialect reference
  test_gsw2de.jsonl        the same city test rows reversed (dialect -> Standard German, human reference)
Unlabelled wiki rows (dialect not in WIKI_MAP) are reverse-direction training rows with meta dialect
``unk`` (the system prompt for gsw2de does not name the dialect).
"""
import json, random, sys
from pathlib import Path
import pandas as pd

DIALECTS = {"ag": "Aargauerdeutsch", "be": "Berndeutsch", "bs": "Baseldeutsch", "gr": "Bündnerdeutsch",
            "lu": "Luzerndeutsch", "sg": "St. Galler Deutsch", "vs": "Walliserdeutsch", "zh": "Zürichdeutsch"}
WIKI_MAP = {"Baseldeutsch": "bs", "Baselbieterdeutsch": "bs", "Oberbaselbieterdeutsch": "bs",
            "Zürichdeutsch": "zh", "Berndeutsch": "be", "Senslerdeutsch": "be", "Solothurnerdeutsch": "be",
            "Ostschweizerisch": "sg", "Aargauerdeutsch": "ag", "Freiämterdeutsch": "ag",
            "Walliserdeutsch": "vs", "Luzerndeutsch": "lu", "Obwaldnerdeutsch": "lu", "Nidwaldnerdeutsch": "lu",
            "Innerschweizer Dialekt": "lu", "Bündnerdeutsch": "gr", "Walserdeutsch": "gr"}


def sys_prompt(direction: str, d: str) -> str:
    if direction == "de2gsw":
        return f"Übersetze ins {DIALECTS[d]}."
    return "Übersetze ins Hochdeutsche."


def ex(direction, d, src, tgt, source):
    return {"messages": [{"role": "system", "content": sys_prompt(direction, d)},
                         {"role": "user", "content": src.strip()},
                         {"role": "assistant", "content": tgt.strip()}],
            "meta": {"dir": direction, "dialect": d, "source": source}}


def main(raw: Path, out: Path):
    rng = random.Random(0)
    out.mkdir(parents=True, exist_ok=True)
    city = pd.read_parquet(raw / "city.parquet", columns=["sentence_ch", "dialect_code", "text"])
    wiki = pd.read_parquet(raw / "wikipairs.parquet")
    wiki = wiki[wiki.gsw_text.str.len() < 260]
    rows = {"train": [], "valid": [], "test": [], "test_human": [], "test_gsw2de": []}
    # city sentences: stratified 70/10/20 per dialect
    for d, g in city.groupby("dialect_code"):
        idx = list(g.index); rng.shuffle(idx)
        n = len(idx); nt = max(1, int(n * .2)); nv = max(1, int(n * .1))
        for split, ids in (("test", idx[:nt]), ("valid", idx[nt:nt + nv]), ("train", idx[nt + nv:])):
            for i in ids:
                r = city.loc[i]
                rows[split].append(ex("de2gsw", d, r.text, r.sentence_ch, "i4ds-city"))
                if split == "test":
                    rows["test_human"].append(ex("de2gsw", d, r.text, r.sentence_ch, "i4ds-city"))
                    rows["test_gsw2de"].append(ex("gsw2de", d, r.sentence_ch, r.text, "i4ds-city"))
                if split == "train":
                    rows[split].append(ex("gsw2de", d, r.sentence_ch, r.text, "i4ds-city"))
    # wiki: labelled rows -> de2gsw (cap per dialect), unlabelled -> gsw2de sample
    wiki["d"] = wiki.dialect.map(WIKI_MAP)
    lab = wiki[wiki.d.notna()]
    for d, g in lab.groupby("d"):
        g = g.sample(frac=1, random_state=0)
        nt = min(40, len(g) // 10)
        for _, r in g.iloc[:nt].iterrows():
            rows["test"].append(ex("de2gsw", d, r.de_text, r.gsw_text, "wiki"))
        for _, r in g.iloc[nt:nt + 1500].iterrows():
            rows["train"].append(ex("de2gsw", d, r.de_text, r.gsw_text, "wiki"))
    unl = wiki[wiki.d.isna()].sample(3000, random_state=0)
    for _, r in unl.iterrows():
        rows["train"].append(ex("gsw2de", "unk", r.gsw_text, r.de_text, "wiki"))
    for split, rs in rows.items():
        rng.shuffle(rs)
        with open(out / f"{split}.jsonl", "w") as f:
            for r in rs:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(split, len(rs), pd.Series([r["meta"]["dialect"] + ":" + r["meta"]["dir"] for r in rs]).value_counts().to_dict())


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
