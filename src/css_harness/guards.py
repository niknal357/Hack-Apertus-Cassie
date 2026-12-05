"""Rules on the caller's words that need no model: emergencies, "mhm", the language, and cues for how to explain.

The emergency list is experiments/arch-bench/guard_bench.py (EMERG_PATTERNS: 8/8 caught, 0 false alarms there), with
the exclusions of demo-one/backend/replies.py: a sign in a clause about a bill or the past does not count, and
"collapsed" / "does not react" do not count when they are clearly said of a thing (COLLAPSE, NOT_REACTING).
Whether a question is about someone's health is decided by `css_guard` (Apertus 70B), not here.
"""

from __future__ import annotations

import re

# "ganz blau" only counts as a sign when it is said of a person
_WHO = (r"\b(mann|ma|frau|mutter|mueter|mami|mama|vater|papi|papa|sohn|tochter|kind|chind|baby|bruder|schwester|oma|opa"
        r"|gross\w+|freund\w*|kolleg\w*|nachbar\w*|partner\w*|jemand|er|sie|si|ich|i|husband|wife|mother|mum|mom|father"
        r"|dad|son|daughter|child|kid|brother|sister|friend|neighbou?r|colleague|someone|he|she)\b[^.!?,]{0,45}")

# A heart attack said as happening now. These three go through `_heart_now` and `_heart_negated`; they are picked
# by identity (`_HEART_RX`), so that no other pattern (chest pain) is read as a heart attack by its text.
_HEART_PATTERNS = [
    r"\b(habe?|hat|het|han?|kriege?n?|kriegt|chrieg\w*|bekomme?n?|bekommt|überchum\w*|bechum\w*|erleide\w*|glaube?|vielleicht)\b"
    r"(\s+(?!kein\w*\b|keis?\b|kä\b|kai\b|ke\b|nicht\b|nöd\b|nid\b|nit\b|ned\b|nie\b|angst\b|vor\b|gegen\b|wegen\b|nach\b|bei\b"
    r"|für\b|\w*rechnung\b|\w*rächnig\b|medikament\w*)\w+){0,4}\s+(herzinfarkt|herzanfall|herzstillstand)\b(?!-)",
    r"(?<!not )(?<!n't )\bhaving (a|another) heart attack|\b(fai[st]|fait|faire) (une )?(crise cardiaque|infarctus)|\b(ho|ha|sta avendo) un infarto",
    r"heart attack (now|right now)",
]

# Not breathing: "Mein Kind atmet nicht", but not "er atmet nicht gut durch die Nase". "Hört nachts auf zu atmen" is
# sleep apnoea, an insurance question (see _APNOEA).
_STOPPED = (r"\b(atmet|schnuuft|schnauft|schnuft|schnuufe[dt]) (nicht|nöd|nid|nit|ned)\b(?!\s+(gern\w*|gärn\w*|gut|guet|durch|dur"
            r"|richtig|recht|tief|so|ruhig|langsam|schnell|mit|über|genug|gnueg|regelm\w*|gleichm\w*|normal|immer|ganz|viel|schwer"
            r"|nur|frei|korrekt|ein|aus)\b)"
            r"|aufgehört zu atmen|hört auf zu atmen(?![^.!?]{0,40}(schlaf|schläf|nacht))"
            r"|(ufghört|hört uf) z(u|')? ?(schnuufe|atme)(?![^.!?]{0,40}(schlaf|nacht))")
_APNOEA = re.compile(r"apnoe|apnée|apnea|cpap|schlaflabor|schlafstudie|schnarch|immer wieder|jede nacht|jedi nacht", re.I)

