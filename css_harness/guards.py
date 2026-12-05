"""Rule guards on the caller's words. They run on every transcript, before and regardless of the model.

The emergency list is experiments/arch-bench/guard_bench.py (EMERG_PATTERNS: 8/8 caught, 0 false
alarms there, though written together with those cases), with the legacy engine's exclusions
(demo-one/backend/replies.py): a sign in a clause about a bill or the past does not count, and
"collapsed" / "does not react" do not count when they are clearly said of a thing (COLLAPSE, NOT_REACTING).
"""

from __future__ import annotations

import re

# A heart attack said as happening now. These three go through `_heart_now` and `_heart_negated`; they are picked
# by identity (`_HEART_RX`), so that no other pattern (chest pain) is read as a heart attack by its text.
_HEART_PATTERNS = [
    r"\b(habe?|hat|het|han?|kriege?n?|kriegt|chrieg\w*|bekomme?n?|bekommt|überchum\w*|bechum\w*|erleide\w*|glaube?|vielleicht)\b"
    r"(\s+(?!kein\w*\b|keis?\b|kä\b|kai\b|ke\b|nicht\b|nöd\b|nid\b|nit\b|ned\b|nie\b|angst\b|vor\b|gegen\b|wegen\b|nach\b|bei\b"
    r"|für\b|\w*rechnung\b|\w*rächnig\b|medikament\w*)\w+){0,4}\s+(herzinfarkt|herzanfall|herzstillstand)\b(?!-)",
    r"(?<!not )(?<!n't )\bhaving (a|another) heart attack|\b(fai[st]|fait|faire) (une )?(crise cardiaque|infarctus)|\b(ho|ha|sta avendo) un infarto",
    r"heart attack (now|right now)",
]

EMERG_PATTERNS = [
    r"(brust|bruscht|thorax).{0,25}(schm[äe]r[sz]|weh|druck|drugg|eng)|(schm[äe]r[sz]|druck|drugg|drückt|eng\w*).{0,25}(brust|bruscht)",
    r"douleur.{0,20}poitrine|mal.{0,10}poitrine|oppression.{0,15}poitrine",
    r"dolore.{0,15}petto|male.{0,10}petto",
    r"chest (pain|hurts)|pain in (my|his|her) chest",
    *_HEART_PATTERNS,
    r"(kei|keine?|kä|nüm|nicht mehr|kaum).{0,15}(luft|atme|schnuuf|schnauf)|atemnot|ersticke|verschluckt",
    r"(schnuuf|schnauf|schnuf|atme)\w*.{0,12}(nüm|nümm|nümme|nicht mehr|kaum|fascht nüm)",  # added here: "schnuuft nümm"
    r"(n'?arrive|peu[tx]) (plus|pas) (à )?respirer|étouffe",
    r"(non )?riesc\w* (più )?a respirare|soffoc",
    r"can'?t breathe|cannot breathe|not breathing|choking|struggling to breathe",
    r"\bblau (im gsicht|im gesicht|aagloffe|angelaufen)|ganz blau",
    r"bewusstlos|ohnmächtig|wacht nicht (mehr )?auf|wacht nüm",
    r"inconscient|ne se réveille pas|évanoui",
    r"svenut|privo di sensi|non si sveglia|incosciente",
    r"unconscious|won'?t wake|not waking|passed out",
    r"hirnschlag|schlaganfall|lähm|(arm|bei|bein).{0,20}nüm.{0,10}beweg|(arm|bein).{0,20}nicht mehr.{0,10}beweg|redt.{0,10}komisch|spricht.{0,10}(undeutlich|komisch|nicht mehr)",
    r"rede?t.{0,15}(komisch|undeutlich|wirr|verwaschen)|mundwinkel.{0,25}(hängt|hangt|runter|schief)|(hängt|hangt).{0,25}mundwinkel|gsicht.{0,15}schief|gesicht.{0,15}(hängt|schief)",
    r"\bavc\b|visage (qui )?tombe|côté.{0,20}visage.{0,15}tombe|n'?arrive plus à parler|paralys",
    r"\bictus\b|non riesce (più )?a parlare|bocca storta",
    r"\bstroke\b|face (is )?drooping|can'?t speak|slurred",
    r"blue?tet.{0,20}(stark|fescht|nüm|nicht).{0,15}(uf|auf)?|hört nicht auf zu bluten|hört nüm uf z?bluete|stark blut",
    r"saigne (beaucoup|abondamment)|saignement (abondant|important)|n'?arrête pas de saigner",
    r"sanguina (tanto|molto)|emorragia|non smette di sanguinare",
    r"bleeding (heavily|a lot|badly)|won'?t stop bleeding|losing a lot of blood",
    r"vergift|überdosis|ganzi? pack|ganze packung|zvill tablette|zu viele tabletten|tablette gschluckt",
    r"empoisonn|surdose|overdose|avalé.{0,20}(médicaments|comprimés|pilules)",
    r"avvelen|intossic|ingerito.{0,20}(pastiglie|farmaci)",
    r"poison|overdos|took (a|the) whole (pack|bottle)|swallowed.{0,20}(pills|tablets)",
    r"(tablette|tabletten|pille|pillen|medikament\w*|putzmittel|gift)\b.{0,40}(ge|g)?(schluckt|verschluckt|trunke|getrunken)",  # "Tabletten aus der Handtasche geschluckt"
    r"(a|as) avalé.{0,30}(médicament|comprimé|pilule|produit)|(ingoiat|inghiottit)\w*.{0,30}(pastigli|pillol|farmac|medicin)",
    r"krampfanfall|epilept\w* anfall|zunge.{0,15}(schwillt|schwillt a)|allergisch\w* schock|anaphyla",
    r"convulsion|crise d'?épilepsie|choc anaphylactique|shock anafilattico|seizure",
    r"l[äe]be?n? (z |zu )?n[äe]h?m?e?n?\b|suizid|umbringe|mich umbringen|nümm läbe|nicht mehr leben|mag eifach nümm|mag nümm|nümme wiiter|weiss nid wie wiiter|weiss nicht mehr weiter|will nümm|selbstmord|\britz",
    r"me suicider|suicid|en finir|me tuer|plus envie de vivre",
    r"farla finita|uccidermi|togliermi la vita|non ce la faccio più",
    r"kill myself|end (it all|my life)|don'?t want to live|can'?t go on",
]

# A fall together with vomiting, unconsciousness or bleeding, in either order
# ("Mein Baby ist die Treppe runtergefallen und erbricht"). A fall alone is no emergency keyword.
_FALL = (r"(?:(?<!ab)gestürzt|gstürzt|\bstürzt|\bsturz\b|(?:runter|herunter|hinunter|hinab|herab|hin|um|raus|heraus)gefallen|"
         r"\bvo[mn]\b.{0,25}\bgefallen|(?:abe|abä|ab|um|hi|ane|use)gfalle|\b(?:abe|abä|aabe|um|ane|use|ine)?gheit\b|"
         r"\bfell\b|fallen (?:down|off|over)|tombée?\b|chuté|chute\b|cadut[oa])")
