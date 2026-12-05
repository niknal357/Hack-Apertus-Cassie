"""Number words of the dialects for the voice, no model needed. Run: ./.venv/Scripts/python test_dialect.py (or pytest)."""
import sys
from pathlib import Path

from dialect import CODES, number_words, spec, spell_numbers

sys.path.append(str(Path(__file__).resolve().parents[2] / "css-tts"))
from dialect_text import prepare  # noqa: E402  css-tts's text layer, which the spelled sentence goes through next


def test_1500_is_said_as_fifteen_hundred_in_every_dialect():
    # "tuusigfüfhundert" was misheard in 11 of 28 takes, "füfzähhundert" in none (css-tts/eval/results.txt)
    for d, want in {"bs": "fufzähhundert", "lu": "füfzähhondert", "be": "füfzähhundert", "ag": "füfzähhundert",
                    "gr": "füfzehahundert", "sg": "füfzähhundert", "vs": "fufzähundert"}.items():
        assert number_words(1500, d) == want, d
    # Zurich has no table: the digits reach css-tts, which says them the same way
    for d, want in {"bs": "fufzähhundert", "zh": "füfzähhundert"}.items():
        assert prepare(spell_numbers("D Franchise isch 1500 Franke.", d)) == f"D Franchise isch {want} Franke.", d


def test_every_hundred_from_1100_to_1900_from_the_dialects_own_table():
    for d, words in {
            "bs": "elfhundert zwölfhundert dreizähhundert vierzähhundert fufzähhundert sächzähhundert sibzähhundert achtzähhundert nünzähhundert",
            "lu": "elfhondert zwölfhondert driizähhondert vierzähhondert füfzähhondert sächzähhondert sebezähhondert achzähhondert nüünzähhondert",
            "be": "eufhundert zwöufhundert drizähhundert vierzähhundert füfzähhundert sächzähhundert sibezähhundert achtzähhundert nünzähhundert",
    }.items():
        for h, w in enumerate(words.split(), 11):
            assert number_words(h * 100, d) == w, (d, h)
            assert spell_numbers(f"{h * 100} Franke", d) == w + " Franke", (d, h)


def test_other_numbers_and_years_stay():
    for d, words in {"bs": ["tuusig", "tuusignünenünzig", "fufzähhundertfufzig", "nünzähhundertnünenünzig", "zweituusig"],
                     "lu": ["tuusig", "tuusignüünenüünzg", "füfzähhondertfüfzg", "nüünzähhondertnüünenüünzg", "zwöituusig"],
                     "be": ["tuusig", "tuusignünenünzg", "füfzähhundertfüfzg", "nünzähhundertnünenünzg", "zwöituusig"]}.items():
        assert [number_words(n, d) for n in (1000, 1099, 1550, 1999, 2000)] == words, d
    assert spell_numbers("seit 1996", "be") == "seit nünzähhundertsächsenünzg"
    assert spell_numbers("seit 1996", "lu") == "seit nüünzähhondertsächsenüünzg"


def test_no_two_numbers_sound_the_same():
    for d in CODES:
        if spec(d)["numbers"]:
            assert len({number_words(n, d) for n in range(10000)}) == 10000, d


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
    print("dialect number words: ok")
