from dialect_voice.guard import (guarded_translate, mask_numbers, numbers, tts_normalize,
                                 unmask_numbers)


def test_numbers_canonical():
    assert numbers("CHF 1'200 und 1’200 und 1200") == {"1200": 3}
    assert numbers("10 % von 0.05 und 3,5") == {"10": 1, "0.05": 1, "3.5": 1}
    assert numbers("am 31.12.2026") == numbers("am 31.12.2026")
    assert numbers("Konsultation 180, Labor 420") == {"180": 1, "420": 1}


def test_mask_roundtrip():
    m, found = mask_numbers("Sie zahlen 10 % von CHF 1'200, also 120.")
    assert m == "Sie zahlen ⟦1⟧ % von CHF ⟦2⟧, also ⟦3⟧."
    assert unmask_numbers("Si zahle ⟦1⟧ % vo ⟦2⟧ Franke, also ⟦3⟧.", found) == \
        "Si zahle 10 % vo 1'200 Franke, also 120."


def test_guard_pass():
    r = guarded_translate(lambda s: s.replace("Sie", "Si"), "Sie zahlen 570 Franken.")
    assert r.ok and not r.retried and r.text == "Si zahlen 570 Franken."


def test_guard_retry_with_placeholders():
    calls = []

    def bad_then_good(s):
        calls.append(s)
        return "Si zahle 57 Franke." if len(calls) == 1 else s.replace("Sie zahlen", "Si zahle")

    r = guarded_translate(bad_then_good, "Sie zahlen 570 Franken.")
    assert r.ok and r.retried and not r.fallback and r.text == "Si zahle 570 Franken."
    assert calls[1] == "Sie zahlen ⟦1⟧ Franken."


def test_guard_fallback():
    r = guarded_translate(lambda s: "Si zahle öppis.", "Sie zahlen 570 Franken.")
    assert r.fallback and not r.ok and r.text == "Sie zahlen 570 Franken."


def test_tts_normalize():
    assert tts_normalize("D Franchise isch CHF 1'200.", "be") == "D Franschiise isch 1200 Franke."
    assert tts_normalize("Das sind 10 % nach KVG.", "zh") == "Das sind 10 Prozänt nach K V G."
    assert tts_normalize("Total 1’200 CHF", "bs") == "Total 1200 Franke"
    assert "Franchise" not in tts_normalize("Franchise", "vs")


# ---- review fixes ------------------------------------------------------------------------
from dataclasses import dataclass  # noqa: E402

from dialect_voice.guard import strip_markdown  # noqa: E402


def test_numbers_dates_not_collapsed():
    assert numbers("am 31.10.2026") == {"31": 1, "10": 1, "2026": 1}
    assert numbers("am 11i") == numbers("um 11 Uhr")


def test_mask_whole_amounts():
    m, found = mask_numbers("CHF 1 200 am 31.10.2026, -300")
    assert m == "CHF ⟦1⟧ am ⟦2⟧, ⟦3⟧" and found == ["1 200", "31.10.2026", "-300"]


def test_guard_fallback_empty_and_whitespace():
    for out in ("", "   \n"):
        r = guarded_translate(lambda s: out, "Sie zahlen 570 Franken.")
        assert r.fallback and r.reason == "empty" and r.text == "Sie zahlen 570 Franken."


def test_guard_fallback_too_long():
    src = "Sie zahlen 570 Franken."
    r = guarded_translate(lambda s: s + " bla" * 30, src)
    assert r.fallback and r.reason == "too_long" and r.text == src
    # short sources may grow up to 30 chars
    r = guarded_translate(lambda s: "Jo, das stimmt äuä scho.", "Ja.")
    assert r.ok and not r.fallback


@dataclass
class _TR:
    text: str
    finish_reason: str | None


def test_guard_fallback_max_tokens():
    r = guarded_translate(lambda s: _TR("Si zahle 570 Franke und de", "length"), "Sie zahlen 570 Franken.")
    assert r.fallback and r.reason == "max_tokens"
    r = guarded_translate(lambda s: _TR("Si zahle 570 Franke.", "stop"), "Sie zahlen 570 Franken.")
    assert r.ok and r.text == "Si zahle 570 Franke."


def test_guard_identical_flagged_not_fallback():
    r = guarded_translate(lambda s: s, "Sie zahlen 570 Franken.")
    assert r.ok and r.identical and not r.fallback


