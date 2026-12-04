"""Speaks a finished calculation in fixed sentences: the large model recomputed correct results wrongly.
Also reads from the customer's own words what the planner model leaves out about the year so far. Rules only, no model."""
import re

_COPAY = r"(?:selbstbehalt|quote-part|aliquota|co-?pay)"
_FRANCHISE = r"(?:franchise|franchigia|deductible)"
_CHF = r"(?:franken|chf|francs?|franchi|swiss francs)"
_ALREADY = r"(?:schon|bereits|bisher|déjà|già|finora|already|so far)"
# "schon 695 Franken Selbstbehalt", "già 100 franchi di aliquota percentuale", "320 francs of co-payment already"
COPAY_PAID = re.compile(rf"{_ALREADY}[^.,?!\d]{{0,40}}(\d+(?:[.,]\d\d?)?)\s*{_CHF}?\s*(?:(?:an|als|de|di|of|in|as)\s+)?(?:(?:my|the|ma|la)\s+)?{_COPAY}"
                        rf"|(\d+(?:[.,]\d\d?)?)\s*{_CHF}?\s*(?:(?:an|als|de|di|of|in|as)\s+)?{_COPAY}\w*(?:\s\w+)?\s{_ALREADY}\b", re.I)


def _full(what: str, between: str) -> re.Pattern:
    return re.compile(
        rf"{what}(?:\s(?:(?:ist|est|è|is|von|de|di|of)\s)*\d[\d.,'’ ]*{_CHF}?)?{between}{{0,40}}?"
        r"\b(?:aufgebraucht|ausgeschöpft|erreicht|verbraucht|(?:voll|ganz) bezahlt|schon (?:durch|voll)|atteinte?|épuisée?|utilisée?|"
        r"raggiunta|esaurita|consumata|used up|reached|exhausted|met)\b"
        rf"|\b(?:atteint|épuisé|raggiunto|esaurito|used up|reached|exhausted|met)\s(?:\w+\s){{1,5}}{what}", re.I)


USED_UP = _full(_FRANCHISE, r"\D")
COPAY_FULL = _full(_COPAY, rf"(?:(?!{_FRANCHISE})\D)")
# not certain or only a part: "ich weiss nicht, ob ...", "fast erreicht", "ist meine Franchise erreicht?"
OPEN = re.compile(
    r"^\W*(?:ist|habe ich|est|ai-je|è|is|has|have|did)\b|n't\b|\b(?:wie ?viel|combien|quanto|how much) (?:von|de|della|of)\b"
    r"|\b(?:nicht|ob|keine (?:ahnung|franchise)|teil\w*|hälfte|halb|fast|beinahe|bald|knapp|etwas|wann|sobald|bis|wird|würde|wäre|"
    r"pas|presque|moitié|partie\w*|quand|sera|non|quasi|metà|parte|parzial\w*|quando|sarà|"
    r"not|whether|almost|nearly|half|(?<!quote-)part|partly|partially|when|once|until|will)\b", re.I)
NOTHING_YET = re.compile(
    r"\bnoch (?:gar |überhaupt )?(?:nichts[^.,?!]{0,30}(?:bezahlt|verbraucht|gebraucht|angerechnet|ausgegeben)|keine[n ][^.,?!]{0,20}(?:kosten|rechnung))"
    r"|\b(?:bisher|bis jetzt) (?:\w+ )?nichts (?:bezahlt|gebraucht|verbraucht)"
    r"|\bencore rien\b|\bencore eu (?:de|aucun) frais|\baucuns? frais\b"
    r"|\bnon [^.,?!]{0,30}(?:niente|nulla|nessuna spesa|nessun costo|spese mediche)"
    r"|(?:n't|\bnot)\b[^.,?!]{0,30}\b(?:anything|any (?:\w+ )?(?:costs|bills|expenses))|\bno (?:\w+ )?(?:costs|bills|expenses)\b|\bnothing (?:\w+ )?(?:used|paid|spent)", re.I)
NO_COPAY_YET = re.compile(r"\bnoch keinen selbstbehalt\b|\bencore (?:payé )?(?:de|aucune) quote-part\b", re.I)
NO_FRANCHISE = re.compile(r"\b0\b|\bnull\b|\bz[eé]ro\b|(?:keine|ohne|sans|pas de|senza|no|without a) (?:franchise|franchigia|deductible)", re.I)


