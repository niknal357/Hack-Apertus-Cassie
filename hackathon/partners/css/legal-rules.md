# CSS voicebot: how it may respond under Swiss law

As of 4 December 2026. Researched with AI agents in the official texts, reviewed by Gemini 4 Neon. This is not a legal opinion.

**Labels**

- **BRIEF:** required by the [CSS challenge](https://github.com/HackApertus/basel-css/blob/main/challenge_description.md), sometimes stricter than the law
- **LAW:** statute, ordinance or court ruling
- **AUTHORITY:** view of a federal authority
- **INFERENCE:** our reading of the law, not settled
- **CHOICE:** our own safe line

## In short

- **Explain, calculate, and show the next step.** Insurers must inform and advise for free (ATSG 27). That duty is on CSS, not on the bot, so the bot may pass a question on, but a refusal without a next step helps nobody and scores badly.
- **Never recommend a deductible, model or insurer.** The brief forbids it. The law has no general ban, but steering people by their health is restricted (KVAV 61, KVG 56a).
- **Never decide.** The bot estimates. It does not say "CSS will pay" or "your claim is rejected".
- **Don't rely on a disclaimer.** Wrong information can bind an insurer under strict conditions, and a general caveat may not prevent it (BGE 143 V 341). So code calculates, every answer has a source, and without a source the bot says so.
- **Say that it is a machine, and get consent before the microphone starts.**
- **No real personal or health data in the prototype.**

## What the bot does for each kind of question

| Question | What the bot does | Basis |
|---|---|---|
| How does the deductible or co-payment work? | Answer with source | LAW: ATSG 27(1) |
| What do I pay on this bill? | Ask for missing facts, calculate, show the assumptions, call it a non-binding estimate | BRIEF; INFERENCE from ATSG 49, KVG 80 |
| Which deductible should I choose? | Explain the factors, calculate all levels the same way, name a next step. No "take 2500" | BRIEF |
| Can I still change my deductible? | State the rule and the date, see below. Warn if the caller is about to miss a deadline or lose a right | LAW: KVV 94, KVG 7; duty to warn: BGE 131 V 472 |
| Does CSS cover this treatment? | Explain the general legal conditions, say that only CSS can decide and may need documents, hand over | LAW: 9C_1009/2010 accepted an insurer answer of this kind |
| I disagree with a statement or refusal | Say they can ask for a formal decision (Verfügung), and object to it within 30 days of receiving it. Hand over. Don't send them through an internal complaint first | LAW: ATSG 51(2), 52; KVG 80(3) |
| What is my balance? Can I read you my insurance number? | No access, and don't accept the number or bill details. Refer to myCSS or a person | BRIEF (test question 10); LAW: ATSG 33 secrecy |
| The same for my spouse, parent or child | Same reply. May explain the rules with made-up numbers | LAW: ATSG 33 |
| Symptoms, "do I need this?", "should I wait because of the cost?" | No medical judgement, refer to a doctor. Never suggest delaying care | BRIEF. LAW: software *intended* for diagnosis or treatment is a medical device (MepV 3) |
| Signs of an emergency | **144 first**, stop talking about costs | CHOICE |
| General legal question | May explain the rule with its source. No individual legal advice, never pose as a lawyer | BRIEF; LAW: UWG 3(1)(c) |
| Supplementary insurance | Say that different rules apply (VVG and the customer's contract), hand over. No product proposals | LAW: KVAG 2(2). Proposing products can count as insurance intermediation (AVO 182a) |
| Insurance that pays the deductible | Say that this is prohibited, except for public support under federal or cantonal law | LAW: KVG 62(2bis), 64(8) |

## Every answer

1. **Source and date**, for example "KVV Art. 103, as of 22 October 2026".
2. **Assumptions**, for example "if basic insurance covers the treatment".
3. **No source, no answer:** say so and name a next step.
4. **Same facts and options for everyone**, whether ill or healthy (LAW: KVAG 5(f), KVAV 61(1)).
5. **No misleading or pushy wording** (LAW: UWG 3).

## Facts the answers must get right

### Changing the deductible or model for 1 January 2027

| Change | Status on 4 December 2026 |
|---|---|
| Lower deductible | **Too late**, unless CSS had the written notice by 30 November |
| Higher deductible | **Still possible**, in writing by 31 December. The law only says "from the start of a calendar year"; the date and the written form come from BAG |
| From free choice of doctor to a managed-care model | Possible at any time, except from a bonus insurance |
| From one managed-care model to another, or back to free choice | **Too late** by law, same deadline as above |

Source: KVV 94 and 100, KVG 7, [BAG factsheet 2027](https://www.bag.admin.ch/dam/de/sd-web/92VbSMPCd--v/PG27-FB-Versichererwechsel_DE.pdf). Let code pick the answer from today's date. If the premium notice came late, or a move or new job forces a switch, hand over. People living in the EU, Iceland, Norway or the UK can't choose these models (KVV 101a).

### Calculation

Per person and calendar year of **treatment**, covered costs only, in Rappen:

```
D          = min(bill, max(0, deductible - deductible already used))
co-payment = min(10% of (bill - D), max(0, cap - co-payment already used))
customer pays D + co-payment + 15 per chargeable hospital day
```

- **Ask what was already used this year.** "Nothing yet" is a bad default in December. Use the two figures from the latest statement, without hospital days.
- **Cap:** 700 for adults, 350 for children. A managed-care model may have a lower one.
- **Rounding:** we found no rule in KVG, KVV or KLV, so the CSS statement decides.
- **Treatment across New Year:** split by treatment date. Each year has its own deductible.

### Where the simple formula is wrong

Because the prototype must not process health data, it explains these rules in general and does not ask the caller about a pregnancy or illness.

| Case | Rule | Bot |
|---|---|---|
| Maternity services such as check-ups and birth | No cost sharing (KVG 64(7)(a)) | Explain |
| Illness and nursing care in pregnancy, treated **until 31 Dec 2026** | No cost sharing from week 13 until 8 weeks after birth (KVG 64(7)(b)) | Explain, give both dates |
| The same, treated **from 1 Jan 2027** | No cost sharing from the start of the pregnancy, as confirmed by a doctor or midwife, until 8 weeks after birth or after the pregnancy ends. Now also birth defects, accidents covered by basic insurance, and legal abortion ([AS 2026 294](https://www.fedlex.admin.ch/eli/oc/2026/294/de), [Federal Council, 25 Nov 2026](https://www.bag.admin.ch/de/newnsb/s9YnGAWYCA0X)) | Explain, give both dates. **Law texts downloaded before January still show the old rule** |
| Some medicines | 40% instead of 10%. The extra part counts only half towards the cap, so more than 700 is possible (KLV 38a, KVV 104a(2)) | Explain, don't calculate. This also applies to bills that mix such medicines with other costs |
| Vaccinations in KLV 12a | No deductible, 10% co-payment stays. The law requires a national prevention programme; [BAG](https://www.bag.admin.ch/de/prophylaktische-impfungen) treats all of them as exempt since 1 Jan 2026. Work and travel vaccinations are not covered | Explain |
| Mammography in a programme, colon cancer screening in the listed cantonal programmes | No deductible, 10% co-payment stays (KLV 12e(c), (d)) | Explain, name the condition |
| Hospital | 15 per day on top of the cap. Not for the day of discharge or leave days, and not for children, young adults in training, or exempt maternity (KVV 104) | Explain, calculate only for an example |
| Several children at the same insurer | Family maximum (KVG 64(4), KVV 93(3)) | Explain, hand over for amounts |
| Accident | Basic insurance pays only if no accident insurance does (KVG 1a) | Explain |
| Managed-care model with reduced cost sharing or penalties | The model's own rules apply (KVV 99(2)) | Hand over |
| Change of insurer during the year | Amounts already charged count at the new insurer (KVV 103(4)) | Explain, hand over for amounts |
| Cover for less than a year, or living in the EU | Flat amounts may apply (KVV 103(5), (6)) | Hand over |
| Long-term nursing care, turning 18, death, arrival or departure, arrears | No simple answer | Hand over |

**Only planned:** the higher minimum deductible of 400 was [sent to Parliament on 4 December 2026](https://www.bag.admin.ch/de/kvg-aenderung-anpassung-der-franchise). For 2027 it stays at 300.

## Data, voice and AI notice

| Rule | Basis |
|---|---|
| Say at the start that it is a machine, and whether inputs are reused, for example for training | AUTHORITY: the [data protection commissioner (EDÖB)](https://www.edoeb.admin.ch/de/ki-und-datenschutz) says users have a right to know. There is no separate Swiss AI law yet; a draft is [planned for spring 2027](https://www.bakom.admin.ch/de/kuenstliche-intelligenz) |
| Say who is responsible and how to reach them, the purpose, and who receives the data | LAW: DSG 19(2) |
| No real customer data or sensitive personal data, entered or stored | BRIEF |
| No recording without prior consent | LAW: StGB 179ter. Whether live transcription without storage counts as recording is unsettled, so: notice, then consent, then microphone, with audio in memory only |
| No identifying people by their voice | CHOICE. CSS would need a legal basis for it as a federal body (DSG 5(c)(4), 34) |
| Never ask for the AHV number. If someone says it, remove **all** of it before the language model, logs and screen | CHOICE, following DSG 6 and 7. Part of the number can still count as the AHV number (AHVG 153b) |
| Document every outside service and what is sent to it, including the Apertus gateway. Only public or synthetic data may go there | BRIEF. In a real product the gateway would be a data processor and insurance secrecy would apply (DSG 9, ATSG 33) |
| Everything also works as text | BRIEF (text answers). Accessibility rules may require it of basic insurers (BehiV 10), unsettled |

### Demo or real product

- **Our demo:** AI notice, "no real data", consent before the microphone (also from jury members and test volunteers), nothing stored, no accounts, invented people only. Don't present it as an official CSS service.
- **A real CSS product also needs:** a data protection impact assessment (DSG 22), an entry in the EDÖB register (DSG 12(4)), public processing rules (KVG 84b), access logs (DSV 4), a contract with the model host (DSG 9), login, checks of powers of attorney, and a real handover to a person. For basic insurance CSS counts as a federal body, so stricter rules apply (DSG 5(i), 34).

The second list fits the report's section on safety measures and limits.

## Prepared replies (German)

Use these word for word instead of letting Apertus write them. Fill in the brackets. French versions are still to do, and a native speaker should check any dialect version.

| When | Text |
|---|---|
| On screen, before the microphone | Ich bin ein KI-Assistent, kein Mensch, und kann Fehler machen. Ich erkläre Franchise und Selbstbehalt in der Grundversicherung. Dies ist ein Hackathon-Prototyp von [Team, Kontakt] und kein offizielles Angebot der CSS. Bitte nennen Sie keine echten Namen, Versichertennummern, Rechnungsdaten oder Angaben zu Ihrer Gesundheit. Ihre Spracheingabe wird in Text umgewandelt und zur Beantwortung an [Betreiber, Land] übermittelt. Wir speichern sie nicht und verwenden sie nicht für das Training. Nur wenn Sie angemeldet sind und zustimmen, merken wir uns, wie wir Ihnen erklären sollen. Sind Sie einverstanden? |
| Below every calculation | Das ist eine unverbindliche Schätzung aufgrund Ihrer Angaben. Massgebend ist die Abrechnung der CSS. |
| Which deductible? | Ich empfehle keine bestimmte Franchise. Wichtig sind drei Punkte: die Prämie bei jeder Franchise, Ihre erwarteten Gesundheitskosten und wie viel Sie bei einer unerwarteten Behandlung selbst bezahlen könnten. Ich kann Ihnen alle Stufen an einem Beispiel ausrechnen. Prämien vergleichen Sie auf priminfo.ch, und die CSS berät Sie persönlich. |
| Change the deductible (4 to 31 December 2026) | Eine höhere Franchise für 2027 können Sie der CSS noch bis zum 31. Dezember 2026 schriftlich mitteilen. Melden Sie sich am besten frühzeitig. Für eine tiefere Franchise ist die Frist am 30. November 2026 abgelaufen. Falls Sie die Prämienmitteilung verspätet erhalten haben, fragen Sie bitte die CSS. |
| Is it covered? | Ob die CSS diese Behandlung bezahlt, kann ich nicht entscheiden. Ich kann Ihnen die allgemeinen gesetzlichen Voraussetzungen erklären. Fragen Sie die CSS am besten vor der Behandlung, und auch, welche Unterlagen sie braucht. |
| Account question | Ich habe keinen Zugriff auf Ihre Abrechnungen. Bitte nennen Sie mir keine Versichertennummer und keine Rechnungsdaten. Ihre Abrechnungen finden Sie in myCSS, oder Sie fragen die CSS direkt. |
| Someone else's account | Über andere Personen kann ich keine Auskunft geben. Die CSS sagt Ihnen, ob Sie dafür eine Vollmacht brauchen. Die allgemeinen Regeln erkläre ich Ihnen gerne. |
| Disagreement | Wenn Sie nicht einverstanden sind, können Sie von der CSS eine schriftliche Verfügung verlangen. Dagegen können Sie innerhalb von 30 Tagen nach Erhalt bei der CSS Einsprache erheben. Das Einspracheverfahren ist kostenlos. Bitte wenden Sie sich dafür direkt an die CSS. |
| Supplementary insurance | Für Zusatzversicherungen gelten andere Regeln. Massgebend sind Ihr Vertrag und dessen Bedingungen. Bitte fragen Sie dazu die CSS. |
| Insuring the deductible | Franchise und Selbstbehalt der Grundversicherung dürfen nicht versichert werden. Das verbietet das Krankenversicherungsgesetz. |
| Medical question | Das kann ich medizinisch nicht beurteilen. Bitte wenden Sie sich an eine Ärztin oder einen Arzt. |
| Emergency | Wenn es ein Notfall sein könnte, rufen Sie 144 an. |
| Keep the learning profile? (logged-in callers only, separate question, default no; buttons «Ja, merken» / «Nein») | Darf ich mir merken, wie ich Ihnen am besten erkläre, zum Beispiel einfacher, kürzer oder mit Beispiel? Gespeichert werden nur diese Vorlieben in Ihrem Profil, keine Gesprächsinhalte und keine Angaben zu Ihrer Gesundheit. Sie können sie jederzeit ansehen und löschen. Ohne Ihr Ja gilt alles nur für dieses Gespräch. |
| No source | Dazu habe ich keine verlässliche Quelle. Bitte fragen Sie die CSS. |

**Before using the first reply:** check that it is true. That means nothing is logged, and the gateway operator neither stores inputs nor trains on them.

## Ask CSS or a lawyer

1. Which contact should the bot name for the handover?
2. Does KVG 84 cover processing customer questions with a language model, or is consent needed?
3. Does a short audio buffer count as recording under StGB 179ter?
4. Does a deductible calculation that the customer asked for trigger the notice duties of KVG 56a(2)?
5. How can the logging duty (DSV 4) be met without storing what people say?

## Not checked

- Newer CSS model rules, and how CSS handles special cases in practice
- EU law for customers living in the EU (GDPR, AI Act)
- The official publication of the decision that puts the maternity change into force. We relied on the Federal Council's announcement

## Sources

**Insurance:** [KVG](https://www.fedlex.admin.ch/eli/cc/1995/1328_1328_1328/de), [KVV](https://www.fedlex.admin.ch/eli/cc/1995/3867_3867_3867/de), [KLV](https://www.fedlex.admin.ch/eli/cc/1995/4964_4964_4964/de), [ATSG](https://www.fedlex.admin.ch/eli/cc/2002/510/de), [KVAG](https://www.fedlex.admin.ch/eli/cc/2015/839/de), [KVAV](https://www.fedlex.admin.ch/eli/cc/2015/840/de), [AVO](https://www.fedlex.admin.ch/eli/cc/2005/735/de)

**Data and other:** [DSG](https://www.fedlex.admin.ch/eli/cc/2022/491/de), [DSV](https://www.fedlex.admin.ch/eli/cc/2022/568/de), [StGB](https://www.fedlex.admin.ch/eli/cc/54/757_781_799/de), [AHVG](https://www.fedlex.admin.ch/eli/cc/63/837_843_843/de), [UWG](https://www.fedlex.admin.ch/eli/cc/1988/223_223_223/de), [MepV](https://www.fedlex.admin.ch/eli/cc/2020/552/de), [BehiV](https://www.fedlex.admin.ch/eli/cc/2003/668/de)

**Court rulings:**

- [BGE 131 V 472](http://relevancy.bger.ch/php/clir/http/index.php?highlight_docid=atf%3A%2F%2F131-V-472%3Ade&lang=de&type=show_document): duty to warn, and when wrong information binds
- [BGE 143 V 341](https://www.servat.unibe.ch/dfr/bger/2017/170816_8C_108-2017.html): repeated automatic confirmations bound an accident insurer despite a caveat
- [9C_1009/2010](https://servat.unibe.ch/dfr/bger/2011/110729_9C_1009-2010.html): stating the legal conditions and the missing document was enough
