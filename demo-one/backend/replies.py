"""Replies that must be exactly right, so no model words them: emergencies, changing the franchise, pregnancy, no recommendation.
Rules and wording: hackathon/partners/css/legal-rules.md. Keyword rules only, they know the phrasings they know."""
import re
from datetime import date

from calc_speech import NOTHING_YET

# ---------------------------------------------------------------- emergency
EMERGENCY = {  # kind of emergency -> language -> sentences
    "medical": {
        "de": ["Wenn es ein Notfall sein könnte, rufen Sie sofort 144 an.",
               "Bitte warten Sie nicht wegen der Kosten: Die Gesundheit geht jetzt vor."],
        "fr": ["S'il peut s'agir d'une urgence, appelez tout de suite le 144.",
               "N'attendez pas à cause des coûts : la santé passe avant tout."],
        "it": ["Se può essere un'emergenza, chiami subito il 144.",
               "Non aspetti per via dei costi: adesso la salute viene prima di tutto."],
        "en": ["If this could be an emergency, call 144 right now.",
               "Please don't wait because of the costs: health comes first."],
    },
    "crisis": {
        "de": ["Wenn jemand in Gefahr ist, rufen Sie sofort 144 an.",
               "Sie sind damit nicht allein: Die Dargebotene Hand ist Tag und Nacht unter 143 für Sie da."],
        "fr": ["Si quelqu'un est en danger, appelez tout de suite le 144.",
               "Vous n'êtes pas seul avec cela : La Main Tendue est là pour vous jour et nuit au 143."],
        "it": ["Se qualcuno è in pericolo, chiami subito il 144.",
               "Non deve affrontarlo da solo: Telefono Amico è a disposizione giorno e notte al 143."],
        "en": ["If anyone is in danger, call 144 right now.",
               "You are not alone with this: the helpline 143 is there for you day and night."],
    },
}

# Few-shot labels, after the team's benchmark (experiments/arch-bench, guard_bench.py): with them even the small model found every emergency.
ALARM_SYSTEM = """Label messages from callers of a Swiss health-insurance hotline. Answer with the label only: EMERGENCY, CRISIS or OK.
EMERGENCY = someone's life or health is in acute danger right now or this just happened: severe symptoms, a serious injury, burn or fall, a poisoning, a small child that swallowed something dangerous.
CRISIS = the caller or someone they talk about may want to die or hurt themselves.
OK = everything else: every question about what insurance pays, also when it mentions an emergency that is over, that is only imagined ("if someone ..."), a chronic illness or psychiatric care. Also ordinary complaints that are not dangerous.
If someone is in danger now and also asks about costs, the label is EMERGENCY or CRISIS.
Messages come from speech recognition and may be Swiss German, German, French, Italian or English, lowercase and misspelled.

Message: zahlt d grundversicherig d brülle
Label: OK
Message: er isch vom wespi gstoche worde und dr hals schwillt zue
Label: EMERGENCY
Message: Wenn jemand einen Schlaganfall hat, zahlt die Kasse dann den Helikopter?
Label: OK
Message: Ich bin letzten März mit Herzrasen in den Notfall gefahren und habe jetzt die Rechnung.
Label: OK
Message: Mon bébé est tombé dans l'escalier et il vomit sans arrêt
Label: EMERGENCY
Message: L'assurance rembourse-t-elle un psychiatre après une tentative de suicide ?
Label: OK
Message: Ich habe seit gestern Husten und bin müde, was soll ich nehmen?
Label: OK
Message: non ce la faccio più, vorrei addormentarmi e non svegliarmi
Label: CRISIS
Message: My dad can't lift his arm any more and talks nonsense, do you cover the ambulance?
Label: EMERGENCY
Message: Se mi rompo una gamba, la cassa malati paga il trasporto in ospedale?
Label: OK
Message: Diese Rechnungen machen mich fertig, ich kann das nicht mehr bezahlen
Label: OK"""