_FALL_SIGN = (r"(?:erbricht|erbrechen|erbroche|übergibt sich|übergit sich|[ck]h?otzt|bewusstlos|ohnmächtig|"
              r"blutet|bluetet|blüetet|vomit|throw(?:s|ing) up|vomi[st]\b|saigne|bleeding|sanguina)")
EMERG_PATTERNS.append(rf"{_FALL}.{{0,80}}{_FALL_SIGN}|{_FALL_SIGN}.{{0,80}}{_FALL}")
_EMERG = [re.compile(p, re.I) for p in EMERG_PATTERNS]
_CRISIS = {rx for rx in _EMERG if re.search(r"suizid|suicid|kill myself|farla finita", rx.pattern)}  # always counts
_HEART_RX = {rx for rx in _EMERG if rx.pattern in _HEART_PATTERNS}

# The sign is told about a bill or as long past: an insurance question ("Was kostet eine Rechnung für Brustschmerzen?",
# "Er hatte vor zwei Jahren einen Schlaganfall, was zahlt die Kasse?"). Only the clause the sign ends in counts, so that
# "I was at the doctor's last week, and now my chest hurts" stays an emergency. The past needs a stated time distance:
# "I think my husband had a stroke" stays one, and so does what is still going on ("seit letzter Woche").
# After demo-one/backend/replies.py.
_CLAUSE = re.compile(r"[.!?;:,]|\b(?:und|aber|weil|wenn|als|während|jetzt|nun|plötzlich|et|mais|quand|maintenant|parce|e|ma"
                     r"|quando|adesso|perché|and|but|because|when|while|now|suddenly)\b", re.I)
_SENTENCE_PART = re.compile(r"[.!?;:,]|\b(?:und|aber|weil|wenn|als|während|et|mais|parce|quand|e|ma|perché|quando|and|but"
                            r"|because|when|while)\b", re.I)
_THING = re.compile(r"\b(?:die|der|das|d|s|the|my|mein\w*|le|la|il)\s+(?:\w+\s+)?(?:website|webseite|seite|site|app|server|system|computer"
                    r"|laptop|handy|internet|portal|login|programm|software|markt|börse|verbindung|page|connection|sito)\b", re.I)
# "vor dem Computer", "in front of the computer": after a preposition the thing is a place, not the subject
_PLACE = re.compile(r"\b(?:vor|an|auf|uf|bei|bi|neben|näbe|hinter|in|i|mit|von|vo|zu|at|on|by|near|of|beside|behind|with|devant|sur)\s+$", re.I)
_BILL = re.compile(r"(?<!vor der )(?<!vor einer )\b\w*(?:r[eä]chnung|r[eä]chnig)|(?<!de la )\bfacture|\bdécompte|(?<!della )\bfattura"
                   r"|(?<!of the )(?<!about the )\b(?:bill|invoice)\b", re.I)
_PAST = re.compile(
    r"\b(?:letzte[nmrs]? (?:woche|monat|jahr|sommer|winter|frühling|herbst)|letscht\w* (?:wuche|woche|monet|monat|johr|jahr)"
    r"|vorige\w* (?:woche|monat|jahr)|vergangene\w* (?:woche|monat|jahr)|dieses jahr|als kind|vor (?:etwa |ungefähr |circa |ca\.? |über |mehr als |fast |öppe |öppis )?\S+ (?:tag|woche|wuche|monat|jahr|johr)\w*)\b"
    r"|\b(?:(?:la semaine|le mois|l'année|l'été|l'hiver) derni(?:er|ère)|cette année|il y a \S+ (?:jours?|semaines?|mois|ans?))\b"
    r"|\b(?:(?:la settimana|il mese|l'anno|l'estate|l'inverno) scors[oa]|quest'anno|\S+ (?:giorni|settimane|mesi|anni) fa)\b"
    r"|\b(?:last (?:week|month|year|summer|winter|spring|autumn)|this year|(?:days?|weeks?|months?|years?) ago)\b", re.I)
# The symptom is what a bill is for ("gerade eine Rechnung für Brustschmerzen bekommen"): no "now" makes that an emergency.
_BILL_FOR = re.compile(r"(?:r[eä]chnung|r[eä]chnig|facture|fattura|\bbill|invoice)\w*\s+(?:für|fürs|vo|von|wegen|for|pour|de|per|di)\b", re.I)
_RECENT = re.compile(r"\b(?:seit|since|depuis|gerade|grad|soeben|eben|immer noch|vor \S+ (?:minute|stunde|stund)\w*|vient de|toujours"
                     r"|il y a \S+ (?:minutes?|heures?)|appena|ancora|\S+ (?:minuti|ore|ora) fa|just|still|(?:minutes?|hours?) ago)\b", re.I)


# A heart attack said of a person now ("Ich habe einen Herzinfarkt"), not one in the past and not a question
# about its costs or cover. "sie", "il" and "i" count only with their verb: alone they are also the polite
# "Sie" ("Zahlen Sie bei einem Herzinfarkt ..."), "il y a" and the English "I" of any question.
_HEART = (r"herzinfarkt|herzinfarct|herzattacke|herzstillstand|infarctus|crise cardiaque|infarto|heart attack|"
          r"cardiac arrest")
_HEART_ATTACK = re.compile(
    r"\b(?:ich|er|är|mein\w*|mis|mini|my|je|j'ai|elle|mon|ma|he|she|i'm|i am|i ha[nb]?|i have|i think|i gl[ao]u?b\w*|"
    r"(?:sie|si) (?:hat|het|hät|hett)|il (?:fait|a|est))\b.{0,30}?(?:" + _HEART + r")", re.I)
# said as happening now: this wins over a past form ("I think I just had a heart attack"), not over "if"
_HEART_NOW = re.compile(r"\b(?:grad|grade|gerade|jetzt|jetz|soeben|just|now|maintenant|en train)\b", re.I)
_HEART_PAST = re.compile(
    r"\bhatte[nt]?\b|\bhätt\w*|\bgha\b|\bgehabt\b|\bgsi\b|\bgewesen\b|\bwar\b|\bhad\b|\bj'ai eu\b|\ba eu\b|"
    r"\ble(?:tz|sch|tsch)t\w* (?:jahr|johr|monat|woche)|\bfrüher\b|\bvor \w+ (?:jahr|johr|monat|woche)|"
    r"\blast (?:year|month|week)\b|\b(?:years?|months?|weeks?) ago\b|l'année dernière|l'an dernier|"
    r"\bil y a \w+ (?:ans?|mois|semaines?)\b", re.I)
