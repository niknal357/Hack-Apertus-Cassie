# SRF Swiss German audio catalogue

Snapshot date: 4 December 2026. I fetched RSS XML only. I did not download audio files.

## Summary

- The strongest current SRF dialect sources are *Dini Mundart – Schnabelweid* (46.8 hours) and *Zytlupe* (5.3 hours); the separate *Dini Mundart* feed adds 28.0 archived hours through December 2025. ([Schnabelweid RSS](https://www.srf.ch/feed/podcast/sd/a024166b-33e6-442a-95a5-df8fe81a8900.xml), [Zytlupe RSS](https://www.srf.ch/feed/podcast/sd/559c77ea-ad8d-4acc-940c-da4c368fc016.xml), [Dini Mundart RSS](https://www.srf.ch/feed/podcast/sd/4d5cd1f9-2222-4fba-8671-2e3c6284ba3d.xml))
- For insurer and health language, prioritize *Ratgeber* and *Espresso*; both are short, current feeds with insurance and health episodes. ([Ratgeber](https://www.srf.ch/audio/ratgeber), [Espresso](https://www.srf.ch/audio/espresso))
- Wallis and Graubünden need extra sourcing: Radio Rottu’s indexed podcast is old, while Radio Grischa has current local interviews but no RSS URL surfaced on its publisher site. ([RRO podcast listing](https://podcasts.apple.com/ch/podcast/rro-ch-audio-podcast/id192571355), [Grischa Talk](https://radiogrischa.ch/sendungen/grischa-talk?page=0))

## Method and limits

I used the RSS link embedded in each SRF show page. I counted `<item>` records and summed `itunes:duration`. “Typical length” is the median duration. Hours are rounded to one decimal place. The date range is the oldest and newest `pubDate` in the feed snapshot. The full calculations are in the [CSV](<B-files/feed_metadata.csv>) and [JSON](<B-files/feed_metadata.json>). The [probe script](<B-files/probe_srf_feeds.py>) and raw XML files are in `B-files/`. See [external probe notes](<B-files/external_probe_notes.md>) for non-SRF radio feed checks.

The RSS item counts cover the current feed window.

For every fetched SRF feed below, the XML has a short description/subtitle and no transcript tag. These blurbs are not transcripts. SRF episode pages sometimes add written story text. That text is selective and is not consistently verbatim. The subtitle field in the RSS is not a caption track. ([SRF podcast help](https://www.srf.ch/website-und-apps-audios-videos-und-podcasts))

## SRF feed inventory

| Show page · RSS | Likely dialect and speaker variety | Current feed snapshot: items · median · hours · date span | Health / insurance fit | Text in feed |
|---|---|---:|---|---|
| [Dini Mundart](https://www.srf.ch/audio/dini-mundart) · [RSS](https://www.srf.ch/feed/podcast/sd/4d5cd1f9-2222-4fba-8671-2e3c6284ba3d.xml) | Explicit Swiss German and dialect talk; recurring SRF Mundart editors and changing guests. Medium to high variety across episodes. | 49 · 33:54 · 28.0 h · 2022-10-07–2025-12-12 | No systematic insurer or health focus. | Summary only; no transcript tag. |
| [Dini Mundart – Schnabelweid](https://www.srf.ch/audio/dini-mundart-schnabelweid) · [RSS](https://www.srf.ch/feed/podcast/sd/a024166b-33e6-442a-95a5-df8fe81a8900.xml) | Explicit dialect focus; regular hosts plus guests and dialect examples from across Switzerland. High variety across episodes. | 50 · 56:49 · 46.8 h · 2025-12-25–2026-12-03 | No systematic insurer or health focus. | Summary only; no transcript tag. |
| [Zytlupe](https://www.srf.ch/audio/zytlupe) · [RSS](https://www.srf.ch/feed/podcast/sd/559c77ea-ad8d-4acc-940c-da4c368fc016.xml) | Swiss German satire. SRF lists seven rotating authors, but most episodes are one columnist at a time. Medium variety. ([SRF author roster](https://medien.srf.ch/-/srf-%C2%ABzytlupe%C2%BB-satirische-radiokolumne-neu-als-videopodcast?redirect=%2Fnews)) | 50 · 6:15 · 5.3 h · 2025-07-18–2026-12-04 | Not a health or insurer show. | Summary only; no transcript tag. |
| [Zivadiliring](https://www.srf.ch/audio/zivadiliring) · [RSS](https://www.srf.ch/feed/podcast/sd/987e9012-a1d7-4cf8-b3c9-28ea01f267be.xml) | Likely urban Zurich Swiss German; three fixed hosts, so low speaker variety. | 81 · 41:35 · 57.1 h · 2021-09-07–2024-12-24 | Some body, sport and mental-health topics; not systematic. | Summary only; no transcript tag. |
| [Persönlich](https://www.srf.ch/audio/persoenlich) · [RSS](https://www.srf.ch/feed/podcast/sd/ca86a857-3823-4c63-be4d-e21284f64d8b.xml) | Swiss German likely; weekly host and two changing guests. High variety, but guest dialects are not region-coded. | 100 · 51:33 · 85.8 h · 2024-11-24–2026-11-29 | Health can arise in life stories; no systematic insurer focus. | Summary only; no transcript tag. |
| [Input](https://www.srf.ch/audio/input) · [RSS](https://www.srf.ch/feed/podcast/sd/93f167b6-a774-4c67-b9c8-6daae2d2842d.xml) | Reportage with narration and many interview voices. Mixed dialect and standard German; medium to high variety, not dialect-targeted. | 100 · 31:43 · 53.3 h · 2025-01-08–2026-12-02 | Some health and care-system episodes; not an insurer show. | Summary only; no transcript tag. |
| [Focus](https://www.srf.ch/audio/focus) · [RSS](https://www.srf.ch/feed/podcast/sd/66d56e22-51cf-47a6-badd-7776ec4f6501.xml) | Talk with one host and one guest. Swiss German is likely in many conversations, but the feed is not region-coded. Medium variety. | 100 · 56:44 · 89.3 h · 2024-07-08–2026-11-23 | Personal health stories occur; not systematic. | Summary only; no transcript tag. |
| [Espresso](https://www.srf.ch/audio/espresso) · [RSS](https://www.srf.ch/feed/podcast/sd/7d9473ef-bb35-44a7-88df-6bc334053661.xml) | Colloquial Swiss German likely; recurring presenters with changing experts and interviewees. Medium variety. | 50 · 11:03 · 9.0 h · 2026-09-28–2026-12-04 | Strong consumer-insurance overlap in some episodes. Recent examples include premium regions, Telmed models and insurance complaints. ([SRF episode list](https://www.srf.ch/audio/espresso)) | Summary only; no transcript tag. |
| [Ratgeber](https://www.srf.ch/audio/ratgeber) · [RSS](https://www.srf.ch/feed/podcast/sd/f3715dd9-ca1a-4413-9180-11201892115a.xml) | Colloquial Swiss German likely; short host/expert segments. Medium variety. | 50 · 5:25 · 4.6 h · 2026-09-28–2026-12-04 | Best SRF fit for health and insurance. SRF lists medical advice and well-being, plus consumer advice on health-insurance premiums and policies. ([SRF format guide](https://www.srf.ch/radio-srf-1/radio-srf-1-guter-rat-muss-nicht-teuer-sein)) | Summary only; no transcript tag. |
| [Wissenschaftsmagazin](https://www.srf.ch/audio/wissenschaftsmagazin) · [RSS](https://www.srf.ch/feed/podcast/sd/13c1d904-7213-42ac-9500-537638a32dca.xml) | Science reporting with changing experts; likely mostly standard German and mixed-language guests. Low dialect yield unless filtered. | 50 · 28:12 · 23.4 h · 2025-01-11–2026-05-16 | Medicine and science topics occur; not insurer-focused. ([SRF show description](https://www.srf.ch/audio/wissenschaftsmagazin)) | Summary only; no transcript tag. |
| [Hörspiel](https://www.srf.ch/audio/hoerspiel) · [RSS](https://www.srf.ch/feed/podcast/sd/553f3450-1697-4fc5-ad79-0dead1605c8f.xml) | Casts vary. Some plays use Swiss dialect, but the feed mixes styles and regions; filter titles before treating it as dialect data. | 100 · 49:54 · 80.0 h · 2025-11-26–2026-12-03 | No systematic health or insurer focus. | Summary only; no transcript tag. |
| [Regional Diagonal](https://www.srf.ch/audio/regional-diagonal) · [RSS](https://www.srf.ch/feed/podcast/sd/4d369f55-7e27-42b0-8b3a-55d0dd544f5c.xml) | Short pieces from different regions; mixed dialect and standard German, with changing speakers. Medium to high variety. | 14 · 6:19 · 1.7 h · 2026-11-19–2026-12-04 | Regional health stories may appear; not a health show. | Summary only; no transcript tag. |
| [SRF Musikwelle Brunch](https://www.srf.ch/audio/srf-musikwelle-brunch) · [RSS](https://www.srf.ch/feed/podcast/sd/dedcc906-f185-4c27-b820-03f9b881eb18.xml) | Swiss German likely; long host/guest conversations. Medium variety, with guests from different regions. | 10 · 57:21 · 9.6 h · 2026-09-27–2026-11-29 | Not a systematic health or insurer show. | Summary only; no transcript tag. |
| [Sounds!](https://www.srf.ch/audio/sounds) · [RSS](https://www.srf.ch/feed/podcast/sd/5d900004-5706-4de0-9ef9-55578b645489.xml) | Radio SRF 3 music programme. Its 27.0 feed hours include full music segments, so total duration overstates speech hours. Low value for dialect quantity. | 14 · 1:53:16 · 27.0 h · 2026-11-12–2026-12-03 | No systematic health or insurer focus. | Summary only; no transcript tag. |
| [Sounds! Zentrale](https://www.srf.ch/audio/sounds-zentrale) · [RSS](https://www.srf.ch/feed/podcast/sd/b9969823-30eb-43fd-b55b-0125fe4b6520.xml) | Talk/music archive. Swiss German may occur, but it is not region-coded and the feed is old. | 73 · 29:59 · 41.5 h · 2022-03-16–2025-05-15 | No systematic health or insurer focus. | Summary only; no transcript tag. |

SRF said the separate *Dini Mundart* podcast would not continue in 2026. Its page referred to 95 episodes, while the RSS snapshot returned 49. The table reports only measured RSS hours. ([SRF update](https://medien.srf.ch/-/srf-literatur-neuerungen-im-literaturportfolio), [show page](https://www.srf.ch/radio-srf-1/radio-srf-1/mundart))

SRF said *Zivadiliring* would no longer be produced or distributed by SRF starting in 2025. ([SRF announcement](https://www.srf.ch/news/in-eigener-sache-aus-fuer-srf-podcast-zivadiliring))

### Checked, but no separate current RSS feed was found

- SRF lists *Sinerzyt* and *Schwiiz und dütlich* under Radio SRF Musikwelle. I found no separate podcast feed for either show. Their pages and radio archive are worth checking for local audio, but they are not in the RSS-hour totals. ([SRF A–Z](https://www.srf.ch/audio/a-z), [Musikwelle programmes](https://www.srf.ch/radio-srf-musikwelle/sendungen))
- *Puls* is a health TV programme with Play SRF episodes and clips. I found no dedicated audio RSS feed. It is useful health content, but not a dialect podcast source in this feed audit. ([Puls overview](https://www.srf.ch/sendungen/puls))
- *Gesundheit Sprechstunde* is an older programme; SRF says it ended in 2012. ([SRF archive page](https://www.srf.ch/play/tv/sendung/gesundheit-sprechstunde?id=125988eb-6350-47c7-8f5c-bae3a6bad4f5))

## Other regional radio

**Wallis.** Radio Rottu is the strongest local lead: an official broadcasting application describes its news and information as Walliserdeutsch. The Apple podcast listing is old, and the feed did not respond during this probe. The Idiap Walliserdeutsch corpus is another research lead; it is built from RRO daily news bulletins from late 2012 to mid-2013. ([BAKOM application](https://www.bakom.admin.ch/dam/bakom/de/dokumente/05_radio_rottu_oberwallis-gesuch.pdf.download.pdf#page=3), [Idiap corpus](https://www.idiap.ch/en/dataset/walliserdeutsch))

**Graubünden.** Radio Grischa’s current programme list includes *Info Kompakt*, *Sportmagazin*, *Grischa Talk* and *Minutas Rumantschas*. *Grischa Talk* features local personalities and has many episode pages, but the public publisher pages did not expose an RSS URL in this audit. Keep Romansh separate from Bündner German when sampling. ([Radio Grischa programmes](https://radiogrischa.ch/sendungen), [Grischa Talk episodes](https://radiogrischa.ch/sendungen/grischa-talk?page=0))

**Other local radio.** Radio Basilisk publishes local audio features, including *Bâlexikon* and the health feature *Xund*. Radio FM1 publishes *Best of Morgen-Joe* and *Best of Chällerfon*. These are promising BS and SG sources, but I did not find stable RSS feeds or enough metadata to count their hours. ([Basilisk rubrics](https://www.basilisk.ch/rubriken), [FM1 podcasts](https://www.radiofm1.ch/podcasts))

## Transcripts and SRG SSR API

The SRG SSR Developer Portal has an [Audio API](https://developer.srgssr.ch/en/apis/srgssr-audio). Its current [OpenAPI specification](https://developer.srgssr.ch/sites/default/files/swaggers/openapi_srgssr_audio_v2_0_5.yaml) documents:

- audio and radio-show search;
- radio-show metadata and paginated latest episode lists;
- episode titles, descriptions, publication dates and playable media;
- media duration and, where supplied, a `subtitleList` with language, locale, format and URL.

The API should help count older episodes beyond the current RSS window and test which individual items expose subtitle files. The portal requires a registered user and API key. I inspected the documentation but did not call the authenticated API. ([API access steps](https://developer.srgssr.ch/en/apis/srgssr-audio))

The separate [SRGSSR Play Subtitles API](https://developer.srgssr.ch/en/apis/srgssr-play-subtitles) describes subtitles for TV programmes and videos. For audio, use the Audio API’s per-media `subtitleList` field and verify availability per episode. Neither API description promises that every dialect radio episode has a transcript.