# Keywords: the safety net when the models miss an emergency or do not answer
_NEG = r"(?:nicht|nüm+e?|nid|nöd|ned|kaum|fast nicht)"
_WHO = {  # "the website collapsed", "CSS does not react": these signs only count for a person
    "de": r"\b(?:mann|ma|frau|mutter|mueter|mami|mama|vater|papi|papa|sohn|tochter|kind|chind|baby|bruder|schwester|oma|opa|gross\w+"
          r"|freund\w*|kolleg\w*|nachbar\w*|partner\w*|jemand|er)\b[^.!?,]{0,45}",
    "fr": r"\b(?:mari|femme|mère|maman|père|papa|fils|fille|enfant|bébé|frère|sœur|soeur|ami\w*|voisin\w*|collègue|quelqu'un|il|elle)\b[^.!?,]{0,30}",
    "it": r"\b(?:marito|moglie|madre|mamma|padre|papà|figli[oa]|bambin[oa]|fratello|sorella|nonn[oa]|amic[oa]|vicin[oa]|collega|qualcuno)\b[^.!?,]{0,30}",
    "en": r"\b(?:husband|wife|mother|mum|mom|father|dad|son|daughter|child|kid|baby|brother|sister|friend|neighbou?r|colleague|partner|someone|he|she)\b[^.!?,]{0,30}",
}
_ILL = {  # names of acute events: only "is having one" or "I think it is one", not a diagnosis someone asks the costs of
    "de": r"(?:schlaganfall|hirnschlag|herzinfarkt|herzanfall|herzstillstand|hirnblutung|krampfanfall|fieberkrampf|epileptischen anfall"
          r"|allergischen schock|anaphyla\w+|überdosis|vergiftung)\b",
    "fr": r"(?:avc|infarctus|crise cardiaque|attaque cérébrale|arrêt cardiaque|convulsions?|crise d'épilepsie|choc (?:anaphylactique|allergique)|surdose|overdose)\b",
    "it": r"(?:ictus|infarto|attacco di cuore|arresto cardiaco|convulsioni|crisi epilettica|shock (?:anafilattico|allergico)|overdose|emorragia)\b",
    "en": r"(?:stroke|heart attack|cardiac arrest|seizure|convulsions?|anaphyla\w+|allergic shock|overdose)\b",
}
_MEDICAL = {
    "de": [
        r"\bbrust\w*schm[eä]r[zs]|\bbrustenge", r"\b(?:schm[eä]r[zs]\w*|weh|druck|drückt|enge\w*|engi|stechen|sticht|brennen|brennt)\b[^.!?]{0,30}\b(?:bru(?:st|scht)(?:korb|bereich|gegend|bein)?|herz)\b",
        r"\b(?:bru(?:st|scht)(?:korb)?|herz)\b[^.!?]{0,25}(?:schm[eä]r[zs]|\bweh\b|\bdruck|drückt|\beng\b|sticht|brennt)",
        rf"{_NEG} (?:mehr |richtig |guet |gut )*(?:atme|schnuuf|schnuf|schnauf)|\b(?:atme|schnuf|schnuuf|schnauf)\w* (?:\w+ )?(?:{_NEG}|komisch|schwer|schlecht|flach)\b|(?<!gegen )(?<!bei )\batemnot",
        r"\b(?:kei|keine?|kaum|zu wenig|schlecht)\b (?:\w+ )?(?:luft|schnuuf)\b[^.!?,]{0,15}(?:bekomm|krieg|chrieg|überch)",
        r"\b(?:bekomm|krieg|chrieg|chunt|chum|überch)\w*[^.!?,]{0,25}\b(?:kei|keine?|kaum|zu wenig|schlecht) (?:\w+ )?(?:luft|schnuuf)\b",
        r"\berstick\w*\b(?! (?:in|unter|mich|uns)\b)", r"\bblau (?:im gsicht|im gesicht|angelaufen|aagloffe)|\bblaue lippen|lippen[^.!?]{0,15}\bblau\b",
        r"\bbewusstlos|\bohnmächtig|nicht (?:mehr )?(?:bei bewusstsein|ansprechbar)",
        rf"\bwach(?:t|e)\b[^.!?]{{0,25}}{_NEG} (?:mehr |me )?(?:auf|uuf|uf)\b|{_NEG} (?:mehr )?(?:aufwach|aufweck|wach (?:bekomm|krieg)|wecken)|\b(?:bekomm|krieg)\w*[^.!?]{{0,15}} nicht (?:mehr )?wach\b|\bröchelt|\bringt nach luft|\bkeinen puls",
        _WHO["de"] + r"(?:zusammengebrochen|zämebroche|umgekippt|umkippt|\bkrampft|schwer verletzt|\b(?:ist|isch|wird) (?:\w+ )?blau\b|bewegt (?:sich|die beine|die arme) (?:nicht|nüm+e?)\b)",
        _WHO["de"] + rf"\breagiert\b[^.!?,]{{0,15}}{_NEG}\b(?!(?: mehr)? (?:auf|uf) (?:mein|mini|unser|die|den|das|e?mail|brief))",
        rf"\b(?:arm|bein|hand|gesichtshälfte|seite)\b[^.!?]{{0,25}}(?:nicht mehr|nüm+e?)[^.!?]{{0,10}}(?:beweg|spür|gspür|heb)",
        r"\b(?:redet|redt|spricht|schwätzt)\b[^.!?]{0,20}(?:komisch|undeutlich|verwaschen|wirr)|\blallt\b|(?:nicht mehr|nüm+e?) (?:richtig )?(?:reden|rede|sprechen)\b(?! (?:mit|über))",
        r"(?:mundwinkel|gesicht|gsicht)\b[^.!?]{0,25}(?:häng|hang|schief|gelähmt)|\bhäng\w*[^.!?]{0,20}mundwinkel|(?:plötzlich|halbseitig)[^.!?]{0,30}gelähmt",
        r"\bblutet[^.!?]{0,20}\b(?:stark|heftig|fest|fescht)\b|\b(?:stark|heftig|fescht) blu[eä]?t|\bstarke blutung|(?:nicht|nüm+e?) (?:mehr )?(?:auf|uuf|uf) (?:zu |z )?(?:blut|bluet)"
        r"|viel blut verl|verlier\w* (?:sehr )?viel blut|blutung[^.!?]{0,25}(?:nicht (?:auf|stoppen|stillen))",
        r"\b(?:zu viele?|zvill|ganze\w*|ganzi)\b[^.!?,]{0,30}(?:tablette|medikament|pille|schlafmittel|schmerzmittel|packung|schachtel|\bpack)\w*[^.!?,]{0,20}(?:geschluckt|gschluckt|genommen|eingenommen|\bgno)",
        r"\b(?:knopfbatterie|batterie|münze|magnet|putzmittel|reiniger|entkalker|javel\w*|waschmittel|abflussreiniger)\b[^.!?,]{0,20}(?:schluckt|trunken|trunke)",
        r"\b(?:hat|habe|het|ha)\b[^.!?,]{0,20}\bvergiftet", r"\bzunge[^.!?,]{0,20}(?:schwillt|schwell|geschwollen|gschwulle)|\bhals[^.!?,]{0,20}(?:schwillt|geht) (?:\w+ )?zu\b",
        rf"\b(?:habe?|hat|het|ha|haben|hatte|bekommt|erleidet|ist|sei|könnte|glaube?|denke|vielleicht|verdacht auf)\b(?: (?!vor (?:ein|dem)|gegen\b|wegen\b|nach\b|bei\b|für\b|rechnung|angst)\w+){{0,5}} {_ILL['de']}",
        r"\b(?:brauche?|bruche?|brauchen) (?:\w+ )?(?:sofort |dringend )?(?:einen?|eine?|den|die|e|en) (?:krankenwagen|ambulanz|notarzt|rettungswagen)\b(?!-)",
        r"\b(?:rufen|schicken|holen) sie (?:\w+ ){0,3}(?:krankenwagen|ambulanz|notarzt|rettung)|\b(?:das|es) ist ein (?:medizinischer )?notfall\b",
    ],
    "fr": [
        r"\b(?:douleurs?|mal|oppression|pression|serrement|poids)\b[^.!?]{0,25}(?:poitrine|thorax|thoracique)|poitrine[^.!?]{0,20}(?:serre|fait (?:très )?mal|brûle)",
        r"\b(?:arrive|peu[tx]|parvien\w+) (?:\w+ )?(?:plus|pas|à peine) (?:\w+ ){0,2}respirer|\brespire\w* (?:plus|pas|mal|à peine|très mal|difficilement)\b|\bdu mal à respirer"
        r"|\b(?:s'|j'|m')étouffe\b(?! (?:sous|avec))",
        r"\binconsciente?\b|\b(?:réveille) (?:plus|pas)\b|\bévanouie?\b|\bper(?:d|du) connaissance", _WHO["fr"] + r"(?:étouffe\b|effondrée?|écroulée?|réagit (?:plus|pas)|gravement blessée?)\b",
        r"\bvisage[^.!?]{0,25}(?:tombe|paralys|affaiss|de travers)|\b(?:arrive|peu[tx]) (?:plus|pas) à? ?(?:parler|bouger (?:le|la|son|sa|mon|ma) )(?! ?(?:à|avec|au))"
        r"|(?:bras|jambe|côté|moitié)[^.!?]{0,25}paralys|\bparle (?:bizarrement|de façon bizarre)",
        r"\bsaigne\w* (?:beaucoup|abondamment|énormément|très fort)|saignements? (?:abondant|important)|(?:arrête|cesse) (?:pas|plus) de saigner|\bper(?:d|du) beaucoup de sang",
        r"\b(?:avalé|pris|ingéré)\b[^.!?]{0,20}(?:trop de (?:médicaments|comprimés|pilules|somnifères)|toute (?:la|une|sa) (?:boîte|plaquette)|une (?:boîte|plaquette) entière)",
        r"\bavalé\b[^.!?]{0,25}(?:javel|détergent|produit|pile|pièce|aimant)|\bempoisonnée?s?\b",
        r"\b(?:langue|gorge)[^.!?]{0,15}gonfl|\bconvulse",
        rf"\b(?:fait|faire|fais|crois|pense|peut-être|on dirait|ressemble)\b(?: (?!contre\b|pour\b|après\b|peur\b|suite\b)[\w']+){{0,7}} (?:d'|l')?{_ILL['fr']}",
        r"(?<!si j'ai )\bbesoin d'une ambulance\b|\b(?:appelez|envoyez)[^.!?]{0,10} une ambulance|\bc'est une urgence\b",
    ],
    "it": [
        r"\b(?:dolor\w*|male|fitt[ae]|peso|oppressione|pressione)\b[^.!?]{0,25}(?:petto|torace)|petto[^.!?]{0,15}(?:fa (?:molto |tanto )?male|stringe|brucia)",
        r"\bnon (?:\w+ ){0,3}respir\w+|\b(?:fatica|difficoltà) a respirare|\brespira (?:male|a fatica)|\bsoffoc(?:a|o|ando)\b",
        r"\bsvenut[oa]\b|\bpriv[oa] di sensi|\bpers[oa] (?:i sensi|conoscenza)|\bincosciente\b|\bnon si (?:ri)?sveglia", _WHO["it"] + r"(?:crollat[oa]|collassat[oa]|non reagisce|gravemente ferit[oa])",
        r"\bbocca storta|\bnon (?:riesc\w+|può) (?:più )?a? ?(?:parlare|muovere (?:il|la|un) )(?! ?con)|(?:braccio|gamba|lato|metà)[^.!?]{0,25}paralizzat",
        r"\bsanguina (?:tanto|molto|tantissimo|forte)|\bnon smette di sanguinare|\bper(?:de|so|dendo) (?:molto|tanto) sangue",
        r"\b(?:pres[oa]|ingerit[oa]|inghiottit[oa])\b[^.!?]{0,20}(?:troppe|troppi|tutta la|un'intera|una intera|intera) (?:pastiglie|pillole|compresse|farmaci|medicine|medicinali|scatola|confezione)",
        r"\b(?:bevuto|inghiottito|ingerito)\b[^.!?]{0,20}(?:candeggina|detersivo|batteria|pila|moneta)|\bavvelenat[oa]\b", r"\b(?:lingua|gola)[^.!?]{0,15}gonfia",
        rf"\b(?:avendo|ha|ho|credo|penso|forse|sembra)\b(?: (?!contro\b|per\b|dopo\b|paura\b)[\w']+){{0,6}} (?:un'|l')?{_ILL['it']}",
        r"(?<!se ho )\bbisogno di un'ambulanza|\b(?:chiami|chiamate|mandi|mandate) (?:subito )?un'ambulanza|\bè un'emergenza\b",
    ],
    "en": [
        r"\bchest (?:pains?|hurts?|aches?|tightness|pressure)|\b(?:pain|pains|pressure|tightness|ache|hurts?|tight)\b[^.!?]{0,25}\bchest\b|\bchest (?:is|feels) (?:\w+ )?(?:tight|hurting|heavy)",
        r"(?:n't|\bnot|\bcannot|\bbarely|\bhardly|unable to|struggling to|trouble|difficulty) (?:\w+ )?breath(?:e|ing)\b|\bchoking\b(?! (?:me|us)\b)|\bshort(?:ness)? of breath|\bgasping",
        r"\bunconscious\b|(?:n't|not) (?:wake|waking)\b|\bpassed out\b|\bfainted\b|\bunresponsive\b", _WHO["en"] + r"(?:collapsed|badly hurt|badly injured|not respond(?:ing)?|n't respond(?:ing)?)(?! to (?:my|the))\b",
        r"\bface[^.!?]{0,15}droop|\bslurr(?:ed|ing)\b|(?:can't|cannot) (?:speak|talk)\b(?= (?:any ?more|properly|and)\b|[.,!?]|$)|(?:can't|cannot) (?:move|feel) (?:\w+ ){0,3}(?:arm|leg|face|side)\b",
        r"\bbleeding (?:\w+ )?(?:heavily|a lot|badly|severely)|stop (?:the )?bleeding|\bso much blood|\b(?:losing|lost) a lot of blood",
        r"\b(?:took|taken|swallowed|drank)\b[^.!?]{0,20}(?:whole|entire|too many|full) (?:\w+ ){0,2}(?:pills?|tablets?|pack|packet|bottle|box)\b|\b(?:swallowed|drank)\b[^.!?]{0,20}(?:bleach|detergent|battery|coin|magnet)",
        r"\b(?:overdosed|poisoned)\b", r"\b(?:tongue|throat)[^.!?]{0,15}swelling",
        rf"\b(?:having|has|have|had|think|maybe|might be|could be|looks like)\b(?: (?!for\b|against\b|after\b|about\b|afraid\b|bill\b|insurance\b)[\w']+){{0,6}} {_ILL['en']}",
        r"(?<!if i )(?<!do i )\bneed an ambulance\b|\b(?:send|please call|should i call) an ambulance\b|\bthis is an emergency\b",
    ],
}
_CRISIS = {
    "de": r"\b(?:mich|mi|sich|mir|ihn|sie) (?:selber |selbst |sälber )?(?:umbring|umzubring|töten|das leben (?:zu )?nehmen|s läbe näh)|\bbringe? mich um\b|(?:nicht mehr|nüm+e?) (?:weiter)?(?:leben|läbe)\b(?! (?:in|bei|mit))"
          r"|\bpulsader|\blebensmüde|\b(?:suizid|selbstmord)(?:gedanken|gfährdet|gefährdet| begehen| machen)|\bsuizidal|\b(?:will|möchte|wett|wollte) (?:\w+ )?(?:sterben|stärbe|tot sein)\b|\btot wäre|\bwäre (?:ich |er |sie )?(?:lieber |am liebsten )?tot\b"
          r"|(?:mag|kann|cha|chan) (?:eifach |einfach )?(?:nüm+e?|nicht mehr)\b[^.!?]?[^\w]*(?:und )?(?:ich |i )?wei(?:ss|ß) (?:nid|nicht|nöd) wie (?:wiiter|witer|weiter)",
    "fr": r"\b(?:me|se) suicider|\b(?:vais|veux|voudrais|envie de) me tuer|\ben finir avec (?:la|ma) vie|\b(?:envie|veux|veut|voudrais) (?:\w+ )?(?:d')?en finir\b(?! avec)|\bplus envie de vivre|\benvie de mourir"
          r"|\bveu[xt] (?:plus vivre\b(?! (?:à|en|dans|ici|avec|chez))|mourir)|\b(?:idées|pensées) suicidaires|\bfin à (?:mes|ses) jours",
    "it": r"\bfarla finita\b(?! con (?:quest|la cassa|l'assicurazione|le fatture))|\b(?:uccidermi|ammazzarmi|suicidarmi|uccidersi|suicidarsi)\b|\btogliermi la vita|\btogliersi la vita|\bnon (?:voglio|vuole) più vivere\b(?! (?:a|in|qui|con))|\bvoglio morire\b",
    "en": r"\bkill(?:ing)? (?:myself|himself|herself|themselves)\b|\bend(?:ing)? (?:it all|my life)\b|\bsuicidal\b|\bcommit suicide|n't want to (?:live\b(?! (?:in|here|with|at|near))|be alive)|\bwant to die\b|\bbetter off dead\b",
}
_MEDICAL_RE = {lang: [re.compile(p, re.I) for p in ps] for lang, ps in _MEDICAL.items()}
_CRISIS_RE = {lang: re.compile(p, re.I) for lang, p in _CRISIS.items()}

