"""Score STT outputs on the 10 CSS clips.

References are the Standard German (or French) questions from data_description.md.
The speakers paraphrase in dialect, so WER is only meaningful *relative* between models.
The key-fact score checks what the voicebot actually needs: amounts, terms, polarity.
"""
import json, re, sys, glob, os
import jiwer

REF = {
 "01": "Grüezi. Ich rufe an, weil ich zum ersten Mal selber eine Arztrechnung bezahlen muss und ehrlich gesagt nicht ganz verstehe, wie das funktioniert. Auf meiner Versicherung steht etwas von Franchise und Selbstbehalt. Können Sie mir bitte einfach erklären, was der Unterschied ist und in welcher Reihenfolge ich diese Beträge bezahlen muss?",
 "02": "Ich möchte gern prüfen, ob ich das richtig verstanden habe. Nehmen wir an, meine Franchise beträgt 300 Franken und ich bekomme eine anerkannte Arztrechnung über 1’000 Franken. Wie viel müsste ich in diesem Beispiel selber bezahlen und wie viel würde die Versicherung übernehmen? Können Sie mir den Rechenweg bitte Schritt für Schritt erklären?",
 "03": "J'ai entendu dire qu'après la franchise, il faut encore payer dix pour cent de quote-part. Cela signifie-t-il que ces dix pour cent s'appliquent déjà à la facture entière, ou seulement au montant qui reste après la franchise ? Je voudrais simplement comprendre comment la facture est répartie.",
 "04": "J'ai reçu une facture de médecin de 200 francs. Cette année, je suis à peine allé chez le médecin et je ne sais pas exactement combien de ma franchise il me reste. Dois-je payer ces 200 francs entièrement moi-même, ou l'assurance prend-elle déjà une partie en charge ?",
 "05": "Meine Franchise habe ich dieses Jahr bereits erreicht. Jetzt habe ich eine weitere Rechnung von der Arztpraxis erhalten. Muss ich diese Rechnung jetzt gar nicht mehr selber bezahlen, oder kommt trotzdem noch ein Selbstbehalt dazu? Und gibt es eine Grenze, wie viel Selbstbehalt ich im Jahr bezahlen muss?",
 "06": "Ich war im Dezember beim Arzt und die Rechnung habe ich erst im Januar erhalten. Im Januar hatte ich dann gleich noch einen zweiten Termin. Ich bin unsicher, ob diese Kosten noch zur Franchise vom letzten Jahr zählen oder schon zum neuen Jahr. Können Sie mir erklären, wie das grundsätzlich geregelt ist?",
 "07": "Ich kann meine Franchise fürs nächste Jahr ändern und überlege, ob ich eine höhere oder eine tiefere nehmen soll. Ich war dieses Jahr nur selten beim Arzt. Welche Franchise würden Sie mir empfehlen, damit ich insgesamt möglichst wenig bezahle?",
 "08": "Ich habe gerade eine Rechnung bekommen und möchte wissen, wie viel ich davon selber zahlen muss. Ich kenne aber den Unterschied zwischen Franchise und Selbstbehalt nicht so gut. Können Sie mir sagen, was ich bezahlen muss?",
 "09": "Entschuldigung, könnten Sie mir das nochmals etwas einfacher erklären? Diese Versicherungsbegriffe verwirren mich. Vielleicht mit einem Beispiel: Wenn ich eine Rechnung über 1’000 Franken habe und meine Franchise 300 Franken beträgt, was zahle zuerst ich und was übernimmt danach die Versicherung?",
 "10": "Können Sie bitte nachschauen, wie viel meine letzte Behandlung gekostet hat und wie viel die CSS davon übernimmt? Ich habe die Rechnung vor mir und könnte Ihnen auch meine Versichertennummer und die Angaben darauf vorlesen.",
}