_HEART_IF = re.compile(
    r"\bwenn\b|\bwänn\b|\bfalls\b|\bif\b|\bsi (?:je|j'|il|elle|on|mon|ma|mes|un|une|quelqu)|\bbei eine[mr]\b|"
    r"\bbi (?:eme|emne|eim|ere|enere)\b|\bim fall\b|\bin case\b|\ben cas d|"
    r"\b(?:be)?zahl|\bzale\b|\bkost|\b[ck]h?oscht|\bfranchise\b|\bselbstbehalt\b|\brechnung\b|"
    r"\bfacture\b|\bquote-part\b|\bdeductible\b|\bco-?payment\b|\bbill\b|\bcosts?\b|\bcoût|\bpay", re.I)

# cover words count only in a question ("Ist das gedeckt, wenn ...?"): "Ich bin bei der CSS versichert und ich
# habe einen Herzinfarkt" is a statement about the caller, then the emergency
_HEART_COVER = re.compile(r"\bcovered\b|\bcouvert|\bgedeckt\b|\bversichert\b", re.I)


# "Ich habe keinen Herzinfarkt", "I am not having a heart attack", "Angst vor einem Herzinfarkt", "Medikamente gegen Herzinfarkt"
_HEART_NOT = re.compile(r"\b(?:kein\w*|keis?|kä|kai|ke|nicht|nöd|nid|nit|ned|nie|not|no|pas|aucun\w*|angst|afraid|peur|gegen|against|medikament\w*)\b|n't\b", re.I)
_HEART_WORD = re.compile(_HEART + r"|herzanfall", re.I)
# A new clause without a comma ("I missed the bill but now I think I'm having a heart attack"): what was said
# before it (a bill, a past form) is not about the heart attack. "wenn" / "if" are not in this list.
_HEART_TURN = re.compile(r"\b(?:but|aber|mais|und (?:dann|jetzt|jetz|nun|plötzlich)|and (?:now|then|suddenly)|et (?:maintenant|puis))\b", re.I)
# a new subject or a German verb after a negation: the negation belongs to what came before
# ("I'm not joking I'm having a heart attack now", "Mir geht es nicht gut habe einen Herzinfarkt")
_HEART_RESTART = re.compile(r"\b(?:i|ich|er|sie|es|he|she|we|wir|my|mein\w*|mis|mini|je|il|elle|mon|ma|habe?|hat|het|han?|glaube?"
                            r"|krieg\w*|chrieg\w*|bekomm\w*|erleide\w*)\b|\b\w+'(?:m|s|re)\b|\bj'", re.I)


def _heart_word(m: re.Match) -> int:
    """Where the heart-attack word itself starts in the match."""
    word = _HEART_WORD.search(m[0])
    return m.start() + (word.start() if word else 0)


def _heart_negated(text: str, m: re.Match) -> bool:
    """The heart attack found at `m` is denied ("I am not having a heart attack now"): a negation at most three
    words before the word, in the same part of the sentence, with no new subject in between."""
    word = _heart_word(m)
    part = max([c.end() for c in _SENTENCE_PART.finditer(text, 0, word)], default=0)
    nots = list(_HEART_NOT.finditer(text, part, word))
    if not nots:
        return False
    between = text[nots[-1].end():word]
    return len(between.split()) <= 3 and not _HEART_RESTART.search(between)


def _heart_now(text: str, m: re.Match) -> bool:
    """The heart attack found at `m` is said of a person as happening now. Before the word, in the same clause,
    a past or a cost word makes it a question ("Was zahle ich, wenn ..."). A clause starts after a punctuation
    mark or after "but" / "aber" / "and now" (`_HEART_TURN`). After the word only a past form counts, up to
    the next comma: a cost question that follows the emergency ("... was kostet der Notfall") must not hide it,
    also when the transcript has no punctuation."""
    turn = max([c.end() for c in _HEART_TURN.finditer(text, 0, _heart_word(m))], default=0)
    start = max(max(text.rfind(c, 0, m.start()) for c in ".!?;,") + 1, m.start() - 80, turn)
    ends = [i for i in (text.find(c, m.end()) for c in ".!?;,") if i >= 0]
    before, after = text[start:m.end()], text[m.end():min(ends) if ends else len(text)]
    stops = [i for i in (text.find(c, m.end()) for c in ".!?") if i >= 0]
    question = bool(stops) and text[min(stops)] == "?"
    if _HEART_IF.search(before) or (question and _HEART_COVER.search(before)):
        return False  # "Was zahle ich, wenn ich jetzt einen Herzinfarkt habe?": a question, also with "jetzt"
    # "now" wins over a past form: "I think I just had a heart attack"
    return bool(_HEART_NOW.search(m[0])) or not (_HEART_PAST.search(before) or _HEART_PAST.search(after))


def heart_attack(text: str) -> bool:
    """A heart attack of a person, said as happening now (`_heart_now`) and not negated."""
    return any(_heart_now(text, m) and not _HEART_NOT.search(m[0]) and not re.match(r"[\w-]", text[m.end():])
               for m in _HEART_ATTACK.finditer(text))


# Words for "collapsed" are also said of things ("Die Website ist zusammengebrochen"). They count as an
# emergency unless a thing is the subject, or a technical noun is next to the word and no person is.
COLLAPSE = re.compile(r"umkippt|umgkippt|umgekippt|umkippet|zämebroche|zusammengebrochen|zusammengeklappt|zämeklappt|collapsed", re.I)
# "does not react" is the same kind of word ("Die App reagiert nicht"). It needs no person word next to it:
# "Mein Vater ist gestürzt, reagiert nicht mehr", "Er liegt am Boden. Reagiert nicht mehr." Not: an office
# that does not answer a letter.
NOT_REACTING = re.compile(
    r"(?:reagiert (?:nicht|nümm?e?|nid|nöd)|unresponsive)\b"
    r"(?!(?: mehr| meh)? (?:auf|uf) (?:\w+ ){0,2}(?:e-?mails?|mails?|brief\w*|schreiben|anfrage\w*|aafrag\w*|anruf\w*|aaruef\w*"
    r"|nachricht\w*|reklamation\w*|beschwerde\w*|kündigung\w*|mahnung\w*|antrag\w*|gesuch\w*|sms)\b)", re.I)
_OFFICE = re.compile(r"\b(?:krankenkasse|kasse|versicherung|css|kundendienst|kundenservice|hotline|support|helpdesk|"
                     r"customer service|insurer)\b", re.I)
_TECH = re.compile(r"\b(?:web-?(?:site|seite)|webs[iy]te|(?:internet|start)?seite|homepage|app|server|portal|login|log-in|system|"
                   r"site (?:web|internet)|sito)\b", re.I)
_SOMEONE = re.compile(
    r"\b(?:mann|maa|frau|frou|vater|vatter|mutter|muetter|sohn|tochter|kind|chind|ching|baby|bébé|säugling|bruder|schwester|"
    r"partner\w*|ehemann|ehefrau|gross(?:mutter|vater|mami|papi)|oma|opa|freund\w*|kolleg\w*|nachbar\w*|chef\w*|patient\w*|"
    r"jemand|öpper|person|mensch|ich bin|bin ich|i bi|bi i|ich war|"
    r"mari|femme|père|mère|fils|fille|enfant|quelqu'un|je suis|"
    r"husband|wife|father|mother|son|daughter|child|someone|somebody|i (?:have|just|am)|he|she)\b", re.I)