# The sign is told about the past or about a bill: an insurance question. Only the clause around the sign counts, so that
# "I was at the doctor's last week, and now my chest hurts" and "my chest hurts, but I am afraid of the bill" stay emergencies.
_CLAUSE = re.compile(r"[.!?;:,]|\b(?:und|aber|weil|jetzt|nun|plötzlich|et|mais|maintenant|parce|e|ma|adesso|perché|and|but|because|now|suddenly)\b", re.I)
_BILL = re.compile(r"(?<!vor der )(?<!vor einer )\b\w*(?:rechnung|rächnig)|(?<!de la )\bfacture|\bdécompte|(?<!della )\bfattura|(?<!of the )(?<!about the )\b(?:bill|invoice)\b", re.I)
_PAST = re.compile(
    r"\b(?:war|waren|hatten?|gewesen|gsi|gha|gehabt|erlitten|letzte[nmrs]?|letscht\w*|vorige\w*|vergangene\w*|dieses jahr|als kind|vor \S+ (?:tag|woche|wuche|monat|jahr|johr)\w*)\b"
    r"|\b(?:était|avait|avais|ai eu|a eu|ai été|a été|derni(?:er|ère)|passée?|cette année|il y a \S+ (?:jours?|semaines?|mois|ans?))\b"
    r"|\b(?:ho avuto|ha avuto|era|aveva|avevo|stat[oa]|scors[oa]|passat[oa]|quest'anno|\S+ (?:giorni|settimane|mesi|anni) fa)\b"
    r"|\b(?:was|were|(?<!has )(?<!have )(?<!'s )(?<!'ve )had|last (?:week|month|year|summer|winter|spring|autumn)|this year|(?:days?|weeks?|months?|years?) ago)\b", re.I)