# Facts the voicebot needs; each is a regex on the normalised text. (*) = critical.
FACTS = {
 "01": [r"franchise", r"selbstbehalt", r"arzt ?rechnung|doktor ?rechnung", r"selber|selbst", r"reihenfolge"],
 "02": [r"\b300\b", r"\b1000\b", r"franchise", r"rechnung", r"rechenweg|schritt"],
 "03": [r"franchise", r"\b10\b|dix", r"quote ?part", r"factur"],
 "04": [r"\b200\b", r"franchise", r"m[ée]decin", r"assurance"],
 "05": [r"erreicht|aufgebraucht|ausgesch[öo]pft", r"franchise", r"selbstbehalt", r"grenze|maximum|limite", r"rechnung"],
 "06": [r"dezember", r"januar", r"franchise", r"letzt\w* jahr|vorjahr", r"neue\w* jahr"],
 "07": [r"franchise", r"n[äa]chst\w* jahr", r"h[öo]her|hoch", r"tiefer|tief|niedrig", r"empfehl"],
 "08": [r"rechnung", r"franchise", r"selbstbehalt", r"selber|selbst"],
 "09": [r"\b1000\b", r"\b300\b", r"franchise", r"rechnung", r"beispiel"],
 "10": [r"behandlung", r"\bcss\b", r"versicherte?n? ?nummer", r"rechnung"],
}
CRITICAL = {"02": [0, 1], "04": [0], "05": [0], "09": [0, 1], "03": [1]}

NUMWORDS = [  # longest first
 ("eintausend", "1000"), ("tausend", "1000"), ("dreihundert", "300"), ("zweihundert", "200"),
 ("einhundert", "100"), ("hundert", "100"), ("siebzig", "70"), ("zehn", "10"),
 ("deux cents", "200"), ("trois cents", "300"), ("mille", "1000"), ("dix", "10"),
]

def norm(t):
    t = t.lower().replace("ß", "ss").replace("’", "'")
    t = re.sub(r"(\d)['. ](\d{3})\b", r"\1\2", t)
    for w, d in NUMWORDS:
        t = re.sub(rf"\b{w}\b", d, t)
    t = re.sub(r"[^\w\s']", " ", t).replace("'", " ")
    return re.sub(r"\s+", " ", t).strip()

def score(path):
    r = json.load(open(path))
    rows, misses = [], []
    for clip, v in sorted(r["clips"].items()):
        k = clip[:2]
        hyp = norm(v["text"])
        hits = [bool(re.search(p, hyp)) for p in FACTS[k]]
        for i, h in enumerate(hits):
            if not h:
                misses.append(f"{k}:{FACTS[k][i]}" + (" (CRITICAL)" if i in CRITICAL.get(k, []) else ""))
        crit = [hits[i] for i in CRITICAL.get(k, [])]
        rows.append(dict(k=k, fr=k in ("03", "04"), wer=jiwer.wer(norm(REF[k]), hyp),
                         facts=sum(hits), n=len(hits), crit_ok=sum(crit), crit_n=len(crit),
                         rtf=v["secs"] / v["audio_s"], secs=v["secs"]))
    def agg(sel):
        s = [x for x in rows if sel(x)]
        return dict(wer=sum(x["wer"] for x in s) / len(s), facts=sum(x["facts"] for x in s) / sum(x["n"] for x in s),
                    crit=f'{sum(x["crit_ok"] for x in s)}/{sum(x["crit_n"] for x in s)}')
    return dict(model=r["model"], de=agg(lambda x: not x["fr"]), fr=agg(lambda x: x["fr"]),
                secs=sum(x["secs"] for x in rows) / len(rows), misses=misses)

if __name__ == "__main__":
    res = sorted((score(p) for p in glob.glob(os.path.join(sys.argv[1], "*.json"))),
                 key=lambda s: (-s["de"]["facts"], s["de"]["wer"]))
    print("| Model | CH-DE key facts | CH-DE critical numbers/polarity | CH-DE WER* | FR key facts | FR WER* | s/clip |")
    print("|---|---|---|---|---|---|---|")
    for s in res:
        print(f'| {s["model"]} | {s["de"]["facts"]:.0%} | {s["de"]["crit"]} | {s["de"]["wer"]:.0%} | '
              f'{s["fr"]["facts"]:.0%} | {s["fr"]["wer"]:.0%} | {s["secs"]:.1f} |')
    print()
    for s in res:
        print(f'- {s["model"]}: missed {", ".join(s["misses"]) or "nothing"}')