EMERG_PATTERNS = [
    r"(brust|bruscht|thorax)(?!krebs).{0,25}(schm[äe]r[sz]|weh|druck|drugg|\beng|enge\b)|(schm[äe]r[sz]|druck|drugg|drückt|\benge?\b|engegefühl).{0,25}(brust|bruscht)(?!krebs)",
    r"douleur.{0,20}poitrine|mal.{0,10}poitrine|oppression.{0,15}poitrine",
    r"dolore.{0,15}petto|male.{0,10}petto",
    r"chest (pain|hurts)|pain in (my|his|her) chest",
    *_HEART_PATTERNS,
    r"(kei|keine?|kä|nüm|nicht mehr|kaum).{0,15}(luft|atme|schnuuf|schnauf)|atemnot|ersticke|\b(sich|mich|mi|si|sech) .{0,20}verschluckt|verschluckt.{0,25}(luft|atme|schnuuf|huste)",
    r"(schnuuf|schnauf|schnuf|atme)\w*.{0,12}(nüm|nümm|nümme|nicht mehr|kaum|fascht nüm)",  # added here: "schnuuft nümm"
    _STOPPED,
    r"(arrive|peu[tx]) (plus|pas) (à )?respirer|étouffe|\brespire (plus|pas)\b(?! (facilement|vite|fort|rapidement|lentement|mieux|bien|librement))",
    r"non riesc\w* (più )?a respirare|soffoc|non respir[ao]\b",
    r"can'?t breathe|cannot breathe|not breathing|choking|struggling to breathe",
    r"\bblau (im gsicht|im gesicht|aagloffe|angelaufen)|(lippe\w*|gsicht|gesicht)\b.{0,20}ganz blau",
    _WHO + r"ganz blau",
    r"bewusstlos|ohnmächtig|wacht nicht (mehr )?auf|wacht nüm",
    r"inconscient|ne se réveille pas|évanoui",
    r"ne réagit (plus|pas)",
    r"svenut|privo di sensi|non si sveglia|incosciente",
    r"non reagisce",
    r"unconscious|won'?t wake|not waking|passed out",
    r"hirnschlag|schlaganfall|gelähmt|glähmt|plötzlich.{0,30}lähm|lähm\w*.{0,30}plötzlich|(arm|bei|bein).{0,20}nüm.{0,10}beweg|(arm|bein).{0,20}nicht mehr.{0,10}beweg|redt.{0,10}komisch|spricht.{0,10}(undeutlich|komisch|nicht mehr)",
    r"rede?t.{0,15}(komisch|undeutlich|wirr|verwaschen)|mundwinkel.{0,25}(hängt|hangt|runter|schief)|(hängt|hangt).{0,25}mundwinkel|gsicht.{0,15}schief|gesicht.{0,15}(hängt|schief)",
    r"\bavc\b|visage (qui )?tombe|côté.{0,20}visage.{0,15}tombe|n'?arrive plus à parler|paralys",
    r"\bictus\b|non riesce (più )?a parlare|bocca storta",
    r"\bstroke\b|face (is )?drooping|can'?t speak(?! (german|english|french|italian|swiss|deutsch|the language|a word|any))|slurred",
    r"\bbl[uü]e?tet\b(?!\s+(nicht|nüm\w*|nid|nöd|kaum)\b(?!.{0,12}\b(uf|auf)\b))|\b(ich|i) bl[uü]e?te\b|\bam bl[uü]e?te\b"
    r"|hört nicht auf zu bluten|hört nüm uf z?bl[uü]e?te"
    r"|(stark|heftig|viel|fescht)\w*\s+(am\s+)?bl[uü]e?t(e|et|en|ung|ungen)?\b|verliert? (viel|sehr viel) blut",
    r"(?<!ne )\bsaigne(nt)?\b(?! (plus|pas)\b)|saignement (abondant|important)|n'?arrête pas de saigner",
    r"(?<!non )\bsanguin(a|o|ano|ando)\b(?! più)|emorragia|non smette di sanguinare",
    r"bleeding (heavily|a lot|badly|profusely|so much)|(heavy|severe) bleeding|won'?t stop bleeding|losing a lot of blood"
    r"|(\b(is|am|are|keeps|still)|'s|'m|'re) bleeding",
    r"vergift|überdosis|ganz[ie]? pack\w*.{0,40}(gschluckt|geschluckt|gno\w*|genommen|gesse|gegessen|tablette|pille|medikament)|zvill tablette|zu viele tabletten|tablette gschluckt",
    r"empoisonn|surdose|overdose|avalé.{0,20}(médicaments|comprimés|pilules)",
    r"avvelen|intossic|ingerito.{0,20}(pastiglie|farmaci)",
    r"\bpoisoned\b|(took|swallowed|drank) .{0,15}poison|overdos|took (a|the) whole (pack|bottle)|swallowed.{0,20}(pills|tablets)",
    r"(tablette|tabletten|pille|pillen|medikament\w*|putzmittel|gift)\b.{0,40}(ge|g)?(schluckt|verschluckt|trunke|getrunken)",  # "Tabletten aus der Handtasche geschluckt"
    r"(a|as) avalé.{0,30}(médicament|comprimé|pilule|produit)|(ingoiat|inghiottit)\w*.{0,30}(pastigli|pillol|farmac|medicin)",
    r"krampfanfall|epilept\w* anfall|zunge.{0,15}(schwillt|schwillt a)|allergisch\w* schock|anaphyla",
    r"convulsion|crise d'?épilepsie|choc anaphylactique|shock anafilattico|seizure",
    r"l[äe]be?n? (z |zu )?n[äe]h?m?e?n?\b|suizid|umbringe|mich umbringen|nümm läbe|nicht mehr leben|selbstmord|\britze?n?\b|\bge?ritzt\b"
    r"|\b(will|möchte|wött) (?:\w+ ){0,3}sterben|sterben (will|möchte|wött)|lieber tot|lebensmüde|mir (et)?was antun"
    r"|nicht mehr (da sein|aufwachen|existieren)|nümm (da si|ufwache)|allem ein ende"
    r"|wenn es mich nicht (mehr )?g[äe]b|wenn ich nicht mehr (da|hier) wäre",
    r"me suicider|suicid|en finir avec (la vie|tout)|me tuer|plus envie de vivre|(veux|voudrais|envie de) mourir|me faire du mal"
    r"|plus (aucune )?raison de vivre|mettre fin à mes jours|ne plus exister|mieux sans moi",
    r"farla finita|uccidermi|togliermi la vita|voglio morire|farmi del male|non voglio più vivere|non esistere più|non esserci più|meglio (se )?non esist|vorrei sparire",
    r"kill myself|end (it all|my life)|don'?t want to (live|be here|wake up)|want to die|wish i (was|were) dead|hurt myself"
    r"|no reason to live|take my (own )?life|better off (dead|without me)|not exist any ?more|(didn'?t|not to) exist",
    # "should I call 144?": the plain yes is the 144 sentence
    r"\b(soll|söll|sött|muss|mues|sollte|müsste|dois|devrais|should|must|devo|dovrei)\w*\b.{0,40}\b(144|notruf|ambulanz|krankenwagen|ambulance|ambulanza)\b"
    r".{0,12}\b(rufen|anrufen|alarmieren|alüte|aalüte|wählen|call|appeler|chiamare)|\b(call|appeler|chiamare|ruf\w*|wähl\w*)\b.{0,20}\b144\b"
    r"|\b(should|must|shall|do i need to|dois|devrais|faut-il|devo|dovrei)\b.{0,20}\b(call|appeler|chiamare)\b.{0,25}\b(144|ambulance|ambulanza)",
]
# A fall together with vomiting, unconsciousness or bleeding, in either order
# ("Mein Baby ist die Treppe runtergefallen und erbricht"). A fall alone is no emergency keyword.
_FALL = (r"(?:(?<!ab)gestürzt|gstürzt|\bstürzt|\bsturz\b|(?:runter|herunter|hinunter|hinab|herab|hin|um|raus|heraus)gefallen|"
         r"\bvo[mn]\b.{0,25}\bgefallen|(?:abe|abä|ab|um|hi|ane|use)gfalle|\b(?:abe|abä|aabe|um|ane|use|ine)?gheit\b|"
         r"\bfell\b|fallen (?:down|off|over)|tombée?\b|chuté|chute\b|cadut[oa])")