def test_guard_inserted_number_retries():
    r = guarded_translate(lambda s: "Si zahle 570 Franke, 10 %." if "⟦" not in s else s.replace("Sie", "Si"),
                          "Sie zahlen 570 Franken.")
    assert r.retried and r.ok and r.text == "Si zahlen 570 Franken."


def test_guard_swapped_amounts_fall_back():
    src = "Bei einer Franchise von 300 Franken und einer Rechnung von 1000 Franken zahlen Sie 370 Franken."
    swapped = "Bi ere Franchise vo 1000 Franke und ere Rächnig vo 300 Franke zahle Si 370 Franke."
    r = guarded_translate(lambda s: swapped if "⟦" not in s
                          else "Bi ere Franchise vo ⟦2⟧ Franke und ere Rächnig vo ⟦1⟧ Franke zahle Si ⟦3⟧ Franke.", src)
    assert r.fallback and not r.ok  # same digits, wrong places: never spoken


def test_guard_added_amount_word_falls_back():
    src = "Sie zahlen 300 Franken."
    r = guarded_translate(lambda s: "Si zahle 300 Franke und tüüsig Franke." if "⟦" not in s
                          else "Si zahle ⟦1⟧ Franke und tüüsig Franke.", src)
    assert r.fallback and not r.ok


def test_numbers_match_order_and_words():
    from dialect_voice.guard import numbers_match
    assert numbers_match("Von 1000 Franken zahlen Sie 300.", "Vo 1000 Franke zahle Si 300.")
    assert not numbers_match("Von 1000 Franken zahlen Sie 300.", "Vo 300 Franke zahle Si 1000.")
    assert numbers_match("am 31.10.2026", "am 31.10.2026")
    assert not numbers_match("Sie zahlen 300 Franken.", "Si zahle drüühundert Franke.")
    assert numbers_match("Es gibt keinen Betrag.", "Es git kei Betrag.")


def test_tts_full_amounts():
    assert tts_normalize("CHF 1 200", "be") == "1200 Franke"
    assert tts_normalize("CHF 1 200 zahle", "be") == "1200 Franke zahle"
    assert tts_normalize("CHF 1'200.50", "be") == "1200 Franke 50"
    assert tts_normalize("1.200,50 CHF", "be") == "1200 Franke 50"
    assert tts_normalize("Fr. 5.– pro Tag", "be") == "5 Franke pro Tag"
    assert tts_normalize("CHF 0.05", "be") == "5 Rappe"
    assert tts_normalize("CHF -300", "be") == "minus 300 Franke"
    assert tts_normalize("am 31.10.2026", "be") == "am 31.10.2026"


def test_tts_strips_markdown():
    assert tts_normalize("**Fazit:** Si zahle `10 %`.", "be") == "Fazit: Si zahle 10 Prozänt."
    assert tts_normalize("- Punkt _eins_", "be") == "Punkt eins"


def test_strip_markdown():
    assert strip_markdown("## Ihre Rechnung") == "Ihre Rechnung"
    assert strip_markdown("* **Franchise:** 300 Franken") == "Franchise: 300 Franken"
    assert strip_markdown("Siehe [Link](https://x.ch) und snake_case") == "Siehe Link und snake_case"
    assert strip_markdown("1. Die Franchise") == "1. Die Franchise"


# ---- negation guard ----------------------------------------------------------------------
import json  # noqa: E402
from pathlib import Path  # noqa: E402

from dialect_voice.guard import negation_count, negations_match  # noqa: E402


def test_negation_lost_falls_back():
    src = "Sie müssen nicht 300 Franken zahlen."
    r = guarded_translate(lambda s: "Sie müend 300 Franke zahle." if "⟦" not in s else "Sie müend ⟦1⟧ Franke zahle.", src)
    assert r.fallback and not r.ok and r.reason == "negation" and r.text == src


def test_negation_added_falls_back():
    r = guarded_translate(lambda s: "Si zahle 300 Franke nöd." if "⟦" not in s else "Si zahle ⟦1⟧ Franke nöd.",
                          "Sie zahlen 300 Franken.")
    assert r.fallback and r.reason == "negation"


def test_negation_retry_recovers():
    r = guarded_translate(lambda s: "Si müend 300 Franke zahle." if "⟦" not in s else "Si müend ⟦1⟧ Franke nöd zahle.",
                          "Sie müssen 300 Franken nicht zahlen.")
    assert r.ok and r.retried and not r.fallback and r.reason == "negation" and r.text == "Si müend 300 Franke nöd zahle."