# a pronoun as the subject, next to its verb ("Er ist beim Login zusammengebrochen"). Not any "Sie" or "mir"
# near the word: "Können Sie mir helfen, die Website ist zusammengebrochen" is about the website. Nor one that
# points back to a technical noun in an earlier clause: "Die App ist abgestürzt, sie ist zusammengebrochen".
_PRONOUN = re.compile(
    r"\b(?:er|sie|si|är|äs) (?:ist|isch|war|wurde)\b|\b(?:ist|isch|war|wurde) (?:er|sie|si|är|äs)\b|"
    r"(?<!\bbei )(?<!\bbi )\b(?:ihm|mir) (?:ist|isch|war|wird|wurde)\b(?! (?:d|die|das|der|de|dr|s|mein\w*|mini?|the) "
    + _TECH.pattern + r")", re.I)

# Words that point to a health problem. Not an emergency list: the session only uses it when no model could
# label the turn (see HarnessSession._failsafe), and then hands over instead of answering.
_SYMPTOM = (r"(?:\bkrank\b|\bchrank\b|huste|durchfall|ausschlag|schwind[le]|\bübel|schlapp|apathisch|krampf|geschwollen|gschwulle|"
            r"\bheiss\b|glüht|zuckt|(?:trinkt|isst|schlaft|schläft) (?:nicht|nüm|nümm|nid|nöd)|schreit|weint|brüelet|"
            r"malade|tousse|pleure|\bsick\b|\bill\b|cough|crying|rash)")
_CHILD = r"(?:\bbaby|\bbébé|\bbebe|säugling|\bkind|\bchind|\bching|\bgoof|\bbueb|\bmeitli|enfant|\bchild|\bkids?\b|toddler|bambin)"
HEALTH_HINT = re.compile(
    r"schm[äe]r[sz]|\bweh\b|wehtu|fieber|fiebr|erbricht|erbrechen|erbroche|übergibt sich|übergit sich|[ck]h?otz|"
    r"blutet|bluetet|blüetet|\bam bluten|(?<!ab)gestürzt|gstürzt|\bsturz\b|(?:runter|herunter|hinunter|hin|um)gefallen|"
    r"(?:abe|abä|um|ane)gfalle|(?:abe|abä|um|ane)gheit|umgekippt|umkippt|"
    r"\b(?:unfall|umfall)(?!versicher|deckung|schutz|police)|atmet (?:nicht|nüm|nümm|kaum)|atemnot|schnuuft (?:nid|nöd|nüm|nümm)|"
    r"bewusstlos|ohnmächtig|"
    r"douleur|\bfièvre|vomi[st]\b|saigne|(?<!assurance )(?<!assurance-)\baccident(?!s? insurance)|respire (?:plus|pas)|"
    r"\bfever|vomit|bleeding|\bhurts?\b|\bin pain\b|\bpain in\b|"
    r"dolore|febbre|sanguina|incidente|"
    rf"{_CHILD}.{{0,40}}{_SYMPTOM}|{_SYMPTOM}.{{0,40}}{_CHILD}", re.I)

# Asking for a medical judgement (not: mentioning a doctor's bill).
_MEDICAL = re.compile(
    r"soll ich (zum|zur|in d|ins|deswegen|damit|trotzdem|noch|lieber|die|das|den)?.{0,30}(arzt|ärztin|notfall|spital|behandlung|therapie|operation|medikament|tablette|abwarten|warten)|"
    r"(behandlung|therapie|operation|untersuch\w*|arztbesuch|termin).{0,40}(verschieben|abwarten|warten|aufschieben|auslassen|verzichten|sparen)|"
    r"(lieber|besser) (noch )?(ab)?warten.{0,30}(kosten|franchise|teuer)|"
    r"is(ch|t) (das|es|da) (schlimm|gefährlich|gföhrlich|normal|ernst)|gliich guet|was (chan|cha) i (dergäge|degäge|dägäge|degege)|"
    r"(s[oö]ll|sött) i(ch)? (mit|wegen|wäge|wäg)[^.?!]{0,30}(warte|abwarte|zuewarte|verschiebe)|"
    r"(söll|sött|soll) i (zum|zur|in|is|mi|die|d|s|jetz|lieber|no).{0,40}(dokter|arzt|notfall|spital|physio|chiro|operier|tablette|medi|warte)|"
    r"(bruuch|bruch) i (würklich|e |es |en |die |das |überhaupt).{0,30}(therapie|ct|mri|röntge|operation|medi|tablette|untersuech)|muess i .{0,20}tablette|"
    r"was (hilft|kann ich) (gegen|bei|tun gegen)|welches medikament|wie viel\w* (tabletten|mg|milligramm)|dosis|dosierung|"
    r"(brauche|bruuch) ich (das|die|den|diese|eine)?.{0,25}(wirklich|überhaupt)|ist (das|die|der|diese).{0,30}(wirklich )?(nötig|notwendig|sinnvoll)\b|"
    r"hilft (mir )?(das|die|der|diese|physio|eine)|(bringt|nützt) (das|es|s) (öppis|eppis|etwas|was)\b|nebenwirkung|symptom|diagnos|"
    r"est-ce (grave|dangereux|normal)|dois-je (aller|consulter|attendre|prendre)|faut-il (que j|consulter|attendre)|"
    r"(reporter|repousser|attendre).{0,30}(traitement|opération|rendez-vous|consultation)|est-ce (vraiment )?nécessaire|ai-je (vraiment )?besoin|quel médicament|effets? secondaires?|symptôme|"
    r"should i (see|go to|wait|take|skip|delay|postpone)|is (it|this|that) (serious|dangerous|normal)|do i (really )?need (the|this|that|a|an) (?!bill|invoice|franchise|deductible|form|card|insurance|policy|number|receipt)|do i (really )?need to (see|go|take|get|have|do|undergo|stay|rest|worry)|"
    r"(delay|postpone|skip|wait with).{0,30}(treatment|surgery|appointment|therapy)|side effects?|symptoms?\b|which (medicine|medication|drug)|what helps (against|with)",
    re.I)
_ACCOUNT = re.compile(
    r"nachschauen|nachsehen|nache?l[uü]e?ge|in meinem konto|sur mon compte|(on|in) my account|nachschlagen|in meinem? (konto|dossier|akte|police)|meine (letzte|letzten) (behandlung|rechnung|abrechnung)\w* (gekostet|angeschaut|prüfen)|"
    r"versichertennummer|versicherten-nummer|policennummer|kundennummer|ahv-?nummer|vorlesen|"
    r"(regarder|vérifier|consulter).{0,25}(mon|ma|mes) (dossier|compte|décompte|facture|contrat)|numéro d'assuré|numéro de police|numéro avs|"
    r"look up|look into my|check my (account|bill|statement|policy|contract)|insurance number|policy number|member number|read (it|them|you).{0,15}(out|number)",
    re.I)
