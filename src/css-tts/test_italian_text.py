"""Run: python test_italian_text.py  (plain asserts, prints OK)."""
import re
import sys

from italian_text import prepare, words

sys.stdout.reconfigure(encoding='utf-8')

for text, want in {
    # the sentences measured on the GPU (numbers as words: 3 % word errors, no number misheard)
    "La sua franchigia è di 300 franchi all'anno; può scegliere anche 2500 franchi.":
        "La sua franchigia è di trecento franchi all'anno; può scegliere anche duemilacinquecento franchi.",
    "Dopo la franchigia paga un'aliquota percentuale del 10%, al massimo 700 franchi all'anno.":
        "Dopo la franchigia paga un'aliquota percentuale del dieci per cento, al massimo settecento franchi all'anno.",
    "La fattura è di CHF 1'234.50, di cui la CSS rimborsa CHF 45.80.":
        'La fattura è di milleduecentotrentaquattro franchi e cinquanta centesimi, di cui la ci esse esse rimborsa quarantacinque franchi e ottanta centesimi.',
    "Il nuovo premio vale dal 1.1.2027; può disdire l'assicurazione di base entro il 30 novembre.":
        "Il nuovo premio vale dal primo gennaio duemilaventisette; può disdire l'assicurazione di base entro il trenta novembre.",
    'Nel 2027 i premi aumentano in media del 4,4%, in Ticino del 7,1%.':
        'Nel duemilaventisette i premi aumentano in media del quattro virgola quattro per cento, in Ticino del sette virgola uno per cento.',
    'In caso di emergenza chiami subito il 144.': 'In caso di emergenza chiami subito il centoquarantaquattro.',
    'Il servizio clienti risponde al numero 0844 277 277, dalle 8 alle 18.':
        'Il servizio clienti risponde al numero zero otto quattro quattro, due sette sette, due sette sette, dalle otto alle diciotto.',
    "La CSS applica la LAMal; i premi sono approvati dall'UFSP.":
        "La ci esse esse applica la Lamal; i premi sono approvati dall'u effe esse pi.",
    # what a model writes
    '**CHF 300.–** o 1.234,50 CHF, Fr. 1, 1 franco e 21 centesimi':
        'trecento franchi o milleduecentotrentaquattro franchi e cinquanta centesimi, un franco, un franco e ventuno centesimi',
    'franchigie da 300-2500 franchi, 10%-40%, 12.5 %':
        'franchigie da trecento a duemilacinquecento franchi, dieci per cento a quaranta per cento, dodici virgola cinque per cento',
    '1000 - 300 = 700': 'mille meno trecento uguale a settecento',
    'dal 1° gennaio 2027, il 2026-11-30, alle 17:30 o alle 08:00':
        'dal primo gennaio duemilaventisette, il trenta novembre duemilaventisei, alle diciassette e trenta o alle otto',
    'max. CHF 500, art. 25 lett. a e lit. b': 'massimo cinquecento franchi, articolo venticinque lettera a e lettera b',
    'CHF 1.5 milioni, 23 persone, 81 anni, ca. 200 franchi/anno ecc.':
        "uno virgola cinque milioni di franchi, ventitré persone, ottantuno anni, circa duecento franchi all'anno eccetera",
    "+41 58 277 77 77, su priminfo.ch o in myCSS": 'più quattro uno, cinque otto, due sette sette, sette sette, sette sette, su priminfo punto ci acca o in my ci esse esse',
    'Un attimo, ci penso.': 'Un attimo, ci penso.',
    # elision, "1" before a noun, bare 300.–, millions of francs, ordinals
    'CHF 380, 108 franchi, CHF 288.80': 'trecentottanta franchi, centotto franchi, duecentottantotto franchi e ottanta centesimi',
    "1 franchigia, 1 anno, 1 ora, 1 sconto, 1 problema, 1 assicurazione, 1 franco e 1 centesimo, 1 per cento, 1 a 3":
        "una franchigia, un anno, un'ora, uno sconto, un problema, un'assicurazione, un franco e un centesimo, uno per cento, uno a tre",
    'costa 300.–, sono 1\'000\'000 franchi': 'costa trecento franchi, sono un milione di franchi',
    '2° pilastro, 3ª fattura, 3a fattura, 21° anno, 23º, 11a volta, nel pilastro 3a':
        'secondo pilastro, terza fattura, terza fattura, ventunesimo anno, ventitreesimo, undicesima volta, nel pilastro tre a',
    # article sub-numbers stay cardinal, real ordinals around them stay ordinal
    'art. 64a LAMal, art. 12a OPre, Art. 38a e 39a OAMal, art. 12a cpv. 1, la 1a rata, la 3ª rata':
        'articolo sessantaquattro a Lamal, articolo dodici a OPre, articolo trentotto a e trentanove a OAMal, articolo dodici a capoverso uno, la prima rata, la terza rata',
    # a bare run of more than 6 digits is a reference, read digit by digit; a separated one is an amount
    "polizza 87654321, CHF 1'250'000, 1.250.000 franchi, 1.250.000 persone, 654321":
        'polizza otto sette sei cinque quattro tre due uno, un milione duecentocinquantamila franchi, un milione duecentocinquantamila franchi, un milione duecentocinquantamila persone, seicentocinquantaquattromilatrecentoventuno',
    # a grouped number keeps its decimals without a currency word too
    "1'250.50, 5'000.00, 1.234,50": 'milleduecentocinquanta virgola cinque zero, cinquemila virgola zero zero, milleduecentotrentaquattro virgola cinque zero',
    # a plain space groups thousands too, but only before exactly three digits
    '2 500 franchi, CHF 1 250.50, 1 250,50 CHF, 10 000 000':
        'duemilacinquecento franchi, milleduecentocinquanta franchi e cinquanta centesimi, milleduecentocinquanta franchi e cinquanta centesimi, dieci milioni',
    'Art. 64 2 500, nel 2026 300 persone, 1 2 3':
        'articolo sessantaquattro duemilacinquecento, nel duemilaventisei trecento persone, uno due tre',
}.items():
    got = prepare(text)
    assert got == want, f'\n got: {got!r}\nwant: {want!r}'
    assert prepare(got) == got  # nothing left to change

assert [words(n) for n in (1, 21, 23, 28, 100, 108, 1000, 1998, 2026, 10**6, 2_500_000)] == [
    'uno', 'ventuno', 'ventitré', 'ventotto', 'cento', 'centotto', 'mille', 'millenovecentonovantotto', 'duemilaventisei',
    'un milione', 'due milioni cinquecentomila']
assert len({words(n) for n in range(20000)}) == 20000  # no two numbers sound the same
for n in range(2, 12000, 7):  # an amount is never read as a date, a time or a decimal
    for form in (f'CHF {n}', f"CHF {n:,}".replace(',', "'"), f'{n} franchi', f"{n:,} franchi".replace(',', '.')):
        assert prepare(form) == f'{words(n)} franchi', form
assert prepare('3. pilastro è facoltativo.') == 'Terzo pilastro è facoltativo.'  # a lone "3." is not a list marker
assert prepare('1. Franchigia\n2. Aliquota') == 'Franchigia. Aliquota.'
assert not re.search(r'\d', prepare('Tra il 1.1.2026 e il 31.12.2026 ha pagato CHF 3\'456.05 (il 12,5% di 27\'648.40).'))

print('OK')