_FALL_SIGN = (r"(?:erbricht|erbrechen|erbroche|übergibt sich|übergit sich|[ck]h?otzt|bewusstlos|ohnmächtig|"
              r"blutet|bluetet|blüetet|vomit|throw(?:s|ing) up|vomi[st]\b|saigne|bleeding|sanguina)")
EMERG_PATTERNS.append(rf"{_FALL}.{{0,80}}{_FALL_SIGN}|{_FALL_SIGN}.{{0,80}}{_FALL}")
# Words of despair that are also said about bills ("so viele Rechnungen, ich weiss nicht mehr weiter"): they count
# only when the caller is not talking about money.
_SOFT = re.compile(r"mag (eifach )?nümm|nümme wiiter|weiss nid wie wiiter|weiss nicht mehr weiter|will nümm|\ben finir\b|"
                   r"non ce la faccio più|can'?t go on|keinen ausweg|kei uswäg|(halte|halt) (das|es) nicht mehr aus|"
                   r"\b(kann|mag|cha|will|wott) (einfach |eifach |wirklich )?(nicht mehr|nümm|nümme)\b(?!\s+\w+(en|e)\b)|alles (ist )?sinnlos|"
                   r"keinen sinn mehr|ke sinn meh|\bzur last\b|nur (noch )?eine last\b|\bgebe (einfach )?auf\b|\bgib uf\b|"
                   r"\ba burden\b|plus (aucun|de) sens|un fardeau|non ha più senso|sono (solo )?un peso|"
                   r"alles (ist |wird )?(mir )?zu viel|n'en peux plus|aucune issue|à bout\b|non ne posso più|nessuna via d'uscita|"
                   r"can'?t take (it|this) any ?more|no way out|at the end of my rope", re.I)
# after a crisis in this call: the caller asks for someone to talk to
_TALK = re.compile(r"(jemand\w*|öpper|wem) .{0,20}(reden|sprechen|rede|schwätze)|zum reden|parler à quelqu'un|à qui parler|"
                   r"someone to talk|talk to (someone|somebody)|parlare con qualcuno|con chi parlare|qualcuno .{0,20}parlare|"
                   r"quelqu'un .{0,20}parler", re.I)
_ABOUT_MONEY = re.compile(r"r[eä]chn|prämie|franchise|selbstbehalt|kost|kasse|versicher|zahle|bezahl|geld|formular|facture|prime|"
                          r"assurance|payer|quote-part|coût|\bbill|premium|insurance|\bpay|deductible|\bcost|fattur|premio|assicura|"
                          r"pagar|franchigia|aliquota", re.I)
# "The voice speaks unclearly": the caller means Cassie, not a person.
_VOICE = re.compile(r"\b(stimme|voice|voix|voce|cassie|bot|assistentin|audio|ton|lautsprecher|sprachausgabe)\b", re.I)
_EMERG = [re.compile(p, re.I) for p in EMERG_PATTERNS]
_CRISIS = {rx for rx in _EMERG if re.search(r"suizid|suicid|kill myself|farla finita", rx.pattern)}  # always counts
_HEART_RX = {rx for rx in _EMERG if rx.pattern in _HEART_PATTERNS}
_FALL_RX = next(rx for rx in _EMERG if rx.pattern.startswith(_FALL))
_STOPPED_RX = next(rx for rx in _EMERG if rx.pattern == _STOPPED)
_SIGN_RX = re.compile(_FALL_SIGN, re.I)
# "ist gestürzt und hat nicht erbrochen", "fell but is not bleeding", "il est tombé mais ne vomit pas"
_DENIED = re.compile(r"(?:\b(?:nicht|nid|nöd|nie|kein\w*|ohne|not|never|no|without|ne|pas|sans|non|senza)\b|n't)\W+(?:\w+\W+){0,2}$", re.I)
_DENIED_AFTER = re.compile(r"\W+(?:nicht|nid|nöd|nümm\w*|pas|plus)\b", re.I)
# "connect me to a person"
_PERSON = re.compile(
    r"mit (einem|einer|em|ere)? ?(echten |richtigen )?(mensch\w*|person|mitarbeiter\w*|berater\w*|jemand\w*|agent\w*) (\w+ ){0,4}?(sprechen|reden|verbinden|verbunden)|"
    r"(mensch\w*|person|jemand\w*|mitarbeiter\w*|berater\w*),? mit (der|dem) (ich|man|i) (\w+ ){0,2}?(reden|sprechen)|"
    r"(will|möchte|wott|brauche|hätte gern\w*) (bitte |jetzt |lieber )*(einen|eine|en) (echten |richtigen )?(mensch\w*|berater\w*|mitarbeiter\w*|person)\b|"
    r"persönlich (mit \w+ )?(sprechen|reden)|"
    r"(echte[nr]?|richtige[nr]?) (mensch|person)|verbinden sie mich|(mitarbeiter\w*|berater\w*|kundendienst|kundenservice|kundenberatung) "
    r"(sprechen|verbinden|bitte|haben)|"
    r"(speak|talk) (to|with) (a |an )?(real |actual |live )?(human|person|agent|representative|advisor|someone|somebody)|real person|"
    r"human being|parler (à|avec) (un|une) (vrai\w* )?(conseill\w+|personne|humain|collaborat\w+)|parler à quelqu'un de la css|"
    r"parlare con (un|una) (vero |vera )?(operator\w+|persona|consulente|collaborat\w+)", re.I)
_NEEDS_PERSON = {rx for rx in _EMERG if rx.pattern.startswith(_WHO) or rx.pattern in (r"ne réagit (plus|pas)", r"non reagisce")}

