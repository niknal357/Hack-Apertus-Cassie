import pytest

from dialect_voice.numparse import amount_value, diff, numbers


def N(s):
    return dict(numbers(s))


def test_dates_split_and_keep_zeros():
    assert N("am 31.10.2026") == {"31": 1, "10": 1, "2026": 1}
    assert N("am 01.10.2026") == {"01": 1, "10": 1, "2026": 1}
    assert numbers("31.10.2026") != numbers("31.1.2026")
    assert N("Termin 1.3.2024") == {"1": 1, "3": 1, "2024": 1}


def test_leading_zeros_and_phone_numbers():
    assert N("0844 277 277") == {"0844": 1, "277": 2}
    assert N("Tel. 061 123 45 67") == {"061": 1, "123": 1, "45": 1, "67": 1}
    assert N("Vorwahl 058") == {"058": 1}


@pytest.mark.parametrize("text,num", [("Säule 3a", "3"), ("am 11i", "11"), ("um 14h", "14"),
                                      ("50mg", "50"), ("5x", "5"), ("Covid-19", "19")])
def test_digit_boundaries(text, num):
    assert N(text) == {num: 1}


def test_am_11i_matches_um_11_uhr():
    assert numbers("am 11i") == numbers("um 11 Uhr")


@pytest.mark.parametrize("text", ["1'200", "1’200", "1ʼ200", "1 200", "1 200", "1 200", "1 200",
                                  "1.200", "1200"])
def test_thousands(text):
    assert N(f"Total {text} Franken") == {"1200": 1}


@pytest.mark.parametrize("text,val", [("1'200.50", "1200.5"), ("1.200,50", "1200.5"), ("1 200,50", "1200.5"),
                                      ("3,5", "3.5"), ("1,250", "1.25"), ("0.05", "0.05"), ("0,05", "0.05"),
                                      ("12.50", "12.5"), ("0.050", "0.05"), ("1'000'000", "1000000"),
                                      ("1.200.000", "1200000")])
def test_decimals(text, val):
    assert N(text) == {val: 1}


def test_sign_preserved():
    assert N("-300") == {"-300": 1}
    assert N("Saldo −300") == {"-300": 1}
    assert numbers("-300") != numbers("300")
    assert N("1990-2000") == {"1990": 1, "2000": 1}


def test_placeholders_ignored_and_dash_amounts():
    assert N("⟦1⟧ und ⟦12⟧") == {}
    assert N("Fr. 5.– und 12.-") == {"5": 1, "12": 1}


def test_sentence_final_decimal():
    assert N("Sie zahlen 370.50.") == {"370.5": 1}


def test_diff_counts_inserted():
    missing, inserted = diff("Sie zahlen 300 Franken.", "Si zahle 300 Franke, 10 Prozänt.")
    assert not missing and inserted == {"10": 1}
    missing, inserted = diff("Sie zahlen 300 und 10.", "Si zahle 300.")
    assert missing == {"10": 1} and not inserted


def test_amount_value():
    assert amount_value("1'200.50") == ("1200", "50")
    assert amount_value("1200.5") == ("1200", "50")
    assert amount_value("1 200") == ("1200", "")
    assert amount_value("31.10.2026") is None