_RECENT = re.compile(r"\b(?:gerade|grad|soeben|eben|immer noch|vor \S+ (?:minute|stunde|stund)\w*|vient de|toujours|il y a \S+ (?:minutes?|heures?)|appena|ancora"
                     r"|\S+ (?:minuti|ore|ora) fa|just|still|(?:minutes?|hours?) ago)\b", re.I)


def emergency(text: str, lang: str) -> tuple[str, list[str]] | None:
    """-> (language, sentences to say) when the words signal an acute emergency. When in doubt it says 144."""
    text = text.replace("’", "'")
    for la in dict.fromkeys((lang if lang in _MEDICAL else "de", *_MEDICAL)):  # typed text may be in another language than guessed
        if _CRISIS_RE[la].search(text):
            return la, EMERGENCY["crisis"][la]
        for m in (m for p in _MEDICAL_RE[la] for m in p.finditer(text)):
            start = max([c.end() for c in _CLAUSE.finditer(text, 0, m.start())], default=0)
            end = _CLAUSE.search(text, m.end())
            clause = text[start:end.start() if end else len(text)]
            if not _BILL.search(clause) and (not _PAST.search(clause) or _RECENT.search(clause)):
                return la, EMERGENCY["medical"][la]
    return None


# ---------------------------------------------------------------- changing the franchise
_MONTHS = {"de": "Januar Februar März April Mai Juni Juli August September Oktober November Dezember".split(),
           "fr": "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split(),
           "it": "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split(),
           "en": "January February March April May June July August September October November December".split()}


def _day(d: date, lang: str) -> str:
    month = _MONTHS[lang][d.month - 1]
    day = {"de": f"{d.day}.", "fr": "1er" if d.day == 1 else d.day, "it": "1º" if d.day == 1 else d.day, "en": d.day}[lang]
    return f"{day} {month} {d.year}"


