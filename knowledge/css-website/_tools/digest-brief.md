# Brief for digest writers (read this fully before you start)

## What this is for

We are building a voicebot for the Hack Apertus hackathon (challenge partner: CSS, the Swiss health
insurer). The bot answers spoken customer questions about health insurance with sources. It needs
the public knowledge from the CSS website (www.css.ch) inside *our* product.

The whole public website was crawled on 4 Dec 2026 into this folder:

- `pages/<lang>/…/*.md`: one Markdown file per web page (de, fr, it, en). Each file starts with a
  front matter block: `url`, `title`, `breadcrumb`, `description`, `lastmod` (date CSS last changed
  the page), `alternates` (same page in other languages), `pdfs` (PDFs the page links to), `words`.
- `pdfs/<lang>/documents/…/*.md`: text of the PDFs the pages link to. A PDF at
  `https://www.css.ch/content/dam/css/de/documents/x/y.pdf` is stored as `pdfs/de/documents/x/y.md`.
  Some PDFs may be missing (conversion still running or failed); skip those and say so.
- `manifest.jsonl`: one JSON line per page (url, title, lang, file, words, lastmod).

Your job: read one topic area completely and write **one digest file** in `topics/`. The digest is
what a developer and the bot's knowledge base are built from, so it must be exact and traceable.

## Rules

1. **Write in German** (Standard German, Swiss spelling: "ss" instead of "ß"). Keep CSS's own terms
   and product names exactly as they appear. Do not translate anything into English.
2. **Only use what is in the local files.** No outside knowledge, no web access (unless your task
   says otherwise). If you add something you know from elsewhere, mark it `(nicht von css.ch)`.
   Never invent a number, a deadline, a phone number or a URL.
3. **Read every assigned page in full**, not just titles. Also read the PDFs those pages link to
   when they are present locally and relevant (product sheets, conditions, fact sheets).
4. **Every fact carries its source**: a Markdown link to the css.ch URL from the page's front
   matter, e.g. `([Kostenbeteiligung](https://www.css.ch/de/…/kostenbeteiligung.html))`. For PDFs
   link the PDF URL. Amounts, percentages, deadlines, ages and phone numbers must be copied exactly.
5. **Date everything that depends on a year.** Say which year a number is valid for if the page
   says so; otherwise give the page's `lastmod` date.
6. Use the German pages as the basis. Look at fr/it/en only if your task says so.
7. Do not edit anything outside your own digest file. Do not delete files.
8. No marketing tone. Plain, short sentences. Tables where they help (products, amounts, deadlines).

## Structure of the digest file

```markdown
# <Thema>

> Stand: css.ch, abgerufen am 4.12.2026. Grundlage: <n> Seiten, <m> PDFs. Erstellt von <model>.

## Kurzüberblick
5 bis 10 Zeilen: was das Thema umfasst und was für einen Kunden das Wichtigste ist.

## Fakten
Nach Unterthema gegliedert (### Überschriften). Zahlen, Bedingungen, Fristen, Leistungen, Ausschlüsse,
jeweils mit Quelle. Tabellen für Produkte/Beträge. Vollständig statt knapp: lieber ein Fakt zu viel.

## Typische Kundenfragen
15 bis 40 Fragen, so wie ein Kunde sie am Telefon in Alltagssprache stellt, jeweils mit einer
kurzen, korrekten Antwort (2 bis 5 Sätze) und Quelle. Format:

**F: …?**
A: … ([Quelle](url))

## Abläufe und nächste Schritte
Wie erledigt der Kunde etwas: Kanal (myCSS, Formular, Telefon, Agentur), Fristen, nötige Unterlagen, Link.

## Hinweise für den Bot (Leitplanken)
- Stellen, die wie eine persönliche Empfehlung, medizinischer Rat oder Werbung klingen und die der
  Bot nicht als eigene Empfehlung wiedergeben darf (mit Zitat und Quelle).
- Fragen, die nur mit persönlichen Vertrags- oder Gesundheitsdaten beantwortbar sind → Übergabe an
  welchen CSS-Kanal?

## Widersprüche, veraltete oder unklare Stellen
Was sich zwischen Seiten widerspricht, offensichtlich veraltet ist (Jahreszahl), oder fehlt.
Jeweils mit beiden Quellen.

## Quellenverzeichnis
Tabelle aller gelesenen Seiten und PDFs: Titel | URL | lastmod | lokale Datei.
```

## When you are done

Reply with at most 10 lines: the file you wrote, how many pages and PDFs you read, how many facts
and questions it contains, and the three most important things a bot builder should know from it
(including anything surprising, contradictory or outdated).