def year_so_far(plan: dict, turns: list[str]) -> dict:
    """The plan, corrected by what the customer said about the year so far (turns: all they said, the current turn last).
    franchise_used / copay_used: None = not said, 0 = said that nothing is used. used_up: the split needs no franchise amount."""
    plan = {**plan, "used_up": False}
    if plan.get("franchise") == 0 and not plan.get("child") and not NO_FRANCHISE.search(" . ".join(turns)):
        plan["franchise"] = None  # a zero the customer never said
    # With a franchise amount the planner follows the conversation; an old "used up" must not stick to a new example.
    said = " . ".join(turns if plan.get("franchise") is None else turns[-1:])
    has_bill = bool(plan.get("bill"))
    # speech recognition leaves out commas: "ist erreicht aber der Selbstbehalt noch nicht", "ist erreicht wie viel wird mich ..."
    clauses = re.split(r"[.,;:!?](?!\d)|\b(?:aber|mais|but)\b|\b(?=(?:wie ?viel|combien|quanto|how much) (?:wird|muss|zahl|kostet|dois|vais|devo|pago|do|will))", said, flags=re.I)
    for clause in clauses:
        if USED_UP.search(clause):
            plan["used_up"] = has_bill and not OPEN.search(clause)
        if COPAY_FULL.search(clause) and not OPEN.search(clause):
            plan.update(copay_used=350.0 if plan.get("child") else 700.0, used_up=has_bill)  # co-payment only starts after the franchise
        for paid in COPAY_PAID.finditer(clause):
            amount = float((paid[1] or paid[2]).replace(",", "."))
            if amount and not OPEN.search(clause):
                plan.update(copay_used=amount, used_up=has_bill)
    nothing = 0 if NOTHING_YET.search(turns[-1]) else None
    plan["franchise_used"] = plan.get("franchise") or 0.0 if plan["used_up"] else plan.get("franchise_used") or nothing
    plan["copay_used"] = plan.get("copay_used") or (0 if NO_COPAY_YET.search(turns[-1]) else nothing)
    return plan


MONEY = {"de": ("Franken", "Franken", "Rappen"), "fr": ("franc", "francs", "centimes"),
         "it": ("franco", "franchi", "centesimi"), "en": ("franc", "francs", "centimes")}


def money(n: float, lang: str) -> str:
    one, many, cents = MONEY[lang]
    francs, rest = divmod(round(n * 100), 100)
    if rest and not francs:
        return f"{rest} {cents}"
    return f"{francs} {one if francs == 1 else many}" + (f" {rest:02d}" if rest else "")