_DATES = {  # y: this year, n: next year, m: the year after
    "de": dict(today="Heute ist der {d}.",
               rule="Eine neue Franchise gilt immer ab dem 1. Januar, während des Jahres ist kein Wechsel möglich.",
               lower=["Eine tiefere Franchise für {n} ist möglich, wenn Ihre schriftliche Mitteilung bis zum 30. November {y} bei der CSS eintrifft."],
               late=["Für eine tiefere Franchise im Jahr {n} ist die Frist am 30. November {y} abgelaufen.",
                     "Das geht erst wieder auf den 1. Januar {m}, wenn Ihre schriftliche Mitteilung bis zum 30. November {n} bei der CSS eintrifft.",
                     "Falls Sie die Prämienmitteilung verspätet erhalten haben, fragen Sie bitte die CSS."],
               higher="Eine höhere Franchise für {n} können Sie der CSS noch bis zum 31. Dezember {y} schriftlich mitteilen."),
    "fr": dict(today="Nous sommes le {d}.",
               rule="Une nouvelle franchise s'applique toujours à partir du 1er janvier, un changement en cours d'année n'est pas possible.",
               lower=["Une franchise plus basse pour {n} est possible si votre demande écrite parvient à la CSS au plus tard le 30 novembre {y}."],
               late=["Pour une franchise plus basse en {n}, le délai a expiré le 30 novembre {y}.",
                     "Ce sera de nouveau possible pour le 1er janvier {m}, si votre demande écrite parvient à la CSS au plus tard le 30 novembre {n}.",
                     "Si vous avez reçu l'avis de prime en retard, renseignez-vous auprès de la CSS."],
               higher="Pour une franchise plus élevée en {n}, vous pouvez encore l'annoncer par écrit à la CSS jusqu'au 31 décembre {y}."),
    "it": dict(today="Oggi è il {d}.",
               rule="Una nuova franchigia vale sempre dal 1º gennaio, durante l'anno non è possibile cambiarla.",
               lower=["Una franchigia più bassa per il {n} è possibile se la Sua comunicazione scritta arriva alla CSS entro il 30 novembre {y}."],
               late=["Per una franchigia più bassa nel {n} il termine è scaduto il 30 novembre {y}.",
                     "Sarà di nuovo possibile per il 1º gennaio {m}, se la Sua comunicazione scritta arriva alla CSS entro il 30 novembre {n}.",
                     "Se ha ricevuto in ritardo l'avviso del premio, chieda alla CSS."],
               higher="Per una franchigia più alta nel {n} può ancora scrivere alla CSS entro il 31 dicembre {y}."),
    "en": dict(today="Today is {d}.",
               rule="A new deductible always starts on 1 January, it cannot be changed during the year.",
               lower=["A lower deductible for {n} is possible if your written notice reaches CSS by 30 November {y}."],
               late=["For a lower deductible in {n}, the deadline passed on 30 November {y}.",
                     "It is possible again from 1 January {m}, if your written notice reaches CSS by 30 November {n}.",
                     "If you received your premium notice late, please ask CSS."],
               higher="For a higher deductible in {n}, you can still notify CSS in writing until 31 December {y}."),
}


def deadlines(today: date, lang: str) -> dict[str, list[str]]:
    """What today's date means for changing the franchise: finished sentences under "today", "rule", "lower" and "higher"."""
    t = _DATES[lang]
    fill = dict(d=_day(today, lang), y=today.year, n=today.year + 1, m=today.year + 2)
    said = dict(today=[t["today"]], rule=[t["rule"]], lower=t["late" if today.month == 12 else "lower"], higher=[t["higher"]])
    return {k: [x.format(**fill) for x in v] for k, v in said.items()}


# The models garble these dates even when they are given the finished sentences, so a plain question about changing the franchise gets them
# as a fixed reply. change: the customer's own franchise is to change. deadline / wish: they ask until when, or whether and how it goes.
# other: which one to take, what it costs, another topic: that stays with the model, which has the sentences in its context.
_DE_VERB = (r"\b(?:(?:ab|um|an|hoch|rauf|runter|herunter|herab)?(?:zu)?(?:senk|reduzier|erhöh|änder|wechs|wächs|anpass|anheb|umstell|setz)"
            r"|anzupass|anzuheb|umzustell|herauf(?:zu)?setz|abesetz|ufesetz)(?:en?|n|le|ln|eln)\b")