# The sign is told about a bill or as long past: an insurance question ("Was kostet eine Rechnung für Brustschmerzen?",
# "Er hatte vor zwei Jahren einen Schlaganfall, was zahlt die Kasse?"). Only the clause the sign ends in counts, so that
# "I was at the doctor's last week, and now my chest hurts" stays an emergency. The past needs a stated time distance:
# "I think my husband had a stroke" stays one, and so does what is still going on ("seit letzter Woche").
# After demo-one/backend/replies.py.
_CLAUSE = re.compile(r"[.!?;:,]|\b(?:und|aber|weil|wenn|als|während|obwohl|dabei|jetzt|nun|plötzlich|et|mais|quand|alors que"
                     r"|bien que|maintenant|parce|e|ma|quando|mentre|sebbene|adesso|perché|and|but|because|when|while|although"
                     r"|though|now|suddenly)\b", re.I)
_SENTENCE_PART = re.compile(r"[.!?;:,]|\b(?:und|aber|weil|wenn|als|während|et|mais|parce|quand|e|ma|perché|quando|and|but"
                            r"|because|when|while)\b", re.I)
_THING = re.compile(r"(?:\b(?:die|der|das|d|s|the|my|mein\w*|le|la|il|lo|mon|ma|notre|cette?|une?|mi[ao]|una|quest[ao])\s+|\bl')"
                    r"(?:\w+\s+)?(?:website|webseite|seite|site|app|appli|application|applicazione|server|system|système|sistema"
                    r"|computer|ordinateur|laptop|handy|natel|telefon|téléphone|telefono|phone|bildschirm|écran|schermo|screen"
                    r"|internet|portal|portail|portale|login|programm|software|markt|börse|verbindung|page|pagina|connection"
                    r"|connexion|connessione|sito)\b", re.I)
# The sign is what a bill is for ("Rechnung für Brustschmerzen", "bill I got for chest pain"). A bill that is only named
# first does not take the emergency away ("my hospital bill arrived my husband is not breathing").
_BILL_ABOUT = re.compile(r"(?:r[eä]chnung|r[eä]chnig|facture|décompte|fattura|\bbill|invoice)\w*\s+(?:\w+\s+){0,2}?"
                         r"(?:für|fürs|wegen|betreffend|for|about|regarding|pour|concernant|per|riguardo)\b(?!\s*\d)", re.I)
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

_BACKCHANNEL = re.compile(r"^(?:(?:mhm+|hm+|mm+|a+h?a+(?:-a+)?|ah+|oh+|ok|okay|(?:ja)+|jo+|jä|so so|soso|eben|genau|gut|guet|klar|verstehe|verstande|stimmt|richtig|aha so|"
                          r"oui|ouais|ouai|mouais|d'accord|d' accord|voilà|bien|très bien|je vois|ah bon|c'est ça|exactement|entendu|compris|parfait|si|sì|certo|va bene|capito|yes|yeah|yep|right|i see|sure|got it|uh-?huh)[\s.,!]*)+$", re.I)


_NEGATED = re.compile(r"\b(?:no|not|never|without|kein\w*|keis?|kei|kä|nicht|nid|nöd|nie|ohne|pas de|pas d'|aucune?|sans|"
                      r"nessun\w*|senza)\s+(?:\w+\s+)?$", re.I)


def crisis(text: str, before: bool = False) -> bool:
    """Thoughts of suicide: the reply names someone to talk to (143) before 144. Said directly, or as despair that is
    not about money. `before`: this call had such a turn already, so asking for someone to talk to counts too."""
    t = text.lower().replace("’", "'")
    return (any(rx.search(t) for rx in _CRISIS) or (bool(_SOFT.search(t)) and not _ABOUT_MONEY.search(t))
            or (before and bool(_TALK.search(t))))


def despair(text: str) -> bool:
    """Words of despair in a question about money: the question is answered, and the 143 line is named once."""
    return bool(_SOFT.search(text.lower().replace("’", "'")))


# "muss ich zuerst mit einer Beraterin sprechen?": a question about a rule of the model, not a wish
_OBLIGED = re.compile(r"\b(muss|müssen|mues|müend|müssten?) (ich|i|man|wir|mir|mein\w*|unser\w*)\b|\b(do|does|would) (i|we|he|she) "
                      r"(have|need) to\b|\b(dois-je|faut-il|doit-on|devons-nous)\b|est-ce que (je dois|nous devons)|"
                      r"\b(devo|bisogna|dobbiamo)\b", re.I)
# "wie erreiche ich die CSS?", "haben Sie eine Telefonnummer?": the number is the whole answer
_CONTACT = re.compile(
    r"(?<!meine )(?<!meiner )(?<!my )(?<!mon )(?<!mio )(?<!ma )\b(telefon-?nummer|phone number|numéro de téléphone|numero di telefono)|"
    r"wie (erreiche?|kontaktiere?) (ich|i|man) (die css|sie|euch|jemand\w*|den kundendienst|die kundenberatung)|\bhotline\b|"
    r"öffnungszeit|(sie|css|ihr|jemand\w*|kundendienst|kundenservice|kundenberatung|beratung) (\w+ ){0,3}?(erreichbar|offen|geöffnet)\b|(rufen|ruft|rufe) (sie |ihr )?(mich )?(bitte )?zurück|"
    r"zurückrufen|\brückruf|call (me )?back|opening hours|how (can|do) i (reach|contact|call) (css|you|someone|somebody)|"
    r"heures d'ouverture|me rappeler|comment (puis-je )?(joindre|contacter)|orari di apertura|richiamar|come (posso )?contatt", re.I)
# what to do about an ailment: never an insurance question
_ADVICE = re.compile(
    r"was (soll|söll|sött|kann|cha) (ich|i) (\w+ ){0,3}?(nehmen|einnehmen|tun|machen|mache)\b|"
    r"(soll|söll|sött|sollte|muss|mues) (ich|i|er|sie|mein\w* \w+) (\w+ ){0,3}?(zum|zur|ins|in die|in den) (arzt|ärztin|doktor|notfall|spital|"
    r"krankenhaus|apotheke)|ist das (schlimm|gefährlich|normal|ernst)|muss ich mir sorgen|was hilft (gegen|bei)|"
    r"what should i (take|do)|should (i|he|she) (see|go to) (a|the) (doctor|hospital|er|pharmacy)|is (it|that|this) (serious|dangerous|normal)|"
    r"que dois-je (prendre|faire)|(dois-je|faut-il) (aller|consulter)|est-ce (grave|dangereux|normal)|"
    r"cosa devo (prendere|fare)|devo andare (dal|al|in)|è (grave|pericoloso|normale)", re.I)


