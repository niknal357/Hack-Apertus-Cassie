import pytest

from dialect_voice.chunker import SentenceChunker, chunk_text


@pytest.mark.parametrize("step", [1, 2, 5, 1000])
def test_basic_split(step):
    t = "Ihre Franchise beträgt 300 Franken. Davon haben Sie 200 Franken bezahlt! Stimmt das? Gut."
    assert chunk_text(t, step) == [
        "Ihre Franchise beträgt 300 Franken.",
        "Davon haben Sie 200 Franken bezahlt!",
        "Stimmt das?",
        "Gut.",
    ]


@pytest.mark.parametrize("text", [
    "Der Selbstbehalt beträgt 10 % bzw. höchstens CHF 700 pro Jahr.",
    "Die Rechnung beträgt CHF 1'200 und die Franchise CHF 2’500.",
    "Der Zins liegt bei 0.05 und die Quote bei 3,5 Prozent.",
    "Das gilt z. B. für Arztbesuche, Labor usw. und auch für Spitex.",
    "Laut Art. 64 Abs. 2 KVG zahlen Sie ca. 10 Prozent selbst.",
    "Bitte rufen Sie Dr. Meier an, Tel. Nr. 061 123 45 67.",
    "Die Prämie inkl. Unfalldeckung gilt ab dem 1. Januar 2027.",
    "Die Frist endet am 31.12.2026 um Mitternacht.",
    "Das ist die 3. Säule der Vorsorge.",
    "Bezahlt wird zum 2. Mal in diesem Jahr.",
    "Die Rechnung vom 15. März wurde bezahlt.",
    "Sie zahlen CHF. 570 selbst.",
])
@pytest.mark.parametrize("step", [1, 3, 1000])
def test_no_false_split(text, step):
    assert chunk_text(text, step) == [text]


def test_list_numbering():
    t = "So rechnen wir:\n1. Die Franchise von 500 Franken zahlen Sie.\n2. Vom Rest zahlen Sie 10 Prozent.\n3. Den Rest zahlt die Kasse."
    assert chunk_text(t, 2) == [
        "So rechnen wir:",
        "1. Die Franchise von 500 Franken zahlen Sie.",
        "2. Vom Rest zahlen Sie 10 Prozent.",
        "3. Den Rest zahlt die Kasse.",
    ]


def test_list_at_stream_start():
    assert chunk_text("1. Die Franchise zahlen Sie. 2. Den Rest zahlt die Kasse.", 1) == [
        "1. Die Franchise zahlen Sie.", "2. Den Rest zahlt die Kasse."]


def test_number_then_sentence():
    assert chunk_text("Sie zahlen also 570. Die Kasse zahlt 630.", 1) == [
        "Sie zahlen also 570.", "Die Kasse zahlt 630."]


def test_waits_for_lookahead():
    c = SentenceChunker()
    assert c.feed("Bitte fragen Sie Dr.") == []
    assert c.feed(" Meier.") == []
    assert c.feed(" Danke") == ["Bitte fragen Sie Dr. Meier."]
    assert c.flush() == ["Danke"]


def test_quotes_and_ellipsis():
    assert chunk_text('Er sagte: «Das stimmt.» Dann ging er… Und kam zurück.', 1) == [
        'Er sagte: «Das stimmt.»', "Dann ging er…", "Und kam zurück."]


def test_usw_at_sentence_end():
    assert chunk_text("Labor, Röntgen usw. Danach zahlt die Kasse.", 1) == [
        "Labor, Röntgen usw.", "Danach zahlt die Kasse."]


def test_paragraph_break_without_punctuation():
    assert chunk_text("Kurz gesagt\n\nSie zahlen 570 Franken.", 1) == ["Kurz gesagt", "Sie zahlen 570 Franken."]


# ---- review fixes ------------------------------------------------------------------------
@pytest.mark.parametrize("text,want", [
    ("Sie zahlen 370.50. Die Kasse zahlt 630.", ["Sie zahlen 370.50.", "Die Kasse zahlt 630."]),
    ("Total 1'200.50. Danach nichts.", ["Total 1'200.50.", "Danach nichts."]),
    ("Das sind 2.5. Danach gut.", ["Das sind 2.5.", "Danach gut."]),
    ("Sie zahlen 300. 10 Prozent zahlt die Kasse.", ["Sie zahlen 300.", "10 Prozent zahlt die Kasse."]),
    ("Das war 2025. 2026 wird teurer.", ["Das war 2025.", "2026 wird teurer."]),
    ("Das steht im KVG. Die Kasse zahlt.", ["Das steht im KVG.", "Die Kasse zahlt."]),
    ("Sie zahlen 300 CHF. Die Kasse zahlt.", ["Sie zahlen 300 CHF.", "Die Kasse zahlt."]),
    ("Fragen Sie die AHV. Sie hilft.", ["Fragen Sie die AHV.", "Sie hilft."]),
    ("Das zahlt Ihre Frau. Sie ist versichert.", ["Das zahlt Ihre Frau.", "Sie ist versichert."]),
])
@pytest.mark.parametrize("step", [1, 4, 1000])
def test_review_splits(text, want, step):
    assert chunk_text(text, step) == want


@pytest.mark.parametrize("text", [
    "Beim 2. Arztbesuch zahlen Sie mehr.",
    "Beim 3. Termin zahlen Sie mehr.",
    "Ab dem 65. Altersjahr gilt das.",
    "Ab dem 1. Jan. 2027 gilt der neue Tarif.",
    "Am 1. 2. 2026 beginnt es.",
    "Dann ging er… und kam zurück.",
    "Sie zahlen CHF. 570 selbst.",
])
@pytest.mark.parametrize("step", [1, 3, 1000])
def test_review_no_split(text, step):
    assert chunk_text(text, step) == [text]


def test_overlength_prefers_comma():
    c = SentenceChunker(max_chars=60)
    text = "a" * 30 + ", " + "b " * 20
    out = c.feed(text)
    assert out and out[0].endswith(",")
