"""Run: python test_french_text.py  (plain asserts, prints OK)."""
import sys

from engine import split_sentences
from french_text import ordinal, prepare, words

sys.stdout.reconfigure(encoding='utf-8')

for text, want in {
    # the code's own sentences
    "Au total, vous payez 370 francs, et l'assurance prend en charge 630 francs.":
        "Au total, vous payez trois cent septante francs, et l'assurance prend en charge six cent trente francs.",
    'Si cela pourrait être une urgence, appelez tout de suite le 144.': 'Si cela pourrait être une urgence, appelez tout de suite le cent quarante-quatre.',
    'une franchise de 300, 500, 1000, 1500, 2000 ou 2500 francs.': 'une franchise de trois cents, cinq cents, mille, mille cinq cents, deux mille ou deux mille cinq cents francs.',
    "pour le 1er janvier. Jusqu'au 30 novembre 2026 ou au 31 décembre 2026.":
        "pour le premier janvier. Jusqu'au trente novembre deux mille vingt-six ou au trente et un décembre deux mille vingt-six.",
    "soit 18 francs 04. Sur les 480 francs 35, 10 pour cent de quote-part": 'soit dix-huit francs et quatre centimes. Sur les quatre cent quatre-vingts francs et trente-cinq centimes, dix pour cent de quote part',
    'au 0844 277 277. Kids Line : 0800 444 333.': 'au zéro huit quatre quatre, deux sept sept, deux sept sept. Kids Line: zéro huit zéro zéro, quatre quatre quatre, trois trois trois.',
    'sur bag.admin.ch et sur priminfo.ch.': 'sur B, A, G point admin point C H et sur priminfo point C H.',
    "jusqu'à 8 semaines, dès la 13e semaine, 1 semaine, 21 semaines et 21 jours": "jusqu'à huit semaines, dès la treizième semaine, une semaine, vingt et une semaines et vingt et un jours",
    # what a model writes
    "**CHF 1'200** moins CHF 1’234.50, 300 CHF ou CHF 300.–": 'mille deux cents francs moins mille deux cent trente-quatre francs et cinquante centimes, trois cents francs ou trois cents francs',
    'Vous payez 1 275,50 francs, 1 275 francs ou 1.275 francs.':
        'Vous payez mille deux cent septante-cinq francs et cinquante centimes, mille deux cent septante-cinq francs ou mille deux cent septante-cinq francs.',
    '10 % de 370 fr. par an, 12,5 %. Au plus 700 fr. Ensuite rien.': 'dix pour cent de trois cent septante francs par an, douze virgule cinq pour cent. Au plus sept cents francs. Ensuite rien.',
    '0 franc, 1 franc, 2 francs, CHF 1,5 million, CHF 2000000': 'zéro franc, un franc, deux francs, un virgule cinq million de francs, deux millions de francs',
    '300-2500 francs, 10%-40%, CHF 300/an': 'trois cents à deux mille cinq cents francs, dix pour cent à quarante pour cent, trois cents francs par an',
    '1000 - 300 = 700': 'mille moins trois cents égale sept cents',
    'le 30.11.2026, le 01.01.2027 et le 2026-12-31': 'le trente novembre deux mille vingt-six, le premier janvier deux mille vingt-sept et le trente et un décembre deux mille vingt-six',
    'p. ex. let. a, art. 64 al. 2 LAMal, art. 104a, env. 5, etc.': 'par exemple lettre a, article soixante-quatre alinéa deux de la LAMal, article cent quatre a, environ cinq, et cetera.',
    'de 8h à 17h30, à 08:00, à 1 h et à 21 h': 'de huit heures à dix-sept heures trente, à huit heures, à une heure et à vingt et une heures',
    'Voici :\n- la franchise\n- la quote-part': 'Voici: la franchise. la quote part.',
    'Un instant, je réfléchis.': 'Un instant, je réfléchis.',
    # a bare run of more than 6 digits is a reference, read digit by digit; a separated one is an amount
    "Police 87654321, CHF 1'250'000, 1 250 000 francs, 1'250'000 personnes, 123456":
        'Police huit sept six cinq quatre trois deux un, un million deux cent cinquante mille francs, un million deux cent cinquante mille francs, un million deux cent cinquante mille personnes, cent vingt-trois mille quatre cent cinquante-six',
}.items():
    got = prepare(text)
    assert got == want, f'\n got: {got!r}\nwant: {want!r}'
    assert prepare(got) == got  # nothing left to change

assert split_sentences(prepare("« Oui, c'est possible. » M. Dupont paie 10 %, p. ex. 20 francs.")) == \
    ["Oui, c'est possible.", 'Monsieur Dupont paie dix pour cent, par exemple vingt francs.']
assert [words(n) for n in (0, 17, 21, 71, 80, 81, 91, 99, 100, 200, 201, 1000, 1001, 80000, 200000, 2000000)] == [
    'zéro', 'dix-sept', 'vingt et un', 'septante et un', 'quatre-vingts', 'quatre-vingt-un', 'nonante et un', 'nonante-neuf', 'cent', 'deux cents',
    'deux cent un', 'mille', 'mille un', 'quatre-vingt mille', 'deux cent mille', 'deux millions']
assert [ordinal(n) for n in (1, 2, 4, 5, 9, 11, 21, 30, 80, 100, 200)] == 'premier deuxième quatrième cinquième neuvième onzième'.split() + ['vingt et unième', 'trentième', 'quatre-vingtième', 'centième', 'deux centième']
assert len({words(n) for n in range(20000)}) == 20000  # no two numbers sound the same
for n in range(0, 12000, 7):  # every way to write an amount
    for form in (f'CHF {n}', f"CHF {n:,}".replace(',', "'"), f'{n} francs', f'{n:,} francs'.replace(',', ' '), f'{n:,} fr.'.replace(',', '.')):
        assert prepare(form).rstrip('.') == f"{words(n)} franc{'' if n < 2 else 's'}", form
assert prepare('3. pilier est facultatif.') == 'Troisième pilier est facultatif.'  # a lone "3." is not a list marker
assert prepare('1. Franchise\n2. Prime') == 'Franchise. Prime.'

print('OK')
