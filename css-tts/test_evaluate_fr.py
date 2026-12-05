"""Run: python -m pytest test_evaluate_fr.py  (offline: no server, no Whisper). Needs jiwer, numpy, scipy, else skipped.
Closes the loop between french_text.prepare() (what is spoken) and eval/evaluate.py's French checks (what counts as heard right)."""
import re
import sys
from pathlib import Path

import pytest

for mod in ('jiwer', 'numpy', 'scipy'):
    pytest.importorskip(mod)
sys.path.insert(0, str(Path(__file__).parent / 'eval'))
import evaluate as ev  # noqa: E402
from french_text import prepare  # noqa: E402


@pytest.mark.parametrize('key', ev.FRENCH)
def test_spoken_words_count_as_heard_right(key):
    display = ev.FRENCH[key]
    s = ev.score(display, prepare(display), 'fr')  # a recogniser that heard exactly the spoken words
    assert s['amounts'] and not s['missing'], (prepare(display), s)
    assert s['kw_ok'] and s['neg_ok']
    assert (s['n_amt'] > 0) == bool(re.search(r'\d', display))


def test_expected_amounts():  # what a silent clip misses = everything the check expects
    for key, want in {'seventies': ['371', '75'], 'eighties': ['1280', '80'], 'cents': ['18', '5'], 'refund': ['1234', '15', '2027', '50'],
                      'date_numeric': ['2026', '31'], 'opening_hours': ['17', '30', '8'], 'phone_doctor': ['0582771111'], 'emergency': ['144'],
                      'franchise_list': ['1000', '1500', '2000', '2500', '300', '500'], 'rebate': ['12', '5']}.items():
        assert ev.score(ev.FRENCH[key], '', 'fr')['missing'] == want, key


def test_digits_as_whisper_writes_them():
    for display, heard in {
        ev.FRENCH['calc_370']: "Pour une facture de 1 000 francs et une franchise de 300 francs, vous payez 370 francs et l'assurance prend en charge 630 francs.",
        ev.FRENCH['eighties']: 'Le décompte indique un montant de 1280,80 francs.',
        ev.FRENCH['seventies']: 'Votre prime mensuelle est de 371 francs 75.',
        ev.FRENCH['refund']: "Nous vous remboursons 1 234,50 francs d'ici le 15 janvier 2027.",
        ev.FRENCH['opening_hours']: 'Notre service client est joignable de 8 h à 17 h 30.',
        ev.FRENCH['date_words']: 'La nouvelle prime est valable dès le premier janvier 2027.',
        ev.FRENCH['phone_service']: 'Pour toute question, appelez-nous au 08 44 27 72 77.',
        ev.FRENCH['phone_doctor']: "En dehors des heures d'ouverture, le conseil médical répond au 058 277 1111.",
        ev.FRENCH['nineties']: 'Il reste quatre-vingt-quinze francs à payer sur la facture de mille cent quatre-vingt-dix francs.',
    }.items():
        s = ev.score(display, heard, 'fr')
        assert s['amounts'], (heard, s['missing'])


def test_wrong_amount_or_phone_fails_and_is_named():
    s = ev.score(ev.FRENCH['calc_370'], "Pour une facture de 1000 francs et une franchise de 300 francs, vous payez 307 francs et l'assurance prend en charge 630 francs.", 'fr')
    assert not s['amounts'] and s['missing'] == ['370']
    s = ev.score(ev.FRENCH['phone_service'], 'Pour toute question, appelez-nous au 0844 277 377.', 'fr')
    assert not s['amounts'] and s['missing'] == ['0844277277']
    for heard in ('appelez-nous au 0844 277 2777.', 'appelez-nous au 00844 277 277.'):  # a digit too many is not the number
        assert not ev.score(ev.FRENCH['phone_service'], heard, 'fr')['amounts'], heard
    for key, heard in {'date_numeric': "Vous pouvez changer de franchise jusqu'au 31 novembre 2026.",
                       'deadline': 'La résiliation doit nous parvenir au plus tard le 30 décembre.'}.items():
        assert not ev.score(ev.FRENCH[key], heard, 'fr')['kw_ok'], heard  # wrong month
    s = ev.score(ev.FRENCH['not_covered'], "L'assurance de base rembourse les lunettes des adultes, et un médicament hors liste est pris en charge.", 'fr')
    assert not s['neg_ok']


def test_german_scoring_unchanged():
    # same verdicts as the recorded run in eval/results_css-lu_before-levelling.txt (franchise_explained s1)
    display = 'Erwachsene wählen 300, 500, 1000, 1500, 2000 oder 2500 Franken. Für Kinder ist sie 0 Franken, wählbar bis 600 Franken.'
    s = ev.score(display, 'Erwachsene wählen dreihundert, fünfundertausend, fünfzehnhundert, zweitausend oder zweitausendfünfhundert Franken. '
                          'Für Kinder ist sie null Franken wählbar bis sechshundert Franken.')
    assert s['missing'] == ['1000', '500'] and not s['amounts']
    assert ev.score(display, "Erwachsene wählen 300, 500, 1'000, 1'500, 2'000 oder 2'500 Franken. Für Kinder sind 0 Franken wählbar bis 600 Franken.")['amounts']
    assert ev.score('Sie zahlen 370 Franken, keine Prämie.', 'Sie zahlen dreihundertsiebzig Franken, keine Prämie.') == \
        ev.score('Sie zahlen 370 Franken, keine Prämie.', 'Sie zahlen dreihundertsiebzig Franken, keine Prämie.', 'de')