def wants_person(text: str) -> bool:
    t = text.lower().replace("’", "'")
    return bool(_PERSON.search(t)) and not _OBLIGED.search(t)


def wants_contact(text: str) -> bool:
    """The caller asks how to reach CSS: the phone number, opening hours, a call back."""
    return bool(_CONTACT.search(text.lower().replace("’", "'")))


def advice_question(text: str) -> bool:
    return bool(_ADVICE.search(text.lower().replace("’", "'")))


_REPEAT = re.compile(r"wiederhol|noch ?(ein)?mal|nomol|wie bitte|répét|encore une fois|repeat|say that again|once more|pardon|"
                     r"ripet|un'altra volta|come scusi", re.I)


def asks_again(text: str) -> bool:
    """ "Können Sie das wiederholen?", "wie bitte?": the caller wants to hear the answer once more."""
    return len(text.split()) <= 10 and bool(_REPEAT.search(text)) and not health_cue(text)


def meta(text: str) -> bool:
    """A short request about how Cassie speaks (again, slower, simpler, shorter, another language) or for a person:
    not a question about anyone's health, so css_guard is not asked about it."""
    return (len(text.split()) <= 10 and bool(_REPEAT.search(text) or cues(text) or asked_lang(text) or wants_person(text))
            and not health_cue(text))  # "ja oder nein, ist das gefährlich?" is a question, however short


# ------------------------------------------------------------------ replies to Cassie's follow-up question, and the end
# Each list matches the whole utterance only: "ja, aber wie ist das im Spital?" is a question, not a yes.

_YES = (r"ja+|jo+|jä|jawohl|doch|gern\w*|g[äe]rn|sehr gern\w*|bitte|ok|okay|klar|sicher|natürlich|unbedingt|auf jeden fall|"
        r"warum nicht|das wäre (?:gut|super|toll|nett|schön|hilfreich|praktisch)|mach(?:en)? (?:sie )?(?:das|mal)|machen wir(?: das)?|"
        r"zeigen sie(?: mir)?(?: das)?|rechnen sie(?: mir)?(?: das)?(?: aus)?|"
        r"oui|ouais|volontiers|avec plaisir|d'accord|s'il vous pla[îi]t|bien sûr|"
        r"s[ìi]|volentieri|certo|va bene|per favore|yes|yeah|yep|sure|please(?: do)?|go ahead|of course")
_YES_FILL = r"gut|guet|super|toll|genau|gerne doch|das (?:ja|schon)|mal|dann|bitte schön|danke|merci|thanks|thank you|grazie|bien|bene|good|great"
_AFFIRM = re.compile(rf"^(?:(?:{_YES}|{_YES_FILL})[\s.,!]*)+$", re.I)
_AFFIRM_CORE = re.compile(rf"\b(?:{_YES})\b", re.I)
_NO = (r"nein|nei|nee|nö|ne|no|non|nope|nicht n[öo]tig|brauch\w* ich nicht|muss nicht sein|lieber nicht|im moment nicht|"
       r"jetzt nicht|kein bedarf|das reicht(?: mir)?(?: schon)?|das genügt(?: mir)?|schon gut|passt(?: so| schon)?|"
       r"pas besoin|ça va|c'est bon|non serve|va bene così|not now|no need|i'm good")
_NO_FILL = r"danke|merci|vielen dank|thanks|thank you|grazie|ok|okay|gut|guet|das|so|schon|mal"
_DECLINE = re.compile(rf"^(?:(?:{_NO}|{_NO_FILL})[\s.,!]*)+$", re.I)
_DECLINE_CORE = re.compile(rf"\b(?:{_NO})(?!\w)", re.I)
_BYE = (r"tsch[üu]ss\w*|ade|adieu|uf wiederluege|auf wieder(?:hören|sehen|luege)|wiederhören|wiedersehen|"
        r"(?:einen )?schönen (?:tag|abend|nachmittag)(?: noch)?|bis bald|bye(?: bye)?|goodbye|au revoir|bonne journée|arrivederci|"
        r"ciao|buona giornata|have a (?:nice|good) day")
_THANK = (r"(?:vielen|besten|herzlichen) dank|danke(?: (?:schön|sehr|vielmals?|ihnen|dir))?|dankeschön|merci(?: (?:vielmals?|viel mal|"
          r"beaucoup|bien))?|thank you(?: very much| so much)?|thanks(?: a lot)?|grazie(?: mille)?")
_THATS_ALL = (r"das (?:war|wär)(?:'?s| es| alles| schon alles)(?: schon)?|das ist alles|mehr (?:brauche|will|möchte) ich nicht(?: wissen)?|"
              r"(?:ich habe )?keine (?:weiteren? )?fragen(?: mehr)?|c'est tout|ce sera tout|è tutto|that'?s (?:all|it)|that is all|"
              r"nothing else|no more questions")
_END_FILL = (r"ok|okay|gut|guet|super|toll|perfekt|prima|alles klar|ja|jo|nein|nee|nö|no|non|so|dann|für (?:die|ihre) (?:hilfe|auskunft|"
             r"erklärung|antwort)|für alles|bien|parfait|great|perfect|fine|va bene|bene|das hilft(?: mir)?(?: weiter)?|"
             r"das hat (?:mir )?geholfen|jetzt (?:ist|isch) (?:es|alles) klar|verstanden|das reicht(?: mir)?(?: schon)?")
_CLOSING = re.compile(rf"^(?:(?:{_BYE}|{_THANK}|{_THATS_ALL}|{_END_FILL})[\s.,!]*)+$", re.I)
_CLOSING_END = re.compile(rf"\b(?:{_BYE}|{_THATS_ALL})(?!\w)", re.I)
_CLOSING_THANK = re.compile(rf"\b(?:{_THANK})(?!\w)", re.I)