WHO = {"de": ("Sie zahlen", "Lea zahlt"), "fr": ("vous payez", "Lea paie"), "it": ("lei paga", "Lea paga"), "en": ("you pay", "Lea pays")}
SAY = {
    "de": dict(
        assume_unused="Ich nehme an, dass dieses Jahr noch nichts von der Franchise verbraucht ist.",
        unused="Dieses Jahr ist noch nichts von der Franchise verbraucht.",
        part_used="Von der Franchise von {franchise} sind dieses Jahr schon {used} verbraucht.",
        assume_no_copay="Ich nehme an, dass dieses Jahr noch kein Selbstbehalt bezahlt ist.",
        copay_paid="Vom Selbstbehalt sind dieses Jahr schon {copay_used} bezahlt.",
        below="Die Rechnung von {bill} liegt unter der Franchise von {franchise}.",
        below_rest="Die Rechnung von {bill} liegt noch innerhalb der Franchise.",
        exact="Mit der Rechnung von {bill} ist die Franchise genau erreicht, aber nicht überschritten.",
        all_self="{pay} deshalb die ganzen {total} selbst, und die Versicherung zahlt davon nichts{screen}.",
        first="{pay} zuerst die Franchise von {f_part}.",
        first_rest="{pay} zuerst die restliche Franchise von {f_part}.",
        used_up="Die Franchise ist schon aufgebraucht.", used_up_of="Die Franchise von {franchise} ist schon aufgebraucht.",
        zero="Die Franchise beträgt 0 Franken.",
        copay="Dazu kommen 10 Prozent vom Rest als Selbstbehalt, also {c_part}.",
        copay_only="{pay} nur noch 10 Prozent Selbstbehalt, also {c_part}.",
        cap_now="Der Selbstbehalt ist 10 Prozent, aber höchstens {cap} im Jahr{child}, und diese Grenze ist hier erreicht.",
        cap_left="Der Selbstbehalt ist 10 Prozent, aber höchstens {cap} im Jahr{child}. Davon sind schon {copay_used} bezahlt, "
                 "also kommen nur noch {c_part} dazu.",
        cap_before="Der Höchstbetrag von {cap} Selbstbehalt im Jahr{child} ist schon erreicht.",
        child=" für ein Kind",
        split="Von den {bill} übernimmt die Versicherung {insurer}, und {pay} insgesamt {total}{screen}.",
        free="Die Versicherung übernimmt deshalb die ganzen {insurer}, und {pay} nichts mehr{screen}.",
        screen=", wie auf dem Bildschirm zu sehen",
        note="Das gilt vereinfacht und unverbindlich für gedeckte Leistungen der Grundversicherung, gemäss Bundesamt für Gesundheit."),
    "fr": dict(
        assume_unused="Je suppose que la franchise est encore intacte cette année.",
        unused="Cette année, la franchise est encore intacte.",
        part_used="Sur la franchise de {franchise}, {used} sont déjà utilisés cette année.",
        assume_no_copay="Je suppose qu'aucune quote-part n'a encore été payée cette année.",
        copay_paid="Cette année, {copay_used} de quote-part ont déjà été payés.",
        below="La facture de {bill} est inférieure à la franchise de {franchise}.",
        below_rest="La facture de {bill} reste dans la limite de la franchise.",
        exact="Avec la facture de {bill}, la franchise est exactement atteinte, mais pas dépassée.",
        all_self="{pay} donc la totalité, soit {total}, et l'assurance ne paie rien{screen}.",
        first="{pay} d'abord la franchise de {f_part}.",
        first_rest="{pay} d'abord la franchise restante de {f_part}.",
        used_up="La franchise est déjà épuisée.", used_up_of="La franchise de {franchise} est déjà épuisée.",
        zero="La franchise est de 0 franc.",
        copay="S'y ajoutent 10 pour cent du solde comme quote-part, soit {c_part}.",
        copay_only="{pay} seulement la quote-part de 10 pour cent, soit {c_part}.",
        cap_now="La quote-part de 10 pour cent est limitée à {cap} par an{child}, et cette limite est atteinte ici.",
        cap_left="La quote-part de 10 pour cent est limitée à {cap} par an{child}. Comme {copay_used} sont déjà payés, "
                 "il ne reste que {c_part} à ajouter.",
        cap_before="Le maximum de {cap} de quote-part par an{child} est déjà atteint.",
        child=" pour un enfant",
        split="Sur les {bill}, l'assurance prend en charge {insurer}, et {pay} au total {total}{screen}.",
        free="L'assurance prend donc en charge la totalité, soit {insurer}, et vous ne payez plus rien{screen}.",
        screen=", comme on le voit à l'écran",
        note="C'est un exemple simplifié et non contraignant pour des soins couverts par l'assurance de base, "
             "selon l'Office fédéral de la santé publique."),
    "it": dict(
        assume_unused="Presumo che quest'anno la franchigia sia ancora intatta.",
        unused="Quest'anno la franchigia è ancora intatta.",
        part_used="Della franchigia di {franchise}, quest'anno sono già stati usati {used}.",
        assume_no_copay="Presumo che quest'anno non sia ancora stata pagata alcuna aliquota percentuale.",
        copay_paid="Quest'anno sono già stati pagati {copay_used} di aliquota percentuale.",
        below="La fattura di {bill} è inferiore alla franchigia di {franchise}.",
        below_rest="La fattura di {bill} rientra ancora nella franchigia.",
        exact="Con la fattura di {bill} la franchigia è raggiunta esattamente, ma non superata.",
        all_self="{pay} quindi tutto l'importo, cioè {total}, e l'assicurazione non paga nulla{screen}.",
        first="{pay} prima la franchigia di {f_part}.",
        first_rest="{pay} prima la franchigia restante di {f_part}.",
        used_up="La franchigia è già esaurita.", used_up_of="La franchigia di {franchise} è già esaurita.",
        zero="La franchigia è di 0 franchi.",
        copay="Poi si aggiunge il 10 per cento del resto come aliquota percentuale, cioè {c_part}.",
        copay_only="{pay} solo il 10 per cento di aliquota percentuale, cioè {c_part}.",
        cap_now="L'aliquota percentuale del 10 per cento è limitata a {cap} all'anno{child}, e qui il limite è raggiunto.",
        cap_left="L'aliquota percentuale del 10 per cento è limitata a {cap} all'anno{child}. Di questi, {copay_used} sono già pagati, "
                 "quindi si aggiungono solo {c_part}.",
        cap_before="Il massimo di {cap} di aliquota percentuale all'anno{child} è già raggiunto.",
        child=" per un bambino",
        split="Su {bill}, l'assicurazione copre {insurer}, e {pay} in totale {total}{screen}.",
        free="L'assicurazione copre quindi tutto l'importo, cioè {insurer}, e lei non paga più nulla{screen}.",
        screen=", come si vede sullo schermo",
        note="È un esempio semplificato e non vincolante per cure coperte dall'assicurazione di base, "
             "secondo l'Ufficio federale della sanità pubblica."),
    "en": dict(
        assume_unused="I assume that none of the deductible is used yet this year.",
        unused="None of the deductible is used yet this year.",
        part_used="Of the deductible of {franchise}, {used} are already used this year.",
        assume_no_copay="I assume that no co-payment has been paid yet this year.",
        copay_paid="This year, {copay_used} of co-payment have already been paid.",
        below="The bill of {bill} is below the deductible of {franchise}.",
        below_rest="The bill of {bill} is still within the deductible.",
        exact="With the bill of {bill}, the deductible is reached exactly, but not exceeded.",
        all_self="So {pay} the full {total}, and the insurer pays nothing{screen}.",
        first="{pay} the deductible of {f_part} first.",
        first_rest="{pay} the remaining deductible of {f_part} first.",
        used_up="The deductible is already used up.", used_up_of="The deductible of {franchise} is already used up.",
        zero="The deductible is 0 francs.",
        copay="Then comes 10 percent of the rest as co-payment, which is {c_part}.",
        copay_only="{pay} only the 10 percent co-payment, which is {c_part}.",
        cap_now="The 10 percent co-payment is limited to {cap} a year{child}, and that limit is reached here.",
        cap_left="The 10 percent co-payment is limited to {cap} a year{child}. Of that, {copay_used} are already paid, "
                 "so only {c_part} are added.",
        cap_before="The yearly maximum of {cap} for the co-payment{child} is already reached.",
        child=" for a child",
        split="Of the {bill}, the insurer covers {insurer}, and {pay} {total} in total{screen}.",
        free="So the insurer covers the full {insurer}, and {pay} nothing more{screen}.",
        screen=", as shown on the screen",
        note="This is a simplified, non-binding example for care covered by basic insurance, "
             "based on Federal Office of Public Health rules."),
}