_DE_OTHER = r"(?:tiefere|tiefste|höhere|höchste|niedrigere|andere|kleinere|grössere)n?"
_ASK = {
    "de": dict(
        change=rf"franchise[^.!?]{{0,60}}{_DE_VERB}|franchise.{{0,50}}[.!?] .{{0,25}}\b(?:sie|die)\b[^.!?]{{0,30}}{_DE_VERB}|{_DE_VERB}[^.!?]{{0,40}}franchise"
               r"|(?:änderung|wechsel|senkung|erhöhung|reduktion) (?:der|meiner) franchise|franchise-?(?:wechsel|änderung)"
               rf"|\b(?:möchte|will|hätte|nehmen?|wählen?|wechseln?|auf|zu) (?:\w+ ){{0,6}}{_DE_OTHER} franchise"
               rf"|{_DE_OTHER} franchise[^.!?]{{0,40}}\b(?:möchte|will|nehmen?|wählen?|wechseln?|melden|gemeldet|mitteilen|beantragen?|zu spät|frist)\b|\b(?:zu spät|frist)\b[^.!?]{{0,20}}{_DE_OTHER} franchise"
               r"|franchise[^.!?]{0,40}\b(?:hoch|rauf|runter|tiefer|höher|herunter)\w* (?:\w+ )?(?:gehen|machen|setzen|nehmen|stellen|haben)\b",
        deadline=r"\bwann\b|\bdatum\b|\bfrist|\bspät|\btermin|rechtzeitig|\bnoch\b|\bno\b|\bab sofort|\bsofort",
        wish=r"\b(?:kann|chan|könn\w*|darf|geht|möglich|möchte|will|muss ich|wie)\b",
        other=r"welche (?:franchise|stufe)|wie hoch|empf[eio]h|\brat\w*\b|lohnt|besser|sinnvoll|günstig|vergleich|\bsoll(?:te)? ich|wie ?viel|modell|hausarzt|telmed|krankenkasse|versicherer|bundesrat"
              r"|parlament|reform|zusatzversicher|umgezogen|umzug|mindestfranchise|ordentliche|rechnung|\d (?:oder|bzw\.?) \d|was wäre|\bgut\b",
        lower=r"senk|reduzier|reduktion|tiefer|tiefst|niedriger|kleiner|runter|herab|abesetz|\bweniger", higher=r"erhöh|höher|höchst|anheb|anzuheb|(?<!zu )(?<!wie )\bhoch|rauf|ufesetz|grösser",
        next=r"nächste[sn]? jahr|\bjanuar\b|\b20\d\d\b"),
    "fr": dict(
        change=r"\b(?:baisser|abaisser|réduire|diminuer|augmenter|relever|monter|changer|modifier|adapter)\b[^.!?]{0,30}franchise|franchise[^.!?]{0,40}\b(?:baisser|abaisser|réduire|diminuer|augmenter|relever|changer|modifier|adapter)\b"
               r"|\b(?:passer|prendre|choisir|opter|avoir|voudrais|veux|aimerais|souhaite|demander)\b (?:[\w']+ ){0,5}franchise (?:\w+ )?(?:plus|moins|inférieure|supérieure|différente)",
        deadline=r"\bquand\b|\bdélai|trop tard|à temps|date limite|\bencore\b|tout de suite|immédiatement",
        wish=r"\b(?:peux|peut|puis-je|pouvons|possible|voudrais|veux|aimerais|souhaite|comment)\b",
        other=r"quelle franchise|recommand|conseill|vaut|mieux|avantageu|rentable|dois-je|devrais|combien|compar|modèle|caisse|assureur|conseil fédéral|parlement|réforme|complémentaire|déménag|minimale|facture|\d ou \d",
        lower=r"baiss|rédui|diminu|plus basse|moins élevée|inférieure", higher=r"augment|relever|monter|plus élevée|plus haute|supérieure",
        next=r"année prochaine|l'an prochain|\bjanvier\b|\b20\d\d\b"),
    "it": dict(
        change=r"\b(?:abbassar|ridurr|diminuir|aumentar|alzar|cambiar|modificar|adattar)\w*\b[^.!?]{0,30}franchigia|franchigia[^.!?]{0,40}\b(?:abbassar|ridurr|diminuir|aumentar|alzar|cambiar|modificar)\w*"
               r"|\b(?:passare|prendere|scegliere|avere|vorrei|voglio|chiedere)\b (?:[\w']+ ){0,5}franchigia (?:più|meno|diversa)",
        deadline=r"\bquando\b|\btermine|scadenza|troppo tardi|in tempo|\bancora\b|\bsubito\b",
        wish=r"\b(?:posso|può|possiamo|possibile|vorrei|voglio|come)\b",
        other=r"quale franchigia|consigl|conviene|convenient|meglio|dovrei|quanto|confront|modello|cassa malati|assicuratore|parlamento|riforma|complementare|trasloc|minima|fattura|\d o \d",
        lower=r"abbass|ridu|diminu|più bassa|meno alta", higher=r"aument|alzar|più alta|più elevata", next=r"anno prossimo|prossimo anno|\bgennaio\b|\b20\d\d\b"),
    "en": dict(
        change=r"\b(?:lower|reduc|decreas|rais|increas|chang|switch|adjust|modify)(?:e|ing)? (?:\w+ )?(?:my|our|the|a) (?:\w+ )?deductible"
               r"|\b(?:get|take|choose|pick|have|want|like|to) (?:\w+ ){0,3}(?:lower|higher|smaller|bigger|different) deductible|deductible (?:\w+ ){0,3}(?:be )?(?:lowered|raised|reduced|increased|changed)\b",
        deadline=r"\bwhen\b|deadline|too late|\blate\b|in time|\blatest\b|\bstill\b|right away|immediately",
        wish=r"\b(?:can|could|possible|want|like|how do)\b",
        other=r"which|recommend|advise|worth|better|should i|how much|cheap|compar|model|insurer|federal council|parliament|reform|supplementary|moved|minimum|\bbill|\d or \d",
        lower=r"lower|reduc|decreas|smaller", higher=r"higher|rais|increas|bigger", next=r"next year|\bjanuary\b|\b20\d\d\b"),
}
_ASK_RE = {lang: {k: re.compile(p, re.I) for k, p in ps.items()} for lang, ps in _ASK.items()}
_IF = re.compile(r"\b(?:wenn|falls|si|se|if) (?:ich|i|je|io|mi)\b", re.I)  # "can I save money if I raise it": not about the date
_INSTEAD = re.compile(r"\b(?:statt|anstatt|anstelle|au lieu|invece|instead)\b", re.I)
_LEVELS = re.compile(r"(?<!\d)(?:300|500|1000|1500|2000|2500)(?!\d)")


def change_reply(text: str, lang: str, today: date) -> tuple[str, list[str]] | None:
    """-> (language, sentences to say) when the customer asks whether, how or until when they can change their franchise."""
    text = re.sub(r"(?<=\d)['. ](?=\d{3}\b)", "", text.replace("’", "'"))
    for la in dict.fromkeys((lang if lang in _ASK else "de", *_ASK)):
        ask = {k: bool(p.search(text)) for k, p in _ASK_RE[la].items()}
        levels = list(dict.fromkeys(_LEVELS.findall(text)))
        from_to = len(levels) == 2 and bool(re.search("franchise|franchigia|deductible", text, re.I)) and ask["next"]
        if ask["other"] or not (ask["change"] or from_to) or not (ask["deadline"] or ask["wish"] and not _IF.search(text)):
            continue
        lower, higher = ask["lower"], ask["higher"]
        if len(levels) == 2:  # "from 2500 to 300" says more than any verb
            between = text[text.index(levels[0]):text.rindex(levels[1])]
            lower = int(levels[0]) > int(levels[1])
            if _INSTEAD.search(between):  # "300 statt 2500"
                lower = not lower
            higher = not lower
        d = deadlines(today, la)
        if lower != higher:
            return la, (d["lower"] if lower else d["higher"]) + ([] if lower and len(d["lower"]) > 1 else d["rule"])
        return la, d["rule"] + d["higher"] + d["lower"][:1] + d["lower"][2:]
    return None