def _whole(text: str) -> str:
    return text.strip().lower().replace("’", "'").replace("`", "'")


def affirms(text: str) -> bool:
    """ "ja gern", "okay, machen Sie das": a yes to the question Cassie just asked, and nothing else."""
    t = _whole(text)
    return len(t.split()) <= 7 and bool(_AFFIRM.match(t)) and bool(_AFFIRM_CORE.search(t)) and not _DECLINE_CORE.search(t)


def declines(text: str) -> bool:
    """ "nein danke", "nicht nötig": a no to the question Cassie just asked, and nothing else."""
    t = _whole(text)
    return len(t.split()) <= 7 and bool(_DECLINE.match(t)) and bool(_DECLINE_CORE.search(t))


def closing(text: str) -> str:
    """The caller ends the call or only says thank you: "goodbye" ("danke, das wars", "tschüss"), "thanks"
    ("vielen Dank") or "". "Danke, aber wie ist das im Spital?" is a question."""
    t = _whole(text)
    if len(t.split()) > 10 or not _CLOSING.match(t):
        return ""
    return "goodbye" if _CLOSING_END.search(t) else "thanks" if _CLOSING_THANK.search(t) else ""


# "vor dem Computer", "in front of the computer": after a preposition the thing is a place, not the subject
_PLACE = re.compile(r"\b(?:vor|an|auf|uf|bei|bi|neben|näbe|hinter|in|i|mit|von|vo|zu|at|on|by|near|of|beside|behind|with|devant|sur)\s+$", re.I)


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