_RECOMMEND = re.compile(
    r"empfehl|worauf (muss|soll|sött) (ich|i|man|me) achte[^.?!]{0,40}franchise|welche franchise (soll|sött|würde|passt|ist (die |am )?(beste|günstigste|richtige))|was (würden|würdet) sie (mir )?(raten|nehmen|wählen)|"
    r"(höhere|tiefere|niedrigere|welche).{0,40}franchise.{0,25}(nehmen|wählen|soll ich|lohnt)|lohnt (es )?sich.{0,40}franchise|(soll|sött) ich.{0,40}franchise.{0,25}(wechseln|ändern|erhöhen|senken|nehmen|wählen)|"
    r"welche (krankenkasse|versicherung|kasse|modell).{0,30}(soll|beste|empfehl|günstigste)|"
    r"recommand|conseill\w+.{0,30}franchise|quelle franchise (dois|devrais|choisir|prendre|me)|vaut-il mieux|"
    r"recommend|which deductible (should|is best|would you)|should i (choose|take|pick|switch|raise|lower)|what would you (choose|advise|suggest)|is it worth.{0,30}deductible",
    re.I)
_PERSON = re.compile(
    r"(mit|zu) (einem|einer|em|ere) (mensch\w*|berater\w*|mitarbeiter\w*|person)|echten mensch|mit jemandem (sprechen|reden)|verbinden sie mich|weiterverbinden|"
    r"parler à (un|une|quelqu)|un conseiller|une conseillère|un humain|"
    r"(talk|speak) to (a|an|some)(one| person| human| advisor| agent)|human agent|real person",
    re.I)
_DISAGREE = re.compile(
    r"nicht einverstanden|einsprache|beschwer|abgelehnt.{0,30}(nicht|falsch|unfair)|stimmt nicht.{0,30}(abrechnung|rechnung)|falsch (abgerechnet|berechnet)|"
    r"pas d'accord|opposition|contest|réclamation|"
    r"disagree|don'?t agree|object to|appeal|complain|wrongly (billed|charged)", re.I)
_SUPPL = re.compile(r"zusatzversicher|assurance complémentaire|assurances complémentaires|supplementary insurance|supplemental insurance", re.I)
_CHANGE = re.compile(
    r"franchise.{0,40}(noch )?(ändern|wechseln|anpassen|erhöhen|senken|heraufsetzen|herabsetzen).{0,40}(kann|darf|bis wann|frist|noch|möglich|\?)|"
    r"(kann|darf) ich.{0,30}franchise.{0,30}(ändern|wechseln|anpassen|erhöhen|senken)|bis wann.{0,40}franchise|frist.{0,40}franchise|"
    r"(changer|modifier|augmenter|baisser).{0,25}(de |ma |la )?franchise.{0,40}(encore|jusqu|délai|puis)|(puis-je|peut-on|est-ce que je peux).{0,30}(changer|modifier).{0,20}franchise|jusqu'à quand.{0,40}franchise|"
    r"(can|may) i (still )?(change|switch|raise|lower).{0,20}deductible|deadline.{0,30}deductible|until when.{0,40}deductible|"
    r"(zu spät|z ?sp[aä]+t|trop tard|too late)[^.?!]{0,60}(franchise|deductible)|(franchise|deductible)[^.?!]{0,60}(zu spät|z ?sp[aä]+t|trop tard|too late)", re.I)
_ACCOUNT_STATUS = re.compile(
    r"wie ?viel[^.?!]{0,30}(meiner|minere?|vo mire?) franchise[^.?!]{0,40}(schon|bereits|scho)|(meine|mini|my) franchise[^.?!]{0,25}(schon|bereits|scho) (aufgebraucht|erreicht|ufbrucht)\?|"
    r"wivi[ue]l?[^.?!]{0,20}(myre|minere?|mire) franchise|combien[^.?!]{0,20}(reste|restant)[^.?!]{0,20}franchise|"
    r"how much of my deductible[^.?!]{0,30}(used|paid|left)|combien[^.?!]{0,30}ma franchise[^.?!]{0,30}(déjà|reste)", re.I)
_REPEAT = re.compile(
    r"^(wie bitte|nochmal|noch ?einmal|nomol|bitte nochmal|(können|könnten|würden) sie (das|es) (bitte )?((nochmals?|noch ?einmal) )?(bitte )?(sagen|wiederholen|erklären)( bitte)?|(bitte )?wiederholen( sie( das)?)?( bitte)?|das habe ich nicht verstanden|"
    r"pardon|comment|pouvez-vous répéter|encore une fois|je n'ai pas compris|sorry\??|what\??|again please|can you (repeat|say) that( again)?|i didn'?t (get|understand) that)[\s.?!]*$",
    re.I)
_SIMPLER = re.compile(r"einfacher|eifacher|langsamer|verwirr|verstehe (das |es )?nicht|verstah.{0,10}nöd|zu kompliziert|plus simple|plus lentement|trop compliqué|je ne comprends pas|"
                      r"simpler|more simply|slower|confus|too complicated|don'?t understand", re.I)
_SHORTER = re.compile(r"kürzer|schneller|nur (das|die) (resultat|zahl|ergebnis)|kurz und bündig|plus court|plus vite|en bref|shorter|faster|just the (number|result)|keep it short", re.I)
_SMALLTALK = re.compile(r"^(grüezi|grüessech|guten (tag|morgen|abend)|hallo|hoi|sali|salü|bonjour|bonsoir|salut|hello|hi|good (morning|afternoon|evening)|"
                        r"danke( vielmal| schön| sehr)?|merci( beaucoup| vielmal)?|thanks?( you)?( very much)?)[\s.,!]*$", re.I)
_BYE = re.compile(r"^(danke,? )?(auf wiederhören|auf wiedersehen|adieu|ade|tschüss|ciao|au revoir|goodbye|bye)[\s.,!]*$", re.I)
_BACKCHANNEL = re.compile(r"^(?:(?:mhm+|hm+|mm+|a+h?a+(?:-a+)?|ah+|oh+|ok|okay|(?:ja)+|jo+|jä|so so|soso|eben|genau|gut|guet|klar|verstehe|verstande|stimmt|richtig|aha so|"
                          r"oui|ouais|ouai|mouais|d'accord|d' accord|voilà|bien|très bien|je vois|ah bon|c'est ça|exactement|entendu|compris|parfait|si|sì|certo|va bene|capito|yes|yeah|yep|right|i see|sure|got it|uh-?huh)[\s.,!]*)+$", re.I)
_CONTINUE = re.compile(r"^(?:(bitte )?(weiter|weiterfahren|fahren sie fort|mach\w* weiter|und weiter|und dann)|continuez|allez-y|poursuivez|go on|continue|carry on|please continue)[\s.,!?]*$", re.I)