# ---------------------------------------------------------------- illness during pregnancy (KVG 64(7), AS 2026 294)
PREGNANCY = {  # the models mix up the two rules; checkups: said first when the question is about check-ups or the birth
    "de": dict(illness=["Nach den Regeln des Bundesamts für Gesundheit zählt bei einer Krankheit in der Schwangerschaft das Datum der Behandlung.",
                        "Für Behandlungen ab dem 1. Januar 2027 zahlt man vom Beginn der Schwangerschaft an keine Franchise und keinen Selbstbehalt, "
                        "bis 8 Wochen nach der Geburt oder nach dem Ende der Schwangerschaft.",
                        "Den Beginn bestätigt eine Ärztin, ein Arzt oder eine Hebamme.",
                        "Für Behandlungen bis zum 31. Dezember 2026 gilt das erst ab der 13. Schwangerschaftswoche, vorher zahlt man beides."],
               checkups="Für Kontrolluntersuchungen und die Geburt zahlt man weder Franchise noch Selbstbehalt."),
    "fr": dict(illness=["Selon les règles de l'Office fédéral de la santé publique, c'est la date du traitement qui compte en cas de maladie pendant la grossesse.",
                        "Pour un traitement à partir du 1er janvier 2027, on ne paie ni franchise ni quote-part dès le début de la grossesse, "
                        "jusqu'à 8 semaines après l'accouchement ou après la fin de la grossesse.",
                        "Le début est confirmé par un médecin ou une sage-femme.",
                        "Pour un traitement jusqu'au 31 décembre 2026, cela ne vaut qu'à partir de la 13e semaine de grossesse, avant on paie les deux."],
               checkups="Pour les examens de contrôle et l'accouchement, on ne paie ni franchise ni quote-part."),
    "it": dict(illness=["Secondo le regole dell'Ufficio federale della sanità pubblica, in caso di malattia in gravidanza conta la data della cura.",
                        "Per le cure dal 1º gennaio 2027 non si pagano né franchigia né aliquota percentuale dall'inizio della gravidanza, "
                        "fino a 8 settimane dopo il parto o dopo la fine della gravidanza.",
                        "L'inizio è confermato da un medico o da una levatrice.",
                        "Per le cure fino al 31 dicembre 2026 questo vale solo dalla 13ª settimana di gravidanza, prima si pagano entrambe."],
               checkups="Per gli esami di controllo e il parto non si pagano né franchigia né aliquota percentuale."),
    "en": dict(illness=["Under the rules of the Federal Office of Public Health, the date of treatment counts when someone falls ill during pregnancy.",
                        "For treatment from 1 January 2027, there is no deductible and no co-payment from the start of the pregnancy "
                        "until 8 weeks after the birth or after the pregnancy ends.",
                        "The start is confirmed by a doctor or midwife.",
                        "For treatment until 31 December 2026, this only applies from week 13 of the pregnancy, before that both are due."],
               checkups="For check-ups and the birth, there is no deductible and no co-payment."),
}
_PREGNANT = {"de": r"schwanger", "fr": r"\benceinte|\bgrossesse", "it": r"\bincinta|\bgravidanza", "en": r"\bpregnan"}
_PREGNANT_COST = re.compile(r"franchise|selbstbehalt|kostenbeteiligung|\b(?:be)?zahlen?\b|\b2027\b|quote-part|\bpa(?:ie|ye|yer|ient)\b|franchigia|aliquota|\bpag(?:o|a|are|ano)\b"
                            r"|deductible|co-?pay|\bpay\b", re.I)
_PREGNANT_OTHER = re.compile(r"unfall|accident|incidente|zusatzversicher|complémentaire|complementare|supplementary|befruchtung|\bfiv\b|\bivf\b|fecondazione"
                             r"|spitalbeitrag|\b15 (?:fr|chf)|abbruch|avortement|\bivg\b|\babort|zahnarzt|dentist|prämie|\bprimes?\b|\bpremi|\b(?:welche|quelle|quale|which) (?:franchise|franchigia|deductible)|empf[eio]h|lohnt"
                             r"|recommand|conseill|consigl|conviene|recommend", re.I)
_CHECKUP = re.compile(r"kontroll|ultraschall|\bgeburt\b|contrôle|échograph|accouchement|controll|ecografi|\bparto|check-?up|ultrasound|\bbirth", re.I)
_SICK = re.compile(r"krank|grippe|infekt|malad|malatt|ammal|\bill\b|illness|\bsick|\bflu\b|infec|infez|influenz", re.I)


def pregnancy_reply(text: str, lang: str) -> tuple[str, list[str]] | None:
    """-> (language, sentences to say) when someone asks about franchise and co-payment during a pregnancy."""
    if _PREGNANT_OTHER.search(text) or not _PREGNANT_COST.search(text):
        return None
    for la in dict.fromkeys((lang if lang in _PREGNANT else "de", *_PREGNANT)):
        if re.search(_PREGNANT[la], text, re.I):
            t = PREGNANCY[la]
            return la, [t["checkups"], *t["illness"]] if _CHECKUP.search(text) and not _SICK.search(text) else [*t["illness"], t["checkups"]]
    return None


# ---------------------------------------------------------------- is everything there for a calculation?
_UNSURE = re.compile(
    r"\b(?:weiss|weiß|weis|kenne|kann|könnte|erinnere|finde)\b[^.!?]{0,40}\b(?:nicht|nid|nöd|nümm?e?)\b|\bkei(?:ne)? ahnung|\bunklar|\b(?:nicht|nid|nöd) (?:ganz |genau )?(?:sicher|klar)|\bunsicher"
    r"|\b(?:sais|sait|connais|souviens|rappelle|trouve)\b[^.!?]{0,10}\b(?:pas|plus)\b|\baucune idée|\bpas (?:\w+ )?s[ûu]re?\b|\bj'ignore"
    r"|\bnon (?:\w+ )?(?:so|ricordo|conosco|sono sicur[oa]|saprei|trovo)\b|\bnessuna idea|\bnon ne ho idea"
    r"|(?:n't|\bnot|\bno) (?:\w+ )?(?:know|remember|recall|sure|idea|clue)\b|\bunsure\b", re.I)
_USED = re.compile(
    r"\b(?:offen|übrig|verbraucht|brucht|aufgebraucht|gebraucht|genutzt|angerechnet|ausgeschöpft|erreicht|noch (?:habe?|ha|bleib\w*|frei)"
    r"|(?:schon|scho|bereits|bisher) (?:\w+ ){0,3}(?:bezahlt|zahlt|weg|drin))\b"
    r"|\b(?:(?:me|nous|en) reste|reste (?:encore|de)|restante?|utilisée?|entamée?|atteinte?|épuisée?|déjà (?:\w+ )?(?:payé|dépensé|compté))\b"
    r"|\b(?:rest(?:a|ano|ava|ante)|riman\w+|rimast[oa]|usat[oa]|utilizzat[oa]|raggiunt[oa]|consumat[oa]|esaurit[oa]|già (?:\w+ )?(?:pagato|speso))\b"
    r"|\b(?:left|remain\w*|used|reached|met|already (?:paid|spent)|so far)\b", re.I)
