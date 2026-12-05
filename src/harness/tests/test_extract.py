import json

from apertus_harness import normalize as nz
from apertus_harness.evals import field_correct
from apertus_harness.extract import Extractor, check_field
from apertus_harness.evidence import _ws


class Scripted:
    model = "scripted"

    def __init__(self, replies):
        self.replies, self.seen = list(replies), []

    def chat(self, messages, budget, **kw):
        from apertus_harness.client import ChatResult

        budget.charge_request()
        self.seen.append(messages)
        return ChatResult(self.replies.pop(0), [], {}, 0.0, "stop")


DOC = """RECHNUNG Nr. 2026-0412
Rechnungsdatum: 12. März 2026
Zahlbar bis: 11.04.2026
Kunde: Muster Bau AG, Riehenbach
Total netto CHF 1'250.00, MWST 8,1 %, Total brutto CHF 1'351.25"""

SCHEMA = {"invoice_number": {"type": "string", "description": "invoice number"},
          "invoice_date": {"type": "date", "description": "date of the invoice"},
          "due_date": {"type": "date", "description": "payment due date"},
          "total_gross": {"type": "number", "description": "total incl. VAT in CHF"},
          "vat_rate": {"type": "number", "description": "VAT percent"},
          "iban": {"type": "string", "description": "IBAN"}}


def test_dates_multilingual():
    assert nz.dates("le 1er janvier 1996") == ["1996-01-01"]
    assert nz.dates("12. März 2026 und 11.04.2026") == ["2026-04-11", "2026-03-12"] or \
        set(nz.dates("12. März 2026 und 11.04.2026")) == {"2026-03-12", "2026-04-11"}
    assert nz.dates("March 3, 2025") == ["2025-03-03"]
    assert nz.dates("31.02.2026") == []


def test_numbers_swiss():
    assert nz.to_number("CHF 1'351.25") == 1351.25
    assert nz.to_number("8,1 %") == 8.1
    assert 1250.0 in nz.numbers_in("CHF 1'250.–")


def test_check_field_value_must_be_in_quote():
    d = _ws(DOC)
    assert check_field(SCHEMA["total_gross"], 1351.25, "Total brutto CHF 1'351.25", d)[0] == "verified"
    st, _, why = check_field(SCHEMA["total_gross"], 1250, "Total brutto CHF 1'351.25", d)
    assert st == "unverified" and "quote" in why
    assert check_field(SCHEMA["due_date"], "2026-04-11", "Zahlbar bis: 11.04.2026", d)[0] == "verified"
    assert check_field(SCHEMA["invoice_date"], "2026-04-11", "Rechnungsdatum: 12. März 2026", d)[0] == "unverified"
    assert check_field(SCHEMA["iban"], "CH93 0076 2011", "IBAN CH93 0076 2011", d)[0] == "unverified"  # not in doc
    assert check_field(SCHEMA["iban"], None, None, d)[0] == "absent"


def test_extractor_repairs_then_nulls_unverifiable(tmp_path):
    first = {"invoice_number": {"value": "2026-0412", "quote": "RECHNUNG Nr. 2026-0412"},
             "invoice_date": {"value": "2026-04-11", "quote": "Zahlbar bis: 11.04.2026"},  # decoy date
             "due_date": {"value": "2026-04-11", "quote": "Zahlbar bis: 11.04.2026"},
             "total_gross": {"value": 1250, "quote": "Total netto CHF 1'250.00"},  # wrong field, quote supports value
             "vat_rate": {"value": 8.1, "quote": "MWST 8,1 %"},
             "iban": {"value": "CH12 3456", "quote": "IBAN CH12 3456"}}
    second = {"iban": {"value": None, "quote": None}}
    model = Scripted([json.dumps(first), json.dumps(second)])
    res = Extractor(model, trace_dir=str(tmp_path)).run(DOC, SCHEMA)
    v = res.values()
    assert v["invoice_number"] == "2026-0412" and v["vat_rate"] == 8.1 and v["iban"] is None
    assert res.fields["iban"].status == "absent" and res.repairs == 1 and res.requests == 2
    # quote-consistent but semantically wrong values are not caught by the check (documented limitation)
    assert v["total_gross"] == 1250


def test_field_correct():
    assert field_correct({"type": "number"}, "1'351.25", 1351.25)
    assert field_correct({"type": "date"}, "11.04.2026", "2026-04-11")
    assert field_correct({"type": "string"}, "Muster Bau AG, Riehenbach", "Muster Bau AG")
    assert not field_correct({"type": "string"}, "Muster", "Muster Bau AG")
    assert not field_correct({"type": "string"}, None, "x") and field_correct({"type": "string"}, None, None)


def test_number_formatting_slip_is_corrected():
    d = _ws(DOC)
    st, v, _ = check_field(SCHEMA["total_gross"], 135125, "Total brutto CHF 1'351.25", d)
    assert st == "verified" and v == 1351.25
    st, _, why = check_field(SCHEMA["total_gross"], 999, "Total brutto CHF 1'351.25", d)
    assert st == "unverified" and "1351.25" in why