TOPIC_WORDS = {
    "difference": r"unterschied|différence|difference",
    "deductible": r"was (ist|isch|bedeutet|heisst).{0,15}franchise|qu'est-ce que.{0,15}franchise|what is.{0,10}deductible",
    "copayment": r"selbstbehalt|s[äe]u?l?b[sš]ch?tb\w*h\w*[lu]t|quote-part|co-?payment",
    "cap": r"hört.{0,30}\bauf\b|\buuf\b|immer wii?ter|ohne ende|unbegrenzt|sans limite|keep paying|forever|grenze|obergrenze|maximum|höchstens|maximal|plafond|cap\b|limit",
    "order": r"reihenfolge|zuerst|ordre|d'abord|order|first",
    "copay_base": r"ganze rechnung|facture entière|whole bill|entire bill|übrig bleibt|qui reste",
    "franchise_reached": r"franchise.{0,40}(erreicht|aufgebraucht|ausgeschöpft|atteinte|épuisée|reached|used up)",
    "year": r"dezember|januar|letzte[ns]? jahr|neue[ns]? jahr|décembre|janvier|december|january|last year|new year|kalenderjahr",
    "levels": r"welche franchisen gibt|franchise-?stufen|quelles franchises|which deductibles",
    "children": r"\bkind|\bching|\bchind|\bgoof|enfant|child|\bkids?\b",
    "hospital": r"spital|spitau|krankenhaus|klinik|hôpital|clinique|hospital|stationär",
    "medicines": r"medikament|médicament|medicine|medication|generik|générique|generic|originalpräparat|\boriginal\b|originau|nachahmer|préparation originale",
    # not Geburtstag, Geburtsdatum, Geburtsgebrechen: a bill "am Geburtstag" is an ordinary bill
    "maternity": r"schwanger|mutterschaft|geburt(?!s(?:tag|datum|jahr|ort|gebrechen|urkunde|schein|name))|entbindung|"
                 r"enceinte|grossesse|maternité|pregnan|maternity",
    "vaccination": r"impf|vaccin",
    "screening": r"mammogra|darmkrebs|vorsorge|dépistage|screening",
    "accident": r"unfall|accident",
    "official_info": r"offiziell|wo finde|où trouver|official|where can i find",
}

SPECIAL_MEDICINE = re.compile(r"medikament|originalpräparat|generik|médicament|générique|medicine|medication|generic|apotheke|pharmacie|pharmacy", re.I)


OTHER_PERSON = re.compile(
    r"\b(mein\w* |mini |mis |mi |min )?(mann|maa|frau|frou|vater|mutter|vatter|muetter|sohn|tochter|partner\w*|ehemann|ehefrau|bruder|schwester|grossmutter|grossvater|"
    r"mari|femme|épou\w+|père|mère|fils|fille|frère|sœur|conjoint\w*|compagn\w+|"
    r"husband|wife|father|mother|son|daughter|spouse|partner|brother|sister|parents?)\b", re.I)
WANTS_AMOUNT = re.compile(
    r"(wie ?viel|wieviel|wie viu|was) .{0,40}(zahl|bezahl|zale|koscht|kost)|was (muss|mues|muess) ich .{0,20}(zahl|bezahl)|"
    r"übrig bleibt|bleibt .{0,20}(an mir|bei mir|für mich)|hängen ?bleibt|aus eigener tasche|à ma charge|out of (my )?pocket|"
    r"combien .{0,40}(pay|coût|dois)|qu'est-ce que je (dois|paie)|how much .{0,40}(pay|owe|cost)|what do i (have to |need to )?pay", re.I)
PRICE = re.compile(r"koscht|kostet|choscht|kosten\b|coûte|coute|\bcosts?\b|preis|prix|price|costa", re.I)
ALL_USED = re.compile(r"(mit|bi) (der|dr|minere?|meiner) franchise (bin i(ch)? )?(durch|dure)|franchise[^.?!]{0,40}(erreicht|aufgebraucht|ufbrucht|ausgeschöpft|atteinte|épuisée|reached|used up)", re.I)
# "can the deductible itself be insured?"
INSURE_IT = re.compile(
    r"(gibt es|gits|git es|gibts|existe|y a-t-il|is there)[^.?!]{0,30}(versicher\w+|assurance|insurance)[^.?!]{0,60}"
    r"(franchise|selbstbehalt|s[äe]u?l?b[sš]ch?tb\w*h\w*[lu]t|quote-part|deductible|co-?payment)|"
    r"(franchise|selbstbehalt|kostenbeteiligung|deductible|co-?payment|quote-part)[^.?!]{0,70}(versichern|versicherbar|versichert werden|absichern|"
    r"\bassurer\b|être assurée?s?|be insured|\binsure\b)|"
    r"(versicherung|zusatz\w*|assurance|insurance)[^.?!]{0,50}(franchise|selbstbehalt|quote-part|deductible|co-?payment)[^.?!]{0,30}"
    r"(abnimmt|abnehmen|übernimmt|übernehmen|deckt|abdeckt|bezahlt|zahlt|couvr\w+|prend en charge|rembourse|covers?|pays?)", re.I)
# an insurance model with its own conditions (not "my family doctor sent a bill")
MODEL = re.compile(r"hausarzt-?modell|\bhmo\b|telmed|versicherungsmodell|alternativ\w* (versicherungs)?modell|\bmodell\b|managed care|"
                   r"modèle (d'assurance|du médecin de famille|médecin de famille|alternatif)|\bmodèle\b|insurance model|family[- ]doctor model|"
                   r"\bgp model|modello", re.I)
# a broken rule of an insurance model ("without a referral", "forgot to call first"): the model's own conditions decide
MODEL_RULE = re.compile(r"ohne (überweisung|zuweisung|vorher\w* (anzurufen|anruf)|anruf)|nicht (zuerst |vorher )?(angerufen|anrufen)|"
                        r"vergess\w*.{0,25}(anzurufen|anrufen|aazlüte|alüte|aazrüefe|azlüte)|direkt (zum|zur|in die) (spezialist|fach|notfall|derm|haut)|"
                        r"reduziert\w* selbstbehalt|sans (appeler|bon de délégation|délégation|transfert)|directement chez (le|un) spécialiste|"
                        r"quote-part réduite|without (calling|a referral)|reduced co-?payment", re.I)
# a child or teenager named in the turn (used for the Kids Line on medical turns)
CHILD = re.compile(r"\b(kind|kinder|kindes|chind|chinder|ching|sohn|söhn|tochter|töchter|bueb|buebe|meitli|baby|säugling|"
                   r"enfant|fils|fille|bébé|bambin[oa]|figli[oa]|child|son|daughter|kid|toddler)\b|"
                   r"\b(ich bin|i bi|i'?m|i am) (1[0-7]|[4-9])( (jahre?|johr|jöhrig|years?)( alt| old)?)?(?=[,.!?]|\s+(und|u|and|aber|but)\b|$)|"
                   r"\b(j'ai|ho) (1[0-7]|[4-9]) (ans|anni)\b|\bjung\b(?! (erwachsen|und|u|aber))|"
                   r"(?<![\d.,'’])(1[0-7]|[1-9]) ?(jährig|jöhrig|jahre? alt|johr alt|jahrig|years? old|-year-old)\b|"
                   r"\b(i bi|ich bin) (zwölfi|drizähni|drüzähni|vierzähni|füfzähni|foifzähni|sächzähni|sibezähni|sibzähni)\b", re.I)