def calc_sentences(c: dict, plan: dict, lang: str, lea: bool = False, on_screen: bool = False) -> list[str]:
    """The result of calculate() as 3 to 5 short sentences. plan: from year_so_far(), tells what was said and what is assumed."""
    lang = lang if lang in SAY else "de"
    t = SAY[lang]
    f_part, c_part, franchise = c["franchise_part"], c["copay_part"], c["franchise"]
    paid_before = c["copay_used_before"]
    over = c["bill"] > f_part
    rest_only = plan.get("rest_only")  # only the open part of the franchise was said: "franchise" holds that part
    fresh = not c["franchise_used_before"] and not rest_only  # nothing of the franchise was used before this bill
    capped = c_part < round((c["bill"] - f_part) * 0.10, 2)
    keys = []
    if f_part:
        if not rest_only:
            keys.append("part_used" if not fresh else "assume_unused" if plan.get("franchise_used") is None else "unused")
        if over:
            keys.append("first" if fresh else "first_rest")
        else:
            keys += ["exact" if not c["franchise_left_after"] else "below" if fresh else "below_rest", "all_self"]
    else:
        keys.append("used_up" if plan.get("franchise") is None else "used_up_of" if franchise else "zero")
        if not capped and (paid_before or plan.get("copay_used") is None):
            keys.append("copay_paid" if paid_before else "assume_no_copay")
    if over:
        if capped:
            keys.append("cap_before" if not c_part else "cap_left" if paid_before else "cap_now")
        else:
            keys.append("copay" if f_part else "copay_only")
        keys.append("split" if c["customer_total"] else "free")
    words = {k: money(v, lang) for k, v in dict(
        bill=c["bill"], franchise=franchise, used=c["franchise_used_before"], copay_used=paid_before, f_part=f_part, c_part=c_part,
        insurer=c["insurer_part"], total=c["customer_total"], cap=c["copay_cap"]).items()}
    words |= dict(pay=WHO[lang][lea], child=t["child"] if c["copay_cap"] == 350 else "", screen=t["screen"] if on_screen else "")
    said = [t[k].format(**words) for k in [*keys, "note"]]
    return [s[0].upper() + s[1:] for s in said]


