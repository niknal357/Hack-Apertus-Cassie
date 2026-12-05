"""Run: python test_english_text.py  (plain asserts, prints OK)."""
import re
import sys

from english_text import ordinal, prepare, words, year

sys.stdout.reconfigure(encoding='utf-8')

for text, want in {
    # the code's own sentences
    'If this could be an emergency, call 144 right away.': 'If this could be an emergency, call one, four, four right away.',
    'So you pay the 65.50 francs yourself.': 'So you pay the sixty-five francs and fifty centimes yourself.',
    'Of the 480 francs 35, the insurer covers 162 francs 31.':
        'Of the four hundred eighty francs and thirty-five centimes, the insurer covers one hundred sixty-two francs and thirty-one centimes.',
    'a 10 percent co-payment, which is 18 francs 04.': 'a ten percent co-payment, which is eighteen francs and four centimes.',
    'Adults can choose 300, 500, 1000, 1500, 2000 or 2500 francs.':
        'Adults can choose three hundred, five hundred, one thousand, fifteen hundred, two thousand or two thousand five hundred francs.',
    'until 31 December 2026, from week 13': 'until the thirty-first of December twenty twenty-six, from week thirteen',
    'up to about 2010 francs a year, the 300-franc one.': 'up to about two thousand ten francs a year, the three hundred-franc one.',
    'a higher deductible for 2027': 'a higher deductible for twenty twenty-seven',
    'at bag.admin.ch and at www.priminfo.ch.': 'at B, A, G dot admin dot C H and at priminfo dot C H.',
    # what a model writes
    "**CHF 1'200** minus CHF 1,234.50, 300 CHF or CHF 300.–": 'twelve hundred francs minus one thousand two hundred thirty-four francs and fifty centimes, three hundred francs or three hundred francs',
    'You pay 10% of CHF 370.5.': 'You pay ten percent of three hundred seventy francs and fifty centimes.',
    '1 franc, 1 Swiss franc, 2000 Swiss francs, CHF 1.5 million': 'one franc, one Swiss franc, two thousand Swiss francs, one point five million francs',
    '300-2500 francs, 10%-40%, 12.5 %': 'three hundred to two thousand five hundred francs, ten percent to forty percent, twelve point five percent',
    '1000 - 300 = 700': 'one thousand minus three hundred equals seven hundred',
    'on 1 January, the 1st of January, November 30, 2026 and 30.11.2026':
        'on the first of January, the first of January, the thirtieth of November twenty twenty-six and the thirtieth of November twenty twenty-six',
    'max. CHF 500 under Art. 25 lit. a': 'maximum five hundred francs under article twenty-five letter a',
    'the 13th week, e.g. Art. 104a of the Kay Vee Gee':'the thirteenth week, for example article one hundred four a of the Kay Vee Gee',
    '144 francs, 143.50 francs, 117 % and 1,144 people': 'one hundred forty-four francs, one hundred forty-three francs and fifty centimes, one hundred seventeen percent and one thousand one hundred forty-four people',
    '0844 277 277 (8am-6pm), +41 58 277 77 77, 24/7':
        'zero eight four four, two seven seven, two seven seven, eight AM to six PM, plus four one, five eight, two seven seven, seven seven, seven seven, twenty-four seven',
    'at 08:00 or 17:30 in myCSS': "at eight o'clock or seventeen thirty in my CSS",
    'May 300 francs be paid in March 2027?': 'May three hundred francs be paid in March twenty twenty-seven?',
    'Let me think for a second.': 'Let me think for a second.',
    # a bare run of more than 6 digits is a reference, read digit by digit; a separated one is an amount
    "policy 87654321, CHF 1'250'000, 1,250,000 francs, 1,250,000 people, 123456":
        'policy eight seven six five four three two one, one million two hundred fifty thousand francs, one million two hundred fifty thousand francs, one million two hundred fifty thousand people, one hundred twenty-three thousand four hundred fifty-six',
}.items():
    got = prepare(text)
    assert got == want, f'\n got: {got!r}\nwant: {want!r}'
    assert prepare(got) == got  # nothing left to change

assert [ordinal(n) for n in (1, 2, 3, 5, 8, 9, 12, 20, 21, 30)] == 'first second third fifth eighth ninth twelfth twentieth twenty-first thirtieth'.split()
assert [year(n) for n in (1900, 1996, 2000, 2005, 2010, 2026)] == ['nineteen hundred', 'nineteen ninety-six', 'two thousand', 'two thousand five', 'twenty ten', 'twenty twenty-six']
assert len({words(n) for n in range(20000)}) == 20000  # no two numbers sound the same
for n in range(0, 12000, 7):  # an amount is never read as a year, a short number or a date
    for form in (f'CHF {n}', f"CHF {n:,}".replace(',', "'"), f'{n} francs', f'{n:,} francs'):
        assert prepare(form) == f"{words(n)} franc{'' if n == 1 else 's'}", form

assert prepare('The deductible is 1 500 francs.') == 'The deductible is fifteen hundred francs.'
assert prepare('CHF 10 000 per year') == 'ten thousand francs per year'
assert prepare('In 2026 300 people') == 'In twenty twenty-six three hundred people'
assert prepare('3. pillar is voluntary.') == 'Third pillar is voluntary.'  # a lone "3." is not a list marker
assert prepare('1. Deductible\n2. Excess') == 'Deductible. Excess.'

print('OK')