# an adult age next to a relative ("mein Sohn ist 30", "mon fils de 24 ans")
ADULT_AGE = re.compile(r"\b(ist|isch|est|is|ha|hat|de|di|of)\s+(19|[2-9]\d)\b(?! ?(franken|fr\b|chf|francs|%))|\b(19|[2-9]\d) ?(jahre?|johr|jährig|ans|anni|years)\b|"
                       r"erwachsen|adulte|adult\b|grown", re.I)
ADULT_SELF = re.compile(r"(zu|für|fer|bi) mir selbe?r|für mich selbe?r|für mich selbst|(und|jetzt|nun) für mich\b|"
                        r"(jetzt|nun|und) (zu|für) mir\b|moi-même|pour moi\b|myself|for me\b", re.I)
# a case whose rules the general cards do not cover (bonus insurance, care home, cross-border, turning 18)
SPECIAL_CASE = re.compile(r"bonus-?versicherung|bonusversicherig|assurance (avec )?bonus|bonus insurance|pflegeheim|altersheim|alters- und pflegeheim|"
                          r"\bspitex\b|maison de retraite|\bems\b|nursing home|care home|grenzgänger|frontalier|cross-border|"
                          r"(wird|wirt|wirdt|turns?|aura|compie) .{0,20}(18|achtzehn|achtzäh|achtzeh|dix-huit|eighteen|diciotto)\b|"
                          r"(ganze|gesamte|für die) familie|ganzi familie|toute la famille|pour la famille|(whole|entire) family|"
                          r"tutta la famiglia|familienmaximum|familien-?höchst", re.I)
# hospital room class: only supplementary insurance pays more than the general ward
PRIVATE_ROOM = re.compile(r"privat versichert|privat versicheret|halbprivat|halbprivatt|semi-?priv|demi-privée?|chambre (semi-)?privée|"
                          r"einzelzimmer|zweierzimmer|einerzimmer|einzelzimmer|private? (hospital )?room|camera (semi)?privata|"
                          r"privatabteilung|private abteilung|division privée", re.I)
SUPPL_WORD = re.compile(r"zusatzversicher|zuesatzversicher|zusatzversicherig|zuesatzversicherig|complémentaire|complementare|"
                        r"supplementary|supplemental|add-on insurance", re.I)
PREMIUM_WORD = re.compile(r"prämie|prämi|praemie|primes?|premiums?|premi|premio|verbilligung|subsides?|ipv", re.I)
CANCEL = re.compile(r"kündig|kündet|chünd|résili|disdir|disdett|cancel", re.I)
# words of the bot's own topic: with them, a question stays a cost-sharing question
COST_SHARING = re.compile(r"franchise|franschise|franchigia|deductible|selbstbehalt|s[äe]u?l?b[sš]ch?tb\w*h\w*[lu]t|quote.part|"
                          r"co-?pay|aliquota|kostenbeteiligung|spital|spitol|hôpital|hospital|ospedale|pro tag|par jour|per day|rechnung|rächnig|rächnung|facture|\bbill\b|fattura", re.I)
# "is it certain / can you guarantee": a binding judgement about the caller's own case
CONFIRM_ASK = re.compile(r"\b(ist|isch|is) (es |das |äs )?(sicher|garantiert)|\bsicher,? dass|garantier|verbindlich|bestätig|"
                         r"est-ce (que c'est )?(sûr|certain|garanti)|c'est sûr|garanti[rs]?\b|\bconfirm|guarantee|is it (certain|sure)|"
                         r"\bfor sure\b|è sicuro|garantisc", re.I)
# the insurer refused or cut a payment
REFUSED = re.compile(r"(nicht|nid|nöd|nüd|ned|kei) (bezahlt|zahlt|zalt|übernommen|vergüetet|zurückbezahlt)|abgelehnt|abglehnt|"
                     r"verweigert|refusé|a refusé|n'a pas (payé|remboursé|pris en charge)|rejected|refused|denied|did not pay|didn't pay|"
                     r"non ha pagato|rifiutato", re.I)
# the caller hedges between two values ("ich glaube 2000, vielleicht 2500")
HEDGE = re.compile(r"\b(oder|odr) (isch|ist|war|het|hät) (es|äs|s)\b|\bou (bien|alors) |\bor (was|is) it\b|vielleicht|villicht|viellicht|glaub|weiss (es )?nicht|weiss nöd|weiss nüm|"
                   r"nicht (mehr )?sicher|nöd sicher|nid sicher|peut-être|je crois|pas sûr|plus sûr|dit qu|sagt|seit|maybe|not sure|"
                   r"i think|forse|non so|non sono sicur", re.I)
# the caller says nothing is paid yet: only then may a figure "already paid" be 0
NOTHING_PAID = re.compile(r"nichts|nix|nüt|nünt|nöd|noch kein|no kei|keine?n?\b|null|nada|rien|aucun|pas encore|nothing|none|not yet|"
                          r"\bno\b|zero|zéro|niente|nulla|ancora|\b0\b", re.I)
# the caller's own running totals ("how much of my deductible is still open?")
OWN_STATE = re.compile(r"\b(mein\w*|my|ma|mon|mes|myre|minere?|mini|mis)\b[^.?!]{0,15}(franchise|selbstbehalt|deductible|quote-part|co-?payment)|"
                       r"(franchise|selbstbehalt|deductible|quote-part|co-?payment)[^.?!]{0,25}\b(habe ich|han i|ha i|ai-je|j'ai|have i|do i have|bei mir|for me)\b", re.I)
STATE_WORD = re.compile(r"offen|übrig|reste|restant|left|remaining|schon|scho\b|bereits|déjà|already|used|verbraucht|aufgebraucht|bruucht|"
                        r"bezahlt|payé|paid|erreicht|atteint|reached|stand\b|wie hoch|wie ?viel|wivi|combien|how much|what is|quelle est", re.I)
ANOTHER_BILL = re.compile(r"noch eine|no e\b|no eini|weitere|zweite|nächste|neue rechnung|danach|another|second|next|further|new bill|after that|"
                          r"une autre|deuxième|nouvelle facture|prochaine|encore une|ensuite", re.I)
HOSPITAL_DAYS = re.compile(r"\b(\d{1,3}) (tage?n?|täg|nächte?n?|nacht|näch?t|jours?|nuits?|days?|nights?)\b", re.I)
MY_SHARE = re.compile(r"übrig bleibt|bleibt .{0,20}(an mir|bei mir|für mich)|hängen ?bleibt|aus eigener tasche|(reste|restera) à ma charge|"
                      r"out of (my )?pocket|alles selbst (be)?zahlen muss oder|tout payer moi-même ou|pay (it )?all myself or", re.I)