COMPARE = {  # top: the highest franchise, risk: what it can cost in a bad year
    "de": dict(also="und", intro="Ich vergleiche als allgemeines Beispiel die Franchisen {levels}, das ist keine Empfehlung.",
               always="Bei allen Gesundheitskosten ist hier die Franchise von {f} am günstigsten.",
               low="Bei Gesundheitskosten bis etwa {to} im Jahr ist die Franchise von {f} am günstigsten", mid=", von dort bis etwa {to} die von {f}", high=", darüber die von {f}.",
               risk="Mit der Franchise von {top} zahlen Sie in einem teuren Jahr aber bis zu {risk} selbst.",
               own="Gerechnet ist das mit dem Prämienunterschied, den Sie genannt haben.",
               legal="Gerechnet ist das mit dem höchsten erlaubten Prämienrabatt gemäss Bundesamt für Gesundheit, Ihre eigenen Prämien finden Sie auf priminfo.admin.ch."),
    "fr": dict(also="et", intro="Je compare les franchises de {levels} comme exemple général, ce n'est pas une recommandation.",
               always="Quels que soient les frais de santé, la franchise de {f} est ici la plus avantageuse.",
               low="Jusqu'à environ {to} de frais de santé par an, la franchise de {f} est la plus avantageuse", mid=", de là jusqu'à environ {to} celle de {f}", high=", au-delà celle de {f}.",
               risk="Mais avec la franchise de {top}, vous payez jusqu'à {risk} vous-même lors d'une année chère.",
               own="Ce calcul utilise la différence de prime que vous avez indiquée.",
               legal="Ce calcul suppose le rabais de prime maximal autorisé selon l'Office fédéral de la santé publique, vous trouvez vos propres primes sur priminfo.admin.ch."),
    "it": dict(also="e", intro="Confronto le franchigie di {levels} come esempio generale, non è una raccomandazione.",
               always="Con qualsiasi spesa sanitaria, qui la franchigia di {f} è la più conveniente.",
               low="Fino a circa {to} di spese sanitarie all'anno, la franchigia di {f} è la più conveniente", mid=", da lì fino a circa {to} quella di {f}", high="; oltre, quella di {f}.",
               risk="Ma con la franchigia di {top}, in un anno costoso Lei paga fino a {risk} di tasca propria.",
               own="Il calcolo usa la differenza di premio che ha indicato.",
               legal="Il calcolo suppone lo sconto massimo consentito sul premio secondo l'Ufficio federale della sanità pubblica, trova i Suoi premi su priminfo.admin.ch."),
    "en": dict(also="and", intro="I am comparing the deductibles of {levels} as a general example, this is not a recommendation.",
               always="Whatever the health costs, the deductible of {f} is the cheapest here.",
               low="With health costs of up to about {to} a year, the deductible of {f} is the cheapest", mid=", from there up to about {to} the {f}-franc one", high=", above that the {f}-franc one.",
               risk="But with the deductible of {top}, you pay up to {risk} yourself in an expensive year.",
               own="This uses the premium difference you named.",
               legal="This assumes the highest premium discount allowed, according to the Federal Office of Public Health. You can find your own premiums on priminfo.admin.ch."),
}


def compare_sentences(c: dict, lang: str) -> list[str]:
    """The result of compare_franchises() as finished sentences."""
    t = COMPARE.get(lang, COMPARE["de"])
    *first, last = c["levels"]
    ranges = c["cheapest_by_yearly_health_costs"]
    parts = [t["low" if i == 0 else "high" if r["to"] is None else "mid"].format(f=r["franchise"], to=money(r["to"] or 0, lang))
             for i, r in enumerate(ranges)] if len(ranges) > 1 else [t["always"].format(f=ranges[0]["franchise"])]
    return [t["intro"].format(levels=f"{', '.join(map(str, first))} {t['also']} {last}"), "".join(parts),
            t["risk"].format(top=last, risk=money(last + 700, lang)), t["own" if c["own_premium"] else "legal"]]