def test_negations_match_words():
    assert negations_match("Das zahlt die CSS nicht.", "Das zahlt d CSS nöd.")
    assert negations_match("Ich habe keinen Zugriff.", "I ha ke Zuegriff.")
    assert negations_match("Ich habe noch nichts erklärt.", "Ich ha nu nix erklärt.")
    assert negations_match("Das geht nicht mehr.", "Das gaht nüme.")
    assert not negations_match("Ich kann das nicht sehen und empfehle keine Franchise.",
                               "Ich cha das gseh und empfihle kei Franchise.")
    assert negation_count("Die Niere und die Kette.", dialect_side=True) == 0     # whole words only
    assert negation_count("Si zahle meh weder 300 Franke.", dialect_side=True) == 0   # "weder" = "than"
    assert negation_count("Weder d Franchise no de Sälbschtbehalt.", dialect_side=True) == 1


def test_negation_words_nuem_and_net():
    assert negation_count("Das gilt nüm.", dialect_side=True) == 1
    assert negation_count("Das zahlt d CSS net.", dialect_side=True) == 1
    assert negations_match("Das zahlt die CSS nicht.", "Das zahlt d CSS net.")
    assert negation_count("S Internet und d Nümmere.", dialect_side=True) == 0   # whole words only


def test_negation_moved_to_the_other_clause_falls_back():
    src = "Sie zahlen keine Franchise, aber den Selbstbehalt."
    assert not negations_match(src, "Si zahle d Franchise, aber kei Sälbschtbehalt.")
    assert not negations_match(src, "Si zahle d Franchise; kei Sälbschtbehalt.")
    assert negations_match(src, "Si zahle kei Franchise, aber de Sälbschtbehalt.")
    r = guarded_translate(lambda s: "Si zahle d Franchise, aber kei Sälbschtbehalt.", src)
    assert r.fallback and r.reason == "negation" and r.text == src


def test_negation_clauses_that_do_not_line_up_fail():
    # the output joins two clauses into one: alignment is lost
    assert not negations_match("Das zahlt die CSS nicht, und auch keine Prämie.", "Das zahlt d CSS nöd und au kei Prämie.")
    assert not negations_match("Das zahlt die CSS nicht, und auch keine Prämie.", "Das zahlt d CSS und au kei Prämie.")
    # "weder ... noch" across a comma is still one negation, in its own clause
    assert negations_match("Weder die Franchise, noch der Selbstbehalt.", "Weder d Franchise, no de Sälbschtbehalt.")
    # a decimal comma is not a clause border
    assert negations_match("Es sind nicht 1,5 Prozent, aber 2 Prozent.", "Es sind nöd 1,5 Prozänt, aber 2 Prozänt.")


def test_prepared_sentences_pass_negation_guard():
    """No reviewed prepared sentence (all dialects) would be rejected by the negation check."""
    data = Path(__file__).resolve().parents[1] / "dialect_voice" / "prepared_data"
    files = sorted(data.glob("??.json"))
    assert len(files) == 8
    bad, n = [], 0
    for p in files:
        for e in json.loads(p.read_text(encoding="utf-8"))["entries"]:
            n += 1
            if not negations_match(e["de"], e["dialect"]):
                bad.append((p.stem, e["id"], e["de"], e["dialect"]))
    assert n >= 163 * 8 and not bad, bad


def test_merged_clauses_cannot_move_negation():
    source = "Sie zahlen die Franchise, aber nicht den Selbstbehalt."
    result = guarded_translate(lambda _: "Si zahle kei Franchise und de Sälbschtbehalt scho", source)
    assert result.fallback and result.reason == "negation" and result.text == source


def test_lost_not_or_less_falls_back():
    r = guarded_translate(lambda s: "Das zahlt d CSS.", "Das zahlt die CSS nicht.")
    assert not r.ok and r.text == "Das zahlt die CSS nicht."
    r = guarded_translate(lambda s: "Si zahle meh Prämie.", "Sie zahlen weniger Prämie.")
    assert not r.ok
    r = guarded_translate(lambda s: "Das zahlt d CSS nöd.", "Das zahlt die CSS.")
    assert not r.ok