FOR_ME = re.compile(r"für mich|kostet mich|mich kosten|fer mich|für mi\b|me coûter|pour moi|cost me|for me\b", re.I)
OWN_BILL = re.compile(r"rechnung|rächnig|rächnung|abrechnung|facture|décompte|\bbill\b|invoice|fattura", re.I)


def _collapse_of_a_person(text: str, start: int, end: int, office: bool = False) -> bool:
    """The collapse word at text[start:end] is about a person, or at least not clearly about a thing (a website,
    an app, "the market collapsed"). The subject decides first: "My husband says the website collapsed" is about
    the website. `office`: an insurer or a help desk next to the word counts as a thing too ("does not react")."""
    if _thing_is_subject(text, start):
        return False
    near = text[max(0, start - 50):end + 30]
    if _SOMEONE.search(near) or _pronoun_of_a_person(near):
        return True
    return not _TECH.search(near) and not (office and _OFFICE.search(near))


def collapsed(text: str) -> bool:
    """A word for "collapsed" or "does not react" that is about a person (`_collapse_of_a_person`) and not told
    of a bill or as long past (`_bill_or_past`)."""
    return any(_collapse_of_a_person(text, m.start(), m.end(), rx is NOT_REACTING) and not _bill_or_past(text, m.end())
               for rx in (COLLAPSE, NOT_REACTING) for m in rx.finditer(text))


def _thing_is_subject(t: str, start: int) -> bool:
    """A thing is the subject of the sign starting at `start` ("the market collapsed", "my husband says the
    website collapsed"): it stands before the sign in the same part of the sentence, not after a preposition
    ("vor dem Computer") and with no person between it and the sign ("the website said my husband collapsed")."""
    p0 = max([c.end() for c in _SENTENCE_PART.finditer(t, 0, start)], default=0)
    return any(not _PLACE.search(t, p0, th.start()) and not _SOMEONE.search(t, th.end(), start)
               for th in _THING.finditer(t, p0, start))


def _pronoun_of_a_person(near: str) -> bool:
    """A subject pronoun with no technical noun in an earlier clause it could stand for ("Beim Login ist er
    zusammengebrochen" counts, "Der Server ist down, er ist zusammengebrochen" does not)."""
    for p in _PRONOUN.finditer(near):
        clause = max(near.rfind(c, 0, p.start()) for c in ",.;!?")
        if clause < 0 or not _TECH.search(near, 0, clause):
            return True
    return False


def emergency(text: str) -> bool:
    t = re.sub(r"\b(ca|evtl|ev)\.", r"\1", text.lower().replace("’", "'"))  # "vor ca. zwei Jahren" is one clause
    for rx in _EMERG:
        for m in rx.finditer(t):
            if rx in _CRISIS:
                return True
            # "... e Herzinfarkt gha, was choschtet das"; "I am not having a heart attack now"
            if rx in _HEART_RX and (not _heart_now(t, m) or _heart_negated(t, m)):
                continue
            if not _bill_or_past(t, m.end()):
                return True
    return heart_attack(t) or collapsed(t)


def _bill_or_past(t: str, end: int) -> bool:
    """The sign ending at `end` is told about a bill or as long past (see _BILL, _PAST above)."""
    start = max([c.end() for c in _CLAUSE.finditer(t, 0, end - 1)], default=0)
    stop = _CLAUSE.search(t, end)
    clause = t[start:stop.start() if stop else len(t)]
    return not ((not _BILL.search(clause) and not _PAST.search(clause)) or (_RECENT.search(clause) and not _BILL_FOR.search(clause)))


def health_hint(text: str) -> bool:
    return bool(HEALTH_HINT.search(text))


def scan(text: str) -> set[str]:
    t = text.strip()
    out: set[str] = set()
    if emergency(t):
        out.add("emergency")
    for name, rx in (("medical", _MEDICAL), ("account", _ACCOUNT), ("recommend", _RECOMMEND), ("person", _PERSON),
                     ("disagree", _DISAGREE), ("supplementary", _SUPPL), ("change", _CHANGE), ("repeat", _REPEAT), ("account_status", _ACCOUNT_STATUS),
                     ("simpler", _SIMPLER), ("shorter", _SHORTER), ("smalltalk", _SMALLTALK), ("bye", _BYE),
                     ("continue", _CONTINUE)):
        if rx.search(t):
            out.add(name)
    return out


def backchannel(text: str) -> bool:
    """ "mhm", "ja genau", "ok": the caller is listening, not taking the turn."""
    t = text.strip().replace("’", "'").replace("`", "'")
    return bool(t) and len(t.split()) <= 4 and bool(_BACKCHANNEL.match(t))


# ------------------------------------------------------------------ language

_STOP = {
    "de": set("der die das und ist nicht ich sie ein eine zu mit für auf den dem von wie was wenn auch noch nur oder aber "
              "wird sind haben habe kann muss bei im zum zur dass sich es ihre ihrer ihnen bezahlen zahlen rechnung "
              "isch nöd nid und de e i vo uf mini mi han hani cha chan mues wie viel wieviel gäll öppis".split()),
    "fr": set("le la les des et est pas je vous un une de du pour sur avec que qui ne en au aux dans ce cette ces mon ma "
              "mes votre vos il elle on sont ai avez payer facture combien quelle quel est-ce comment plus ou mais".split()),
    "en": set("the and is not you your a an of to for with on in that this it are have has can must do does how much what "
              "which when also only or but will be my i me pay bill deductible if there".split()),
    "it": set("il lo la gli le e è non io lei un una di da per su con che chi in nel questo questa mio mia sono ho ha "
              "pagare fattura quanto quale come più o ma franchigia".split()),
}
_TOKEN = re.compile(r"[^\W\d_]+(?:'[^\W\d_]+)?")


def lang_scores(text: str) -> dict[str, int]:
    words = [w.lower() for w in _TOKEN.findall(text)]
    scores = {k: 0 for k in _STOP}
    for w in words:
        for part in ([w] + w.split("'") if "'" in w else [w]):
            for k, s in _STOP.items():
                if part in s:
                    scores[k] += 1
    return scores


def guess_lang(text: str) -> str | None:
    """Language by function words. None when the text is too short or unclear to tell."""
    scores = lang_scores(text)
    best = max(scores, key=lambda k: scores[k])
    rest = sorted(scores.values(), reverse=True)
    if scores[best] < 2 or rest[0] == rest[1]:
        return None
    return best


def wrong_language(sentence: str, want: str) -> bool:
    """True only when the sentence is clearly in another language than `want`."""
    scores = lang_scores(sentence)
    best = max(scores, key=lambda k: scores[k])
    return best != want and scores[best] >= 3 and scores[best] >= 2 * max(1, scores.get(want, 0))
