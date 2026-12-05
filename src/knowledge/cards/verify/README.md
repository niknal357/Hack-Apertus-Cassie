# Blind re-derivation (second check of every card)

How it worked: DeepSeek (read-only, via T3 `delegate_task`) got `derive_topics.json`: 38 neutral topic
descriptions (e.g. "ordinary Franchise for adults and children; the optional levels; whether every insurer must offer
every level") and the list of source files for each topic. It did **not** see the cards. From the source text alone it
wrote down every amount, date and condition with a verbatim quote (`derived_deepseek.json`, 38 topics, 259 quotes; it checked
each quote against its file). DeepSeek then compared that against the cards (amounts automatically, dates and
conditions by reading) and settled each difference by reading the source again.

Result: no amount on any card contradicted the re-derivation. Numbers DeepSeek found that the cards leave out are
detail outside the card's job (e.g. ambulance-jet cost estimates, the Kids Line number, the 31-day after-job accident
cover). Differences in dates and conditions, and how each was settled:

| # | Card | Difference | Settled by | Change |
|---|---|---|---|---|
| 1 | rule-unfall vs css-unfalldeckung | ch.ch says "more than eight hours" a week, CSS says "at least 8 hours with the same employer"; two cards owned one fact with two wordings | UVV Art. 13 Abs. 1 (new source `sources/uvv.txt`): "mindestens acht Stunden" "bei einem Arbeitgeber" | css-unfalldeckung owns the threshold, now with the UVV quote and "beim gleichen Arbeitgeber"; rule-unfall keeps only the KVG payer rule |
| 2 | rule-kinder-familie | card gave only "twice the maximum per child" for several children; DeepSeek: that rule (KVV 93 Abs. 3) is for **optional** Franchises; the general rule is different | KVG Art. 64 Abs. 4: together at most the Franchise and Selbstbehalt cap of one adult | card now states both: ordinary 300 + 700 = 1000 Franken together; with optional Franchises twice the per-child maximum |
| 3 | rule-medikamente-40 | card said "deutlich teurer"; the law has an exact threshold | KLV Art. 38a Abs. 1: at least 10 % above the cheapest third | text made exact, full KLV sentence quoted |
| 4 | css-multimed | children's cap: CSS PDF (valid from 2023) 200, current CSS pages 350 | not settleable from public sources | card already states both and hands over to CSS; unchanged |
| 5 | rule-mutterschaft | DeepSeek: the separate commencement act for 1 Jan 2027 is not among the sources | BAG press release 25 Nov 2026 states the Federal Council set 1 Jan 2027; AS 2026 294 holds the amended text | unchanged; a reviewer should confirm with the commencement act once published |
| 6 | reply-change-deadline, rule-franchise-wechseln, rule-versichererwechsel | CSS states deadlines as "last working day of November / December", the cards use 30 Nov / 31 Dec 2026 | calendar: 30 Nov 2026 is a Monday, 31 Dec 2026 a Thursday, so both forms give the same day this year | unchanged; the dated card expires on 31 Dec 2026 |
| 7 | rule-mindestfranchise-400 | none: DeepSeek also finds a proposal sent to Parliament on 4 Dec 2026, not in force, 300 still applies | BAG page | unchanged |
| 8 | rule-impfungen | DeepSeek: the reference document for 1 Jan 2027 is linked but not in the source text | BAG page states the Franchise exemption without an end date | unchanged; indications for 2027 are not on the card (CSS decides) |