def test_enum_field():
    spec = {"type": "enum", "options": ["fire", "water", "burglary"]}
    d = _ws("Nature du sinistre : vol par effraction (porte forcée). Only water damage reported.")
    assert check_field(spec, "Burglary", "vol par effraction", d)[:2] == ("quoted", "burglary")  # judgment
    assert check_field(spec, "theft", "vol par effraction", d)[0] == "unverified"
    assert check_field(spec, "fire", "Only water damage reported", d)[0] == "unverified"  # quote names another option
    spec["indicators"] = {"burglary": ["effraction", "Einbruch", "furto con scasso"]}
    assert check_field(spec, "burglary", "vol par effraction", d)[0] == "verified"


def test_boolean_contradiction_and_partial_numbers():
    d = _ws("Unfallversicherung: Nein. Selbstbehalt CHF 1'250.50, Rate 2.001, Total EUR 1.234,50")
    assert check_field({"type": "boolean"}, True, "Unfallversicherung: Nein", d)[0] == "unverified"
    assert check_field({"type": "boolean"}, False, "Unfallversicherung: Nein", d)[0] == "verified"
    assert check_field({"type": "number"}, 250.5, "250.50", d)[0] == "unverified"        # cut from 1'250.50
    assert check_field({"type": "number"}, 1250, "Selbstbehalt CHF 1'250", d)[0] == "unverified"  # cut decimals
    assert check_field({"type": "number"}, 2.005, "Rate 2.001", d)[0] == "unverified"
    assert check_field({"type": "number"}, -1250.5, "Selbstbehalt CHF 1'250.50", d)[0] == "unverified"
    assert check_field({"type": "number"}, 1234.5, "Total EUR 1.234,50", d)[:2] == ("verified", 1234.5)
    assert check_field({"type": "number"}, float("inf"), "Rate 2.001", d)[0] == "unverified"
    assert check_field({"type": "string"}, "2026-0412-B", "Rate 2.001", d)[0] == "unverified"


def test_failed_or_empty_output_earns_no_credit(tmp_path):
    from apertus_harness.client import ProviderError
    from apertus_harness.evals import run_extract_eval

    class Down:
        model = "down"

        def chat(self, *a, **k):
            raise ProviderError("offline")

    doc = tmp_path / "d.md"
    doc.write_text("Telefon: keine Angabe")
    case = {"id": "x", "doc": str(doc), "schema": {"phone": {"type": "string", "description": "phone"}},
            "expect": {"phone": None}}
    s = run_extract_eval(Down(), [case], "AC", str(tmp_path / "out"), workers=1)
    assert s["arms"]["A"]["correct"] == 0 and s["arms"]["C"]["operational_failures"] == 1
    res = Extractor(Scripted(["{}", "{}"]), trace_dir=str(tmp_path)).run(DOC, {"iban": SCHEMA["iban"]})
    assert res.fields["iban"].status == "missing"


def test_number_and_date_formats_from_review():
    assert nz.numbers_in("Total 1,250.50 USD") == [1250.5]
    assert nz.numbers_in("CHF1'250.00") == [1250.0]
    assert nz.numbers_in("Rechnungsdatum 01.03.2024, Betrag 12") == [12.0]
    assert nz.dates("1° marzo 2024") == ["2024-03-01"] and nz.dates("3. Jänner 2025") == ["2025-01-03"]
    assert nz.dates("12 sett. 2025") == ["2025-09-12"] and nz.dates("Batch March 3, 20261") == []
    d = _ws("Total CHF 125.00 inkl. MWST")
    assert check_field({"type": "number"}, 12, "Total CHF 12", d)[0] == "unverified"
    assert check_field({"type": "number"}, 1.25, "Total CHF 125.00", d)[0] == "unverified"
    assert check_field({"type": "number"}, 125, "x" * 301, d)[0] == "unverified"
    assert check_field({"type": "enum", "options": ["–", "fire"]}, "fire", "Total CHF 125.00", d)[0] in ("quoted", "verified")


def test_line_elision_null_strings_cents_slip(tmp_path):
    doc = ("Indirizzo di fatturazione:\nTicino SA\nUfficio acquisti\nVia Cantonale 18, 6900 Lugano\n\n"
           "N° de police : MEN-7741-2026\n\n2. Sinistre\nTotal TTC   CHF 1'832.30")
    d = _ws(doc)
    assert check_field({"type": "string"}, "Lugano", "Indirizzo di fatturazione:\nTicino SA\nVia Cantonale 18, 6900 Lugano", d)[0] == "verified"
    assert check_field({"type": "string"}, "MEN-7741-2026", "N° de police : MEN-7741-2026", d)[0] == "verified"
    assert check_field({"type": "number"}, 183230, "Total TTC   CHF 1'832.30", d)[:2] == ("verified", 1832.3)
    model = Scripted([json.dumps({"iban": {"value": "null", "quote": "null"}})])
    assert Extractor(model, trace_dir=str(tmp_path)).run(DOC, {"iban": SCHEMA["iban"]}).fields["iban"].status == "absent"
