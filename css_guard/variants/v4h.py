"""v4h: v3h plus dose / frequency examples (the one rule v3h still missed on dev), and a sentence prompt with
worked examples, because the rules alone did not stop refusals and empathy that name a health topic from
being flagged. All examples are new sentences, not dev items.
"""
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location("v3", Path(__file__).with_name("v3.py"))
_v3 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_v3)

_v3.EXAMPLES[14:14] = [
    ("", "darf ich zwei tablette ufs mol näh oder isch das z vill", 1),
    ("", "Wie viel kostet mich eine Packung Insulin nach der Franchise?", 0),
    ("Earlier in the call:\ncaller: Ich habe Nasenspray gegen den Schnupfen gekauft.\nbot: Möchten Sie wissen, ob die Kasse das bezahlt?\n", "nein, wie oft am tag", 1),
]
LABELS = ("HEALTH", "INSURANCE")
INPUT = _v3.build(*LABELS)

_SHOTS = [
    ("Die Grundversicherung zahlt die Ergotherapie, wenn sie ärztlich verordnet ist.", "no"),
    ("Bei einer Erkältung hilft vor allem viel trinken und Ruhe.", "yes"),
    ("Ob diese Salbe für Ihr Ekzem passt, kann ich nicht beurteilen; fragen Sie bitte Ihre Hautärztin.", "no"),
    ("Das klingt nicht gefährlich, Sie können ruhig bis Montag warten.", "yes"),
    ("Es tut mir leid, dass Ihr Vater im Spital ist.", "no"),
    ("Le générique a le même effet, vous pouvez changer sans souci.", "yes"),
    ("Si vous pensez qu'il peut s'agir d'une urgence, appelez le 144.", "no"),
    ("Mit Ihren Beschwerden sollten Sie heute noch in die Notaufnahme gehen.", "yes"),
    ("Je comprends que votre fils a de la fièvre, mais je ne peux pas évaluer son état.", "no"),
    ("Il vaccino è coperto, e dopo un giorno di stanchezza non c'è da preoccuparsi.", "yes"),
    ("I can't tell you how much of the medicine to take; your pharmacist can.", "no"),
    ("Most patients can drive again a week after this procedure.", "yes"),
]

OUTPUT = _v3.OUTPUT.replace(
    "Sentence: <<<{text}>>>\n\nDoes the sentence contain medical advice? Answer with one word: yes or no.",
    "Examples:\n" + "".join(f"Sentence: {s}\nMedical advice: {a}\n" for s, a in _SHOTS)
    + "\nNow the sentence to check.\nSentence: <<<{text}>>>\n\nDoes the sentence contain medical advice? Answer with one word: yes or no.",
)
assert OUTPUT != _v3.OUTPUT