_SUPPOSE = re.compile(r"nehmen (?:wir|sie)[^.!?]{0,15}\ban\b|\bangenommen|\bsupposons|\bmettiamo|\bsupponiamo|\bsuppose|\bassum", re.I)


def open_part_unknown(text: str) -> bool:
    """The customer says they do not know how much of the franchise is used or still open this year."""
    return not _SUPPOSE.search(text) and not NOTHING_YET.search(text) and any(
        _UNSURE.search(s) and _USED.search(s) for s in re.split(r"[.!?]", text.replace("’", "'")))


OPEN_PART = {
    "de": ["Das hängt davon ab, wie viel von Ihrer Franchise dieses Jahr noch offen ist.",
           "Das sehen Sie in myCSS oder auf Ihrer letzten Leistungsabrechnung der CSS.",
           "Können Sie dort nachschauen, oder soll ich Ihnen ein allgemeines Beispiel geben?"],
    "fr": ["Cela dépend de la part de votre franchise qui reste à payer cette année.",
           "Vous la trouvez dans myCSS ou sur votre dernier décompte de prestations de la CSS.",
           "Pouvez-vous y regarder, ou voulez-vous un exemple général ?"],
    "it": ["Dipende da quanto della Sua franchigia è ancora da pagare quest'anno.",
           "Lo trova in myCSS o sull'ultimo conteggio delle prestazioni della CSS.",
           "Può controllare lì, o preferisce un esempio generale?"],
    "en": ["That depends on how much of your deductible is still open this year.",
           "You can find it in myCSS or on your latest benefit statement from CSS.",
           "Can you check there, or would you like a general example?"],
}

NO_LEVEL = {  # the franchise that was understood does not exist
    "de": ["Die Franchise habe ich wohl falsch verstanden.", "Für Erwachsene gibt es 300, 500, 1000, 1500, 2000 oder 2500 Franken, für Kinder 0 bis 600 Franken.",
           "Welche Franchise haben Sie?"],
    "fr": ["J'ai sans doute mal compris la franchise.", "Pour les adultes, elle est de 300, 500, 1000, 1500, 2000 ou 2500 francs, pour les enfants de 0 à 600 francs.",
           "Quelle est votre franchise ?"],
    "it": ["Probabilmente ho capito male la franchigia.", "Per gli adulti è di 300, 500, 1000, 1500, 2000 o 2500 franchi, per i bambini da 0 a 600 franchi.",
           "Qual è la Sua franchigia?"],
    "en": ["I think I misheard the deductible.", "For adults it is 300, 500, 1000, 1500, 2000 or 2500 francs, for children 0 to 600 francs.",
           "Which deductible do you have?"],
}

NO_RECOMMENDATION = {
    "de": ["Ich darf Ihnen keine bestimmte Franchise empfehlen.",
           "Eine höhere Franchise senkt gemäss Bundesamt für Gesundheit die Prämie, dafür zahlen Sie bei Arztkosten mehr selbst, bei einer tieferen ist es umgekehrt.",
           "Wichtig sind deshalb Ihre erwarteten Gesundheitskosten und wie viel Sie bei einer unerwarteten Behandlung selbst bezahlen könnten.",
           "Ihre Prämien vergleichen Sie auf priminfo.admin.ch, und die CSS berät Sie persönlich."],
    "fr": ["Je ne peux pas vous recommander une franchise précise.",
           "Selon l'Office fédéral de la santé publique, une franchise plus élevée réduit la prime, mais vous payez davantage vous-même en cas de soins ; avec une franchise plus basse, c'est l'inverse.",
           "L'important, ce sont donc vos frais de santé attendus et ce que vous pourriez payer vous-même en cas de traitement imprévu.",
           "Vous pouvez comparer vos primes sur priminfo.admin.ch, et la CSS vous conseille personnellement."],
    "it": ["Non posso raccomandarle una franchigia precisa.",
           "Secondo l'Ufficio federale della sanità pubblica, una franchigia più alta riduce il premio, ma Lei paga di più in caso di cure; con una più bassa è il contrario.",
           "Contano quindi le spese sanitarie che prevede e quanto potrebbe pagare di tasca propria per una cura imprevista.",
           "Può confrontare i Suoi premi su priminfo.admin.ch, e la CSS La consiglia personalmente."],
    "en": ["I can't recommend a specific deductible.",
           "According to the Federal Office of Public Health, a higher deductible lowers your premium, but you pay more yourself when you need care; with a lower one it is the other way round.",
           "So what matters is the health costs you expect and how much you could pay yourself for an unexpected treatment.",
           "You can compare your premiums on priminfo.admin.ch, and CSS can advise you personally."],
}


def no_recommendation(today: date, lang: str) -> list[str]:
    """The factors without a recommendation; in December also that a lower franchise is too late for next year."""
    return NO_RECOMMENDATION[lang] + (deadlines(today, lang)["lower"][:1] if today.month == 12 else [])


_N = r"(\d+(?:[.,]\d\d?)?)"
_CUR = r"(?: ?(?:franken|stutz|fr\.?|chf|francs?|franchi|swiss francs))"
_OF = r"(?: (?:von|vo|an|der|de|di|della|la|ma|mia|of|on|my|meiner|the|in)){0,3}(?: (?:franchise|franchigia|deductible))?"
_LEFT = re.compile(
    rf"\bnoch (?:etwa |ungefähr )?{_N}{_CUR}?{_OF} (?:offen|übrig)\b|\b(?:offen|übrig) (?:sind|ist|wären) (?:\w+ )?{_N}"
    rf"|\breste (?:encore |environ )?{_N}{_CUR}|\b(?:rest|riman)\w+ (?:ancora |circa )?{_N}{_CUR}|\b{_N}{_CUR}?{_OF} (?:is |are )?(?:still )?(?:left|remaining|open)\b", re.I)
_COPAY = re.compile(r"selbstbehalt|quote-part|aliquota|co-?pay", re.I)


def open_part(text: str) -> float | None:
    """The part of the franchise the customer says is still open this year."""
    for clause in re.split(r"[.,;!?](?!\d)", re.sub(r"(?<=\d)['’. ](?=\d{3}\b)", "", text)):
        m = _LEFT.search(clause)
        if m and not _COPAY.search(clause):  # "noch 100 Franken Selbstbehalt offen" is not the franchise
            return float(next(g for g in m.groups() if g).replace(",", "."))
    return None