def test_kept_not_passes():
    from dialect_voice.guard import facts_match
    assert facts_match("Ich habe keinen Zugriff auf Ihre Abrechnungen.", "I han kei Zuegriff uf Ihri Abrächnige.")
    assert facts_match("Das zahlt die CSS nicht.", "Das zahlt d CSS nöd.")
    assert facts_match("Ich nehme auch an, dass sie zahlt.", "I nime-n-o aa, dass si zahlt.")
    assert facts_match("D CSS zahlt das nöd.", "Die CSS zahlt das nicht.")  # the eval's dialect -> Standard German rows
    assert not facts_match("Sie zahlen Selbstbehalt.", "Si zahled ke Selbstbehalt.")
    assert not facts_match("Das zahlt die CSS nicht.", "Das zahlt d CSS nöd, nie.")
    assert not facts_match("Sie zahlen weniger, wenn Ihr Kind minderjährig ist.", "Si zahled meh, wenn Ihres Chind minderjährig isch.")
    assert not facts_match("Die CSS nimmt das.", "D CSS nimmt das nöd.")
    assert not facts_match("Sie zahlen weder Franchise noch Selbstbehalt.", "Si zahled Franchise und Selbstbehalt.")
    assert facts_match("Sie zahlen weder Franchise noch Selbstbehalt.", "Si zahled weder Franchise no Selbstbehalt.")
    assert not facts_match("Sie zahlen 300 Franken.", "Si zahled weniger als 300 Franke.")
    assert not facts_match("Ich nehme das nicht.", "I nime das.")
    assert not facts_match("Das zahlt die CSS.", "Das zahlt d CSS nimme.")
    assert not facts_match("Das zahlt die CSS wieder.", "Das zahlt d CSS nimme.")
    assert facts_match("Die CSS zahlt das nicht mehr.", "D CSS zahlt das nimme.")
    assert not facts_match("Sie zahlen weniger Prämie und weniger Selbstbehalt.", "Si zahled weniger Prämie und meh Selbstbehalt.")


def test_weder_after_a_comparative_is_than_not_a_negation():
    """ "meh weder 300 Franke" is "mehr als 300 Franken": the dialect "weder" (also "wie", "als") after a
    comparative is no "not" when the source compares too. A "weniger" turned into "meh" is still refused."""
    from dialect_voice.guard import facts_match
    src = "Sie zahlen mehr als 300 Franken."
    for out in ("Si zahle meh weder 300 Franke.", "Si zahle meh wie 300 Franke.", "Si zahle meh als 300 Franke.",
                "Si zahle mee weder 300 Franke."):
        assert facts_match(src, out), out
        assert guarded_translate(lambda s, out=out: out, src).ok, out
    assert facts_match("Die Rechnung ist höher als 300 Franken.", "D Rächnig isch höcher weder 300 Franke.")
    assert facts_match("Sie zahlen weniger als 300 Franken.", "Si zahle weniger weder 300 Franke.")
    assert not facts_match("Sie zahlen weniger als 300 Franken.", "Si zahle meh weder 300 Franke.")  # reversed
    assert not guarded_translate(lambda s: "Si zahle meh weder 300 Franke.", "Sie zahlen weniger als 300 Franken.").ok
    assert not facts_match("Sie zahlen nicht mehr als 300 Franken.", "Si zahle meh weder 300 Franke.")  # "nicht" lost
    assert not facts_match(src, "Si zahle nid meh weder 300 Franke.")  # "nid" added
    assert not facts_match("Sie zahlen 300 Franken.", "Si zahle weder 300 Franke.")  # no comparison: still a "not"
    assert not facts_match("Sie zahlen mehr.", "Si zahle meh, weder d Franchise no de Sälbschtbehalt.")


def test_untranslated_german_tail():
    from dialect_voice.guard import copied_run, untranslated
    src = "Die Franchise ist der Betrag, den Sie jedes Jahr selbst an die Arztkosten bezahlen."
    half = "D Franchise isch dr Betrag, den Sie jedes Jahr selbst an die Arztkosten bezahlen."
    assert copied_run(src, half) == 10 and untranslated(src, half)
    # names and places are copied legitimately but stay short
    assert not untranslated("Die Filialen in Genf und London am 15. Januar.", "D Filiale z Genf und London am 15. Januar.")
    assert untranslated("Sie können das Formular online ausfüllen und direkt an uns senden.",
                        "Sie können das Formular online ausfüllen und direkt an uns senden.")