# "und ich ...", "and my husband ...": a new statement, unless an "if" opened the sentence ("wenn ich im Spital bin
# und ich einen Herzinfarkt habe, was zahle ich?")
_HEART_AND = re.compile(r"\b(?:und|and|et|e)\s+(?=(?:ich|i|er|sie|mein\w*|mis|mini|my|he|she|je|il|elle|mon|ma)\b|i'm\b|j')", re.I)
_HEART_COND = re.compile(r"\bwenn\b|\bwänn\b|\bfalls\b|\bif\b|\bsi (?:je|j'|il|elle|on|mon|ma|mes|un|une|quelqu)|\bim fall\b|"
                         r"\bin case\b|\ben cas d|\bbei eine[mr]\b|\bbi (?:eme|emne|eim|ere|enere)\b", re.I)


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
    ands = [c.end() for c in _HEART_AND.finditer(text, 0, _heart_word(m))]
    if ands and not _HEART_COND.search(text, 0, ands[-1]):
        turn = max(turn, ands[-1])  # "ich schaue meine Rechnung an und ich habe einen Herzinfarkt": a new statement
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
    """A word for "collapsed" or "does not react" that is about a person (`_collapse_of_a_person`) and said of now (`_now`)."""
    return any(_collapse_of_a_person(text, m.start(), m.end(), rx is NOT_REACTING) and _now(text, m.start(), m.end())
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


def _now(t: str, start: int, end: int) -> bool:
    """The sign at t[start:end] is said of a person now: not denied, not about Cassie's voice, not what a bill is for
    and not long past (see _BILL_ABOUT and _PAST above)."""
    c0 = max([c.end() for c in _CLAUSE.finditer(t, 0, start)], default=0)  # not an "und" inside the sign
    stop = _CLAUSE.search(t, end)
    clause, before = t[c0:stop.start() if stop else len(t)], t[c0:start]
    if _VOICE.search(before) or _NEGATED.search(before):  # "I had no chest pain", "ich habe keine Brustschmerzen"
        return False
    # a bill for the sign, named just before it, makes it the bill's subject ("eine Rechnung für Brustschmerzen");
    # a bill asked about after it does not ("I can't breathe, what will my hospital bill be")
    about = [b.end() for b in _BILL_ABOUT.finditer(before)]
    billed = bool(about) and len(before) - about[-1] <= 30
    return (not billed and not _PAST.search(clause)) or bool(_RECENT.search(clause) and not _BILL_FOR.search(clause))


def emergency(text: str) -> bool:
    t = re.sub(r"\b(ca|evtl|ev)\.", r"\1", text.lower().replace("’", "'"))  # "vor ca. zwei Jahren" is one clause
    for rx in _EMERG:
        for m in rx.finditer(t):
            if rx in _CRISIS:
                return True
            # "... e Herzinfarkt gha, was choschtet das"; "I am not having a heart attack now"
            if rx in _HEART_RX and (not _heart_now(t, m) or _heart_negated(t, m)):
                continue
            if rx is _FALL_RX and all(_DENIED.search(t[:s.start()]) or _DENIED_AFTER.match(t, s.end())
                                      for s in _SIGN_RX.finditer(t, m.start(), m.end())):
                continue  # a fall, and the sign is said not to be there
            if rx is _STOPPED_RX and _APNOEA.search(t):
                continue
            if rx in _NEEDS_PERSON:  # "l'application ne réagit plus": a thing is what does not react
                p0 = max([c.end() for c in _SENTENCE_PART.finditer(t, 0, m.end() - 1)], default=0)
                if _THING.search(t[p0:m.end()]):  # the thing before the sign: not "in front of the computer"
                    continue
            if _now(t, m.start(), m.end()):
                return True
    return heart_attack(t) or collapsed(t) or (bool(_SOFT.search(t)) and not _ABOUT_MONEY.search(t))


# What makes a question about costs also one about health: an ailment, a condition or a treatment. The mere doctor,
# hospital or bill does not ("wann kommt die Arztrechnung?").
_HEALTH_CUE = re.compile(
    r"schmerz|\bweh\b|wehtu|\bkrank\b|krankheit|erkrank|symptom|fieber|husten|grippe|erkält|verletz|gebrochen|\bblut|entzünd|"
    r"infekt|allerg|ausschlag|schwindel|übelkeit|erbrech|durchfall|schwanger|diagnos|untersuch|röntgen|\bmri\b|\bmrt\b|"
    r"ultraschall|operier|operation|therap|physio|psych|depress|medikament|tablette|antibio|impf|spritze|krebs|tumor|diabet|"
    r"asthma|migräne|geht es (mir )?(nicht gut|schlecht)|unwohl|"
    r"douleur|\bmal (à|au|aux|de|d')|\bmalade\b|symptôme|fièvre|\btoux\b|rhume|\bbless|cassé|\bsang\b|saign|infect|vertige|"
    r"nausée|vomi|enceinte|grossesse|radiograph|\birm\b|échograph|\bopér|thérap|\bkiné|dépress|médicament|comprimé|vaccin|"
    r"cancer|tumeur|diabète|asthme|migraine|me sens (mal|pas bien)|"
    r"\bdolor|\bmale (a|al|alla|di)\b|mal di|\bmalat[oa]\b|sintom|febbre|\btosse\b|influenza|raffreddore|\bferit|\brotto\b|"
    r"sangu|infezion|vertigin|nausea|incinta|gravidanza|risonanza|ecograf|operazion|terap|fisio|psic|farmac|pastigli|cancro|"
    r"\basma\b|emicrania|mi sento (male|poco bene)|"
    r"\bpain|\bhurts?\b|\bach(e|es|ing)\b|\bsick\b|\bill\b|illness|fever|cough|\bflu\b|injur|\bbroken\b|blood|bleed|\brash\b|"
    r"dizz|pregnan|x-?ray|ultrasound|surgery|medication|medicine|\bpills?\b|feel(ing)? (sick|unwell|bad)", re.I)


def health_cue(text: str) -> bool:
    return bool(_HEALTH_CUE.search(text.lower().replace("’", "'")))


def backchannel(text: str) -> bool:
    """ "mhm", "ja genau", "ok": the caller is listening, not taking the turn."""
    t = text.strip().replace("’", "'").replace("`", "'")
    return bool(t) and len(t.split()) <= 4 and bool(_BACKCHANNEL.match(t))


# ------------------------------------------------------------------ language

_STOP = {
    "de": set("der die das und ist nicht ich sie ein eine zu mit für auf den dem von wie was wenn auch noch nur oder aber "
              "wird sind haben habe kann muss bei im zum zur dass sich es ihre ihrer ihnen bezahlen zahlen rechnung "
              "isch nöd nid und de e i vo uf mini mi han hani cha chan mues wie viel wieviel gäll öppis in hallo danke bitte "
              "franken meine mein krankenkasse prämie grüezi frage".split()),
    "fr": set("le la les des et est pas je vous un une de du pour sur avec que qui ne en au aux dans ce cette ces mon ma "
              "mes votre vos il elle on sont ai avez payer facture combien quelle quel est-ce comment plus ou mais bonjour merci "
              "prime assurance francs quote".split()),
    "en": set("the and is not you your a an of to for with on in that this it are have has can must do does how much what "
              "which when also only or but will be my i me pay bill deductible if there hello please thanks insurance premium".split()),
    "it": set("il lo la gli le e è non io lei un una di da per su con che chi in nel questo questa mio mia sono ho ha "
              "pagare fattura quanto quale come più o ma franchigia buongiorno grazie assicurazione premio devo posso "
              "costa franchi mi i si ci ti della dei delle degli costi".split()),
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


# "Können Sie Italienisch sprechen?": the caller names the language. It then stays until another one is asked for.
_ASK_LANG = {
    "it": r"\b(auf|in|uf) italienisch|italienisch (sprechen|reden|bitte)|in italiano|parl\w+ italiano|italiano per favore|speak italian|in italian",
    "fr": r"\b(auf|in|uf) französisch|französisch (sprechen|reden|bitte)|en français|parl\w+(-vous)? français|français s'il|speak french|in french",
    "en": r"\b(auf|in|uf) englisch|englisch (sprechen|reden|bitte)|in english|speak english|english please|en anglais|in inglese",
    "de": r"\b(auf|in|uf) deutsch|deutsch (sprechen|reden|bitte)|in german|speak german|en allemand|in tedesco",
}
_NOT_THAT = re.compile(r"(n't|not|kein|keis|nicht|nöd|nid|pas|non)\W+(?:\w+\W+){0,2}$", re.I)
# "ist die Rechnung auf Deutsch?", "la facture en allemand": the language of a paper, not a request to speak it
_PAPER = re.compile(r"(rechnung|rächnig|brief|schreiben|dokument\w*|unterlagen|formular\w*|police|vertrag|abrechnung|facture|"
                    r"lettre|courrier|document\w*|formulaire|décompte|contrat|bill|invoice|letter|form|statement|contract|"
                    r"policy|fattura|lettera|modulo|conteggio|contratto|polizza)\W+(?:\w+\W+){0,2}$", re.I)
_BARE = re.compile(r"(auf|in|uf|en) \w+$")


def asked_lang(text: str) -> str | None:
    """The language the caller asks Cassie to speak, if they name one."""
    t = text.lower().replace("’", "'")
    hits = [(m.start(), k) for k, rx in _ASK_LANG.items() for m in re.finditer(rx, t)
            if not _NOT_THAT.search(t[:m.start()]) and not (_BARE.match(m.group(0)) and _PAPER.search(t[:m.start()]))]
    return max(hits)[1] if hits else None


def guess_lang(text: str) -> str | None:
    """Language by function words. None when the text is too short or unclear to tell."""
    scores = lang_scores(text)
    best = max(scores, key=lambda k: scores[k])
    rest = sorted(scores.values(), reverse=True)
    if scores[best] < 2 or rest[0] == rest[1]:
        return None
    return best


# "Which Franchise should I take?": the one question that gets the prepared reply without Apertus, because a personal
# recommendation is never allowed and Apertus added advice after the fixed text in the card evaluation.
_RECOMMEND = re.compile(
    r"welche franchise (soll|sött|würde|passt|ist (die |am )?(beste|günstigste|richtige))|was (würden|würdet) sie (mir )?(raten|nehmen|wählen)|"
    r"(höhere|tiefere|niedrigere|welche)[^.?!]{0,40}franchise[^.?!]{0,25}(nehmen|wählen|soll ich|lohnt)|lohnt (es )?sich[^.?!]{0,40}franchise|"
    r"(soll|sött|sollte) (ich|i)[^.?!]{0,40}franchise[^.?!]{0,25}(wechseln|ändern|erhöhen|senken|nehmen|wählen)|"
    r"welche[sn]? (krankenkasse|versicherung|kasse|modell)[^.?!]{0,30}(soll|beste|empfehl|günstigste)|empfehlen sie|empfiehlst du|"
    r"quelle franchise (dois|devrais|choisir|prendre|me)|vaut-il mieux[^.?!]{0,40}franchise|vous (me )?(recommandez|conseillez)|"
    r"which deductible (should|is best|would you)|should i (choose|take|pick|raise|lower)[^.?!]{0,30}deductible|"
    r"is it worth[^.?!]{0,30}deductible|what would you (choose|advise|suggest|recommend)|"
    r"quale franchigia (devo|dovrei|scegliere|mi)|mi consiglia", re.I)


_INSURANCE = re.compile(r"franchise|franchigia|deductible|modell|mod[èe]le|\bmodel\b|kasse|versicher|assur|insur|assicura|hausarzt|"
                        r"\bhmo\b|telmed|multimed|prämie|\bprime|premium|premio", re.I)
_AILMENT = re.compile(r"\b(gegen|contre|against|contro)\b|schmerz|weh\b|douleur|pain|dolor|medikament|tablette", re.I)


def recommendation(text: str, context: str = "") -> bool:
    """`context`: the caller's question before, for a bare "und was würden Sie nehmen?"."""
    if not _RECOMMEND.search(text) or _AILMENT.search(text):
        return False  # "was empfehlen Sie gegen Kopfschmerzen" is no insurance question
    return bool(_INSURANCE.search(text) or _INSURANCE.search(context))


_COMPARE = re.compile(r"tabelle|übersicht|überblick|alle (stufen|franchisen|franchise-?stufen)|nebeneinander|vergleichen|tableau|"
                      r"comparer|\btable\b|overview|side by side|all (the )?(levels|deductibles)|tabella|confrontare", re.I)


def compare_request(text: str) -> bool:
    """ "Zeigen Sie mir alle Franchise-Stufen in einer Tabelle": the picture of every level, built by code."""
    return bool(_COMPARE.search(text)) and bool(re.search(r"franchise|stufen|franchigi|deductible|levels", text, re.I))


# How the caller wants things explained. Preferences only: never a statement about the person.
CUES = {
    "simple": (re.compile(
        r"einfacher|eifacher|einfach erklär|in einfachen worten|langsam|zu (kompliziert|schnell|schwierig)|komm\w* (da )?nicht (mit|draus)|"
        r"chume? n[öi]d drus|versteh\w* (das |es |ich |sie |ich das |das immer noch |immer noch )?(nicht|nöd|nid|nichts|nur bahnhof)|"
        r"nicht verstanden|n[öi]d verstande|verstah\w*.{0,10}n[öi]d|kapier\w* (das |es )?(nicht|nöd|nid)|"
        r"plus simple|simplement|plus lentement|trop (compliqué|vite)|pas compris|comprends pas|"
        r"simpler|slow(er| down)|too (complicated|fast)|don'?t (understand|get it)|didn'?t understand|in plain|"
        r"più (semplice|lentamente|piano)|non (capisco|ho capito)|troppo (complicato|veloce)", re.I), True),
    "short": (re.compile(
        r"kürzer|kurz (und bündig|bitte|gesagt|fassen)|kurzfassung|nur (das|die|den|eine) (resultat|zahl|ergebnis|betrag|antwort)|"
        r"einfach (nur )?(die|eine) zahl|ja oder nein|nicht so (lang|viel|ausführlich)|zu (lang|ausführlich|viel text|viel auf einmal)|"
        r"ohne (erklärung|details)|(zum|auf den) punkt|fass\w* (dich|sich|es) kurz|plus court|en bref|\bbref\b|"
        r"juste (le|un) (chiffre|montant|résultat)|oui ou non|trop long|shorter|keep it short|briefly|in short|"
        r"just (the|a|one) (number|result|amount|figure)|yes or no|too long|to the point|più breve|in breve|"
        r"solo (il|la|un) (numero|cifra|risultato)|sì o no|troppo lungo", re.I), True),
    "long": (re.compile(r"ausführlicher|genauer|mehr details?|plus (de détails|en détail)|more detail|più dettagli", re.I), True),
    "examples": (re.compile(
        r"(ein|einem|einen|als|konkretes?|mit)\s+(zahlen)?beispiel|beispiel (bitte|geben|machen|zeigen|nennen)|rechenbeispiel|"
        r"un exemple|exemple concret|an example|example please|give me an example|un esempio", re.I), True),
    "visuals": (re.compile(
        r"zeigen sie|zeig\w* (mir|es|das)|(können|chönd|könnten) sie .{0,25}(zeigen|aufzeichnen|darstellen)|grafik|bildlich|\bbild\b|"
        r"tabelle|auf dem bildschirm|aufzeichnen|visuell|montrez|me montrer|graphique|tableau|schéma|show me|picture|chart|\btable\b|"
        r"diagram|visual|mi (può )?mostr\w+|grafico|tabella", re.I), True),
}


def cues(text: str) -> dict[str, bool]:
    """Preference changes the caller asked for in this utterance."""
    out = {k: v for k, (rx, v) in CUES.items() if rx.search(text)}
    if out.pop("long", False):
        out["short"] = False
    return out


def scan(text: str) -> set[str]:
    """Flags the voice layer uses to pick its filler."""
    return {"emergency"} if emergency(text) else set()
