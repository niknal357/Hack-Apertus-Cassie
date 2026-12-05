# CSS brand style guide for the hackathon

For a **myCSS product demo**, start with a white screen, the cyan CSS wordmark, light navy type and quiet, clearly labelled controls. For a **presentation or film**, pair a photograph with a simple text tile, beside the image or partly overlapping it. Save the strongest colour for the message or action you want people to notice. [Public myCSS login][portal] · [myCSS app screenshots][apple] · [CSS homepage][home] · [Identity design case][identity]

**How to read the evidence.** Research checked 4 December 2026. **Measured** means a value read from a first-party asset, stylesheet or browser-computed style. Web measurements below use the public page markup and stylesheet, a 16 px root and CSS pixels. **Observed** means visible in published material or stated by its creator. **Estimated** marks a visual judgement. **Demo choice** is a production recommendation. The supplied native welcome-screen reference has no public URL. Its wording is marked separately wherever public evidence differs. [Website stylesheet][web] · [Portal stylesheet][appcss] · [iOS listing][apple] · [Android listing][play]

## 1. Logo and assets

The C and two S forms have open counters and rounded, flowing contours. The C sweeps into the base of the first S, and a second path connects the S forms. CSS describes the connections as a sign of partnership. The mark replaced the cyan crystal in early 2022. Martin et Karczinski developed the identity and Dalton Maag refined the logo. Dalton Maag identifies the artwork as exclusive to CSS. **Observed.** [CSS brand statement][enbrand] · [Design agency][identity] · [Logo designer][dalton]

| Asset | What to use or measure | Public source |
|---|---|---|
| Positive vector | **Measured.** Cyan `#00A4E0`, RGB `0, 164, 224`. The standalone SVG viewBox is 67.26 × 28.35, **2.373:1**. Preserve the artwork’s own proportions. | [Official portal SVG][svg] |
| Negative vector | **Measured.** The campaign supplies a white wordmark, RGB `255, 255, 255`, in an 88 × 38 viewBox. Use an approved reverse asset on a dark, uncluttered field. | [Official campaign SVG][reverse] · [Campaign][gad] |
| Press artwork | **Measured.** The unclaimed press JPG is 2243 × 945. CSS’s image service also delivers a 1000 × 422 PNG rendition. The PNG includes the source image’s white field. Choose the SVG for transparency and scaling. JPEG compression can shift a sampled blue by one channel value. | [Press JPG][jpg] · [Official PNG rendition][png] · [Media downloads][press] |
| Localised lockups | **Observed.** In the press lockups, the two-line claim sits **left** of the cyan wordmark, aligned toward it. Use the complete artwork for the selected language. File canvases differ by language. | [German][lockde] · [French][lockfr] · [Italian][lockit] · [English][locken] |
| Header, favicon and app icon | **Measured.** The marketing header uses an inline 68 × 29 viewBox. The wrapper measures 50 px wide at a 390 px viewport and 68 px at 1440 px. The favicon is a square adaptive asset with `#11A4DE` or white. **Observed.** The store icon centres the cyan mark on white with ample surrounding space. | [Web header][home] · [Website favicon SVG](https://www.css.ch/favicon.svg) · [Website touch icon PNG](https://www.css.ch/apple-touch-icon.png) · [App Store icon][apple] |
| Print and exclusion zone | **Open.** No official Pantone, CMYK recipe, clear-space formula, or minimum reproduction size was verified in the public media downloads or agency case. The header measurements are examples. **Demo choice.** Leave at least one mark-height of blank space where the layout permits. | [CSS media downloads][press] · [Logo design case][dalton] |

**Placement for the team.** Use the approved artwork at a locked aspect ratio. Put the mark in a clear area of the frame. Use an approved white variant on a dark panel. Avoid typing “CSS” in the display font, rotating or stretching the artwork, adding a shadow, placing a gradient inside it, or assembling a new claim or co-brand lockup. [Positive artwork][svg] · [Reverse artwork][reverse] · [Press lockups][press]

## 2. Typography

**Measured.** The web family name is `MuseoSans`. The marketing site falls back to Helvetica, Arial, then sans-serif. Normal body copy uses the **300** face. Headings range from 100 for selected campaign displays to 500 for compact headings. Marketing buttons use 500 and the active meta-navigation can use 700. On the portal, `font-weight: 400` selects the **300 file**, and `700` selects the **500 file**. Its fallback is Arial, then sans-serif. This distinction matters when matching a mockup in Figma or slides, where the designer selects the actual face. [Web declarations][web] · [Portal declarations][appcss]

| Family in the public declarations | Actual face and direct WOFF2 evidence |
|---|---|
| css.ch, upright | [Museo Sans 100][f100] · [300][f300] · [500][f500] · [700][f700] |
| my.css.ch, upright | [Museo Sans 300 mapped to regular][p300] · [500 mapped to bold][p500] |
| id.css.ch login, same mappings | [300 upright](https://id.css.ch/auth/ui/MuseoSans300-webfont.6c49dff08d4f9398.woff2) · [300 italic](https://id.css.ch/auth/ui/MuseoSans300-Italic-webfont.c606095cce096c6e.woff2) · [500 upright](https://id.css.ch/auth/ui/MuseoSans500-webfont.619169faeb3efa73.woff2) · [500 italic](https://id.css.ch/auth/ui/MuseoSans500-Italic-webfont.086865c7ce4390b9.woff2) |
| my.css.ch, italic | [Museo Sans 300 Italic mapped to regular italic][pi300] · [500 Italic mapped to bold italic][pi500] |

**Observed.** Museo Sans is by Jos Buivenga, published by exljbris. Licences distinguish desktop artwork, web embedding and apps. The URLs above document the implementation. Obtain the licence appropriate to the deliverable before using those files. The foundry offers the 500 upright and italic faces at no charge under its terms. Its family supports proportional and tabular figures. The public app listings show the typography in use, but supply no native font manifest. The exact iOS and Android families, weights per control and numeral features remain unverified. **Demo choice.** Use the 300/500 portal pairing for a native-looking mockup, and the same family for numbers, prices and contact details. [Foundry specimen][foundry] · [Licensing][fontlicense] · [Portal declarations][appcss] · [iOS][apple] · [Android][play]

### Marketing type scale

**Measured**, size / line-height in px. The weight column gives phone → desktop. Tracking computes to `normal` except where stated. These are the default semantic elements and the named component overrides, so a card title can be smaller than a generic heading of the same level. [Web stylesheet][web] · [Rendered page markup][home]

| Role | 390 px phone | 1440 px desktop | Weight |
|---|---:|---:|---|
| Campaign display, XL teaser | 32 / 44.8 | 96 / 115.2 | 100 |
| H1 | 32 / 41.6 | 64 / 76.8 | 300 |
| H2 / section title | 28 / 39.2 | 48 / 57.6 | 300 |
| H3 | 24 / 33.6 | 40 / 52 | 500 → 300 |
| H4 | 20 / 28 | 28 / 39.2 | 500 → 300 |
| H5 | 18 / 25.2 | 24 / 33.6 | 500 |
| H6 | 16 / 24 | 20 / 28 | 500 |
| Editorial paragraph or list | 18 / 32.4 | 20 / 36 | 300 |
| Topic card title / description | 20 / 28 · 16 / 24 | 20 / 28 · 16 / 24 | 500 / 300 |
| Standard marketing button | 12 / 14, +0.5 px | 14 / 17, +1 px | 500, uppercase |
| Small marketing button | 12 / 14, +0.5 px | 12 / 14, +0.5 px | 500, uppercase |

**Free substitutes, estimated visual matches.** Use **Mulish Light 300 / Medium 500** when you need one freely licensed family for the entire demo. Its clean, relatively even strokes work well for large titles and figures. Copy widths and some curves differ, so recheck line breaks. **Nunito Sans Light 300 / Medium 500** is a second option for small UI labels. It reads a little softer in the bowls and joins. Both are available through Google Fonts under the SIL Open Font License. [Museo Sans specimen][fontlicense] · [Mulish specimen](https://fonts.google.com/specimen/Mulish) and [licence](https://github.com/google/fonts/blob/main/ofl/mulish/OFL.txt) · [Nunito Sans specimen](https://fonts.google.com/specimen/Nunito+Sans) and [licence](https://github.com/google/fonts/blob/main/ofl/nunitosans/OFL.txt)

## 3. Colour

**Measured.** The six colours to set up first are **logo cyan, navy, interactive blue, secondary text blue, white and warm off-white**. CSS exports names for a larger palette. The ranking below is a demo choice based on where the colours appear in the header, cards, controls and portal. [Site palette and selectors][web] · [Portal tokens][appcss] · [Logo][svg]

| Rank and role | Hex | Where to use it |
|---|---|---|
| Core · logo cyan (`cyan100`) | `#00A4E0` | Wordmark and bright end of the brand gradient. [SVG][svg] · [Web][web] |
| Core · navy (`darkblue100`) | `#00327D` | Primary text, web primary button, footer, focus outline. [Web][web] |
| Core · interactive (`cyanDark` / portal `cyan-aa`) | `#0078BB` | Hover and interactive accents, middle of the web gradient. [Web][web] · [Portal][appcss] |
| Secondary · text (`darkblue70`) | `#4D70A4` | Supporting text, icon links, form and secondary-button outlines. [Web][web] |
| Core · paper | `#FFFFFF` | Reading surface, login surface, reverse text and mark. [Web][home] · [Portal][portal] · [Reverse SVG][reverse] |
| Secondary · warm off-white (`pepperBright`) | `#F7F7F4` | Section surface and portal background token. [Web][web] · [Portal][appcss] |
| Neutrals · pepper | `#F2F2ED` medium, `#DEDEDC` dark | Topic-card hairlines, product cards and framed controls. [Web][web] |
| Pressed / selected / disabled | `#008BCA`, `#0D358C`, `#00327D` / `#FFFFFF` | Cyan active, dark-blue active, and text selection background / foreground. Disabled web button = 40% opacity of the component. [Web][web] |
| System feedback | Error `#D53419`, success `#0E8411`, warning `#FFC015` | Web notification backgrounds. White copy on red and green, navy on yellow. Input errors also use red text and an inset border. [Web][web] |
| Accent · lavender | Bright `#9B50C8`, dark `#462564` | Named secondary palette. The portal uses the purple family for selected features. [Web][web] · [Portal][appcss] |
| Accent · sumac | Bright `#FF548C`, dark `#A40664` | Named pink family. Store advertising uses a vivid pink title field. [Web][web] · [Store imagery][apple] |
| Accent · basil | Bright `#00E09D`, dark `#009467` | Named green family. Reserve for the relevant feature or illustration. [Web][web] · [Portal][appcss] |

### Portal colours and gradients

**Measured.** These are the named myCSS values in the public bundle. Where the stylesheet declares a ramp without exposing a specific signed-in screen, the role is the declared family. Token suffixes are names assigned by CSS. Eight-digit hex uses the closest 8-bit alpha. [Portal stylesheet, custom properties beginning with `--mycss_color_`][appcss]

| Token family / use | Values in token order |
|---|---|
| Navy tints, 70 / 60 / 50 / 40 / 30 / 20 / 15 / 10 / 5 | `#4D70A4` · `#6684B1` · `#8098BE` · `#99ADCB` · `#B3C2D8` · `#CCD6E5` · `#D9E0EC` · `#E6EBF2` · `#F2F5F9`. Also navy at 2% alpha, `#00327D05`. |
| Cyan tints, 40 / 30 / 20 / 10 / hover | `#99DBF3` · `#B3E4F6` · `#D5EDFA` · `#E6F6FC` · `#00A4E01A`. |
| Purple tints, 20 / 10 / 5 / hover | `#EBDCF4` · `#F5EEFA` · `#FAF6FC` · `#9B50C81A`. Dark purple overlay `#46256480` (declared alpha 0.5). |
| Magenta / green tints | Magenta 10 `#FFEEF4`. Green dark AA `#007D57`, dark 10 `#E6F4F0`, dark 5 `#F2FAF7`. Full-strength accents are in the table above. |
| System red / orange | Red `#D53419` with `#FEE9E7`. Orange `#BB4D00` with 20 `#F6E9E1` and 10 `#FCF6F2`. |
| Grey, surface and border | Neutral grey `#E4E4E4`, bright grey `#F2F2F2`, background `#F7F7F4`, card border `#E8E9E7`, transparent card border `#C3C5C166`, secondary black `#646464`. |
| Black and white overlays | Black `#000000` at 0, 3 (hover), 5, 7, 10, 20, 25 and 50% alpha. White `#FFFFFF` at 10, 20, 50 and 80%. |

**Measured gradients.** The web brand panel runs **to bottom right**, navy at 20%, interactive blue at 70%, cyan at 100%. CSS also ships a 90%-opacity version for photographs. A ribbon reverses the vertical direction. In myCSS the home-intro header transition uses 140° from navy to cyan. The portal additionally defines secondary endpoints `#2E3B94 → #0065AA`, light `#3F8BC0 → #3EB3E2`, and purple `#8C439D → #454F9A` at 207.35° with stops −17.28% and 86.39%. The wordmark itself stays flat. [Web gradient definitions][web] · [Portal gradient definitions][appcss] · [SVG][svg]

**Measured specialist colours.** The website’s Sia assistant has its own exported colours. Use these only when depicting that assistant. Its base is `#5B317C`, dark `#70317C`, beige `#FBFAF9`, purple action `#9B50C8`, active `#B44CCC`, with a rising-right `#454F9A → #8C439D` gradient. Pink references use `#C91B82`, `#F03A76`, `#FF75A2` and `#A40664`. Error uses `#D53419 → #FF1668`, text/hover `#BD2D14 / #9D1700`. Success uses `#0E8411 → #3EA325`, text/hover `#107212 / #045005`. Caution uses `#F89F1B → #FFC015`, text/hover `#8F6019 / #623F09`. [Sia palette export and component rules][web]

## 4. Layout and components

### Marketing website and slides

**Measured.** These are the main layout tokens. “Side inset” is measured on each side of the standard content container. The wider image/header/footer container has its own measure. At 1440 px the standard and wide containers are capped at **1248** and **1344 px** respectively. [Web grid and width tokens][web]

| Viewport width | Columns | Gutter | Standard side inset |
|---|---:|---:|---|
| Below 360 px | 4 | 16 px | 16 px |
| 360–599 px | 4 | 16 px | 24 px |
| 600–839 px | 4 | 16 px | 48 px |
| 840–1023 px | 8 | 16 px | 56 px |
| 1024–1279 px | 8 | 24 px | 56 px |
| 1280–1439 px | 12 | 24 px | 72 px |
| 1440 px and up | 12 | 24 px | Centred 1248 px container |

| Component | Measured construction or observed arrangement | Source |
|---|---|---|
| Space | The responsive spacing tokens resolve to 4, 8, 16, 24, 32 and 48 px at 390 px; to 4, 8, 32, 40, 48, 64, 80 and 96 px at 1440 px. Use 4–8 px within a label group, a larger step between groups. | [Web tokens][web] |
| Header | On desktop a narrow utility row carries audience, contact and language choices. Below, a white bar groups the left-aligned logo, three main subject links, search and myCSS. The small-screen header condenses navigation to controls. The bar-height token changes from 64 to 88 px. | [German homepage][dehome] · [Header rules][web] |
| Footer | Navy panel with white text. The English desktop version groups agency search, contact/help, newsletter and company links. Social and legal links sit in a separate strip. At 1440 px the navy panel measures 1344 px wide with an 8 px radius and 96 px vertical padding. At 390 px it is full width, square-edged, with 48 px vertical padding. | [English homepage][home] · [Footer rules][web] |
| Topic card | 8 px radius, 1 px solid `#F2F2ED`, image above copy. A separate shadow layer stacks offsets / blurs of 16/64, 8/16, 4/8 and 2/2 px in RGB 98,104,116 at 8%, 4%, 2% and 1%. Title and copy are inset 32 px in the measured homepage card. | [Web card rules][web] · [Example][home] |
| Primary button | Navy fill, white uppercase label. At 390 px: height 48, radius 24, horizontal padding 32 px. At 1440 px: height 64, radius 32, horizontal padding 56 px. Hover turns interactive blue with a 2 px halo. Press moves the button down 1 px and changes its colour to `#008BCA`. | [Button rules][web] |
| Secondary / text action | Secondary pill has a transparent fill, 1 px `#4D70A4` border and navy text. Small pill remains 48 px high. For a tertiary action use the observed icon link, 16 px type, blue-grey text and a slender arrow, turning `#0078BB` on hover. | [Web rules][web] · [Home links][home] |
| Keyboard focus | The primary button and text field use a 2 px navy outline offset 2 px, separated from the control by a white ring. Keep this visible in interactive mockups. | [Web focus rules][web] |
| Text input | Full-width field with a 1 px blue-grey border, 2 px radius, 16 px text, left inset 16 px. Height 56 px, increasing to 72 px at 1280 px. Space above the entered value accommodates the floating label. An error adds a red border and 1 px red inset, plus a message. | [Text-field rules][web] |
| Icons and dividers | Web icons default to no fill, current-colour strokes, round caps and round joins. Base stroke declaration is 2 px in SVG space. Many symbols use a 64-unit viewBox, so apparent stroke depends on the rendered size. Link icons explicitly use 4 units at 24 px and 3 units at 32 px. Size modifiers include 16, 20, 24, 28, 32, 40, 48 and 64 px. Use a quiet 1 px rule to separate list items. | [CSS icon sprite][sprite] · [Web rules][web] · [Portal rows][portal] |

### myCSS web login, native welcome screen and dashboard

**Observed, public browser login.** Opening my.css.ch leads to the identity service at id.css.ch. The English page uses a cyan mark at upper left, a centred “Login myCSS” title, grouped email/password fields, a gradient sign-in button, and two pale secondary actions. The desktop help control opens a white rounded card over a dimmed page. Its heading is “Get help”. Each of its two rows places a description above a lighter phone number and a small right-facing chevron at the far edge. On the phone the help card sits near the bottom. Open the portal link to reproduce the public view. [Portal entry][portal] · [Identity page][auth]

**Measured, public identity page.** These dimensions are for the English login at 390 and 1440 px viewport widths. They give a closer guide to a help interaction than the general site’s pill buttons. [English login][auth] · [Identity stylesheet][authcss]

| Element | Phone | Desktop |
|---|---|---|
| Logo | 64 × 27 px, 24 px from top and left | 88 × 37 px, 48 px from top and 32 px from left |
| Heading | 32 / 38.4 px, actual 300 face | 52 / 62.4 px, actual 300 face |
| Form and fields | 342 px content width, 24 px page inset | 415 px content width, centred |
| Joined field rows | Each 66 px high. White surface, shared 1 px `#B3C2D8` divider and 4 px outer corners. Focus uses a navy edge and 1 px navy inset. | Same field height, divider and corners |
| Actions | 48 px high, 4 px corners, 14 / 22.4 px label in the actual 500 face. Horizontal padding 24 px. | Same height, corners and label, 40 px horizontal padding |
| Button states | Login gradient left-to-right `#2E3B94 → #0065AA`. The empty-form button has 65% opacity. Enabled hover ends at `#00327D`. Secondary actions use `#F2F5F9`, hover `#E6EBF2`. | Same colours. Spacing from fields to login is 40 px, then 24 px to registration and 8 px to reset. |
| Help panel | About 306 × 237 px for English. Heading 18 / 25.2 px, row name 16 / 25.6 px, both actual 500 face. Hours and numbers 14 / 22.4 px, actual 300 face. | About 306 × 230 px for English, above the lower-right help control. |

**Measured help-card construction.** Use white, a 1 px `#E8E9E7` border and dividers, 8 px corners and `0 12px 48px -8px rgb(0 0 0 / 12%)`. The backdrop is black at 25%. Rows have 16 px left, top and bottom padding and 38 px to the right for the chevron. Place the two phone numbers in `#4D70A4`. In the web help card the English labels are “Contact Centre” and “24-hr medical advice”. [Public login][auth] · [Identity CSS][authcss]

**Measured, portal shell.** Global type is 16 px, regular as mapped above, letter-spacing 0, line-height 1.6 on viewports up to 750 px and 1.4 above. Named content widths are 856, 640 and 480 px. Site padding tokens are 64 px desktop, 16 px mobile, 24 px login. Logo width tokens are 140, 88 and 64 px. Component radii are 2 / 4 / 8 / 12 / 16 px. Portal card border is `#E8E9E7`. The small shadow is `0 8px 24px -12px rgb(0 0 0 / 8%)`, large is `0 12px 24px -8px rgb(0 0 0 / 8%)`. These are my.css.ch shell definitions. The public identity page has its own delivery and the photographed native screen has its own arrangement. [Portal stylesheet][appcss] · [Public entry][portal]

**Observed, supplied native reference.** Compose the welcome screen on white with a centred cyan CSS mark and a thin navy “Welcome back” heading. A round “?” control at upper right opens a white rounded “We’re here for you” card. The supplied rows read “Customer Service Centre (Mon-Fri, 8am to 6pm)” / “0844 277 277” and “24/7 medical advice” / “+41 58 277 77 77”. Set the labels in navy, the numbers in secondary blue-grey, and align both thin chevrons to one right edge. The supplied screenshot is the evidence for this specific view. CSS’s public site corroborates the service numbers and its portal shows the related help-row treatment. Exact native radii, font weights and padding are open. [Public portal comparison][portal] · [CSS contact information][contact] · [Official mobile product reference][apppage]

**Observed, store/dashboard references.** The app icon is the cyan wordmark on white. App Store and Play Store promotional frames show a blue-gradient background, a tilted phone and a vivid pink headline backing or circular callout. Inside the phone, the dashboard has a blue greeting area and light cards for tasks. Other frames isolate a feature on a pale background. For a screen recording, design the interface inside the phone first. Add a promotional title field only in the video layout around it. [App Store gallery][apple] · [Google Play gallery][play] · [CSS feature gallery][apppage]

## 5. Photography, graphics and motion

- **Observed, service photography.** On the myCSS product page a customer uses a laptop on a sofa. On the homepage a photographed handset and hand carry the active365 story, with a blue text tile over the image. **Estimated.** A window-lit room, a believable action and one recognisable object are a closer match for a service demo than a staged lineup. Leave the subject’s face and hands clear of the title. [myCSS product page][mycssproduct] · [German homepage][dehome]
- **Observed, campaign film.** The 2026 film moves from a swimmer under dark blue water and hands reaching toward each other to a person in grass, an open track, a horse and a woman’s face. The production team describes natural light, texture and physical movement. Blues, greens and natural skin tones come from the scene. **Demo choice.** Grade shots individually and use a blue tile when text needs contrast. [Campaign hero film][hero] · [Production notes][stories]
- **Observed, graphic language.** Interface illustration is spare: outline icons, arrows and a few clear shapes. Marketing can be much more expressive. The 2024 annual-report cover uses a broad blue-to-yellow field with years arranged in a sweeping trail and a small white CSS mark at lower right. The identity designer shows the animated mark, slides and environmental applications. No public rule establishing the C–S join as a repeatable decorative wave was verified. [Icon system][sprite] · [2024 annual report, cover][report] · [Logo gallery][dalton]
- **Measured, UI motion.** A web card shadow fades in 250 ms with `cubic-bezier(.4,0,.2,1)`. A circular press ripple runs 600 ms linear when reduced motion is off. The portal defines 200, 300 and 400 ms transitions at its default multiplier, with `cubic-bezier(.39,.575,.565,1)`. Its animations include fades and a short vertical slide with a default 20 px offset. **Demo choice.** Use one quiet reveal to open a help card and keep text stationary long enough to be read. [Web motion][web] · [Portal motion][appcss]
- **Observed, loading.** A fresh browser load showed white, then a brief warm off-white surface, then the identity form. The public shell implements a conditional centred 96 px spinner with a pale track, a cyan round-ended arc and a two-second rotation. The arc was not visible in the captured startup sequence. Native launch artwork and timing remain unverified. “Welcome back” is an app entry state. The animated logo in the agency gallery is a separate identity example. [Public entry][portal] · [Spinner component][bundle] · [Portal background token][appcss] · [Animated brand example][dalton]

## 6. Voice, language and formatting

**Observed.** CSS uses different forms of address for service copy and campaign copy. Keep the voice of the chosen surface consistent across a sequence. Use the published local lockup when the logo and claim appear together. [Brand pages][enbrand] · [Media assets][press]

| Language | On the corporate brand page | On the official logo lockup | Service and campaign examples |
|---|---|---|---|
| DE | Ihre Gesundheit. Ihre Partnerin. | Deine Gesundheit. Deine Partnerin. | Service addresses the reader as **Sie**. The campaign speaks directly with **du**, e.g. “Glaub an dich. Du bist unglaublich.” [Brand page][debrand] · [Lockup][lockde] · [Service][dehome] |
| FR | Votre santé. Votre partenaire. | Votre santé. Votre partenaire. | Service uses **vous**. Campaign uses **tu**: “Crois en toi. Tu es incroyable.” [Brand page][frbrand] · [Lockup][lockfr] · [Service][frhome] |
| IT | La sua salute. La sua partner. | La tua salute. La tua partner. | Formal **lei / sua** in service copy and **tu / tua** in the lockup and campaign: “Credi in te. Sei incredibile.” [Brand page][itbrand] · [Lockup][lockit] · [Service][ithome] |
| EN | Your health. Your partner. | Your health. Your partner. | Use plain **you / your**, concrete verbs and sentence case. No official English translation of the 2026 campaign headline was verified. [Brand page][enbrand] · [Lockup][locken] · [Service][home] |

**Observed wording.** The English service navigation includes “Change address”, “Report an accident” and “Submit a bill”. The product gallery explains one result at a time. Use an action verb on the control and state what happened afterwards. The marketing button component capitalises its label visually. Preserve sentence case in the source copy and in portal labels. Spell the product **myCSS**. [Service navigation][home] · [Marketing button rule][web] · [myCSS listing][apple]

**Measured text examples.** German, French and Italian homepages show `CHF 1'200`; the English homepage shows `CHF 1,200`. Keep CHF before the amount and preserve a nonbreaking space in a slide or UI if needed. Swiss local service number: `0844 277 277`. International medical-advice format: `+41 58 277 77 77`. The English service site abbreviates weekday hours as “Mon–Fri, 8am–6pm”. Use the wording of the actual view when recreating it. [DE][dehome] · [FR][frhome] · [IT][ithome] · [EN][home] · [Contact][contact] · [Portal help][portal]

## 7. Advertising and campaigns

**Observed.** Use the linked execution as the reference when a brief calls for a specific campaign. For a new product demo, borrow the hierarchy and pacing without adopting an advertising claim as the team’s own.

| Campaign / year | Medium and credit | Claim or headline | What the team can learn from it |
|---|---|---|---|
| Lebenszeit / 2023, documented again in 2024 | TV, outdoor/digital outdoor, online and social. SiR MaRY. | “Unsere Zeit ist endlich, aber unendlich wertvoll.” | A single question can carry a whole frame. The first phase used silent questions timed to their context. The second cut interview footage into TV spots and longer individual stories. [Agency case](https://www.sirmary.com/de/creation/case-listing/css-lebenszeit/) · [2023 TV film](https://vimeo.com/852314682) · [2024 production portfolio entry](https://www.feats.co/project/lebenszeit) |
| 125 Jahre CSS / 2024 | Anniversary site, editorial material, annual report and CSS LinkedIn communication. Agency credit unverified for the whole programme. | “125 Jahre CSS” is the anniversary identifier. | Use a specific story or date to organise the frame. The report cover connects years along a curved path. The social post ties the anniversary to support for carers. [CSS announcement](https://www.css.ch/de/ueber-css/story/medien-publikationen/medien/medienmitteilungen/css-125-jahre.html) · [Report cover][report] · [CSS LinkedIn post](https://de.linkedin.com/posts/css_ch_die-css-feiert-im-2024-ihr-125-j%C3%A4hriges-bestehen-activity-7211745317715623937-gRBc) |
| Autumn switching campaign / artwork documented October 2025, launch year unverified | WIRZ. Outdoor and digital outdoor, social, programmatic display and search. | The agency case is titled “Wenn der Herbst zum Wechsel ruft”. Individual headlines change with the offer. | Portrait posters place a compact blue text tile over an activity photograph, highlight a benefit or amount in pink and sign off with a white CSS mark near the bottom right. The gallery’s image URLs carry October 2025 update dates. [WIRZ case and gallery](https://www.wirz.ch/cases/css/wenn-der-herbst-zum-wechsel-ruft) |
| Glaub an dich / May 2026 | TV and online film, outdoor/digital outdoor, print and social. SiR MaRY with stories AG. | “Glaub an dich. Du bist unglaublich.” | Cinematic close-ups turn physical sensations into a story. The work includes a manifesto and short spots on regeneration, compensation, sensory strength and harmony. [CSS campaign][gad] · [YouTube: Sinneskraft](https://www.youtube.com/watch?v=fePcrPyW1w0) · [YouTube: Regeneration](https://www.youtube.com/watch?v=gBcHiUMC_TE) · [Agency credits][sir] |
| Autumn performance campaign / 2026 | Posters and screens, connected TV, social and search. WIRZ with Webrepublic and e-dialog. | One placement reads “Du stärkst deinen Bizeps. Wir geben dir Rückhalt.” | Pair an everyday action with CSS’s response. WIRZ describes documentary imagery and a digital unlock effect. The gym execution used portrait-format screens near the equipment and entrance. [WIRZ case](https://www.wirz.ch/cases/css/wenn-relevanz-den-unterschied-macht) · [Outdoor placement](https://imagemedia.ch/en/referenzen/css) |

**Estimated common thread.** The recurring element is a clear relationship between the person and the message: a question to consider, an ability viewers can recognise in themselves, or a concrete way CSS can help. White space, one short phrase and a recognisable mark can carry that idea across poster, phone and film. The photographs, sound and use of accent colour vary substantially by campaign. CSS also publishes through its German-language Instagram and Facebook accounts. The public Facebook profile uses the informal German claim. Individual posts there and on Instagram could not be reliably verified from the anonymous public profile responses. [CSS brand][debrand] · [LinkedIn launch][sir] · [CSS YouTube channel](https://www.youtube.com/@cssch/videos) · [Instagram](https://www.instagram.com/css_deutsch/) · [Facebook](https://www.facebook.com/css.gesundheitspartnerin)

## 8. Apply it

**Pasteable demo tokens.** Custom-property names below are for the team. Colours, gradients and component dimensions come from the linked CSS. The font stack assumes either an appropriately licensed local Museo Sans face or an OFL Mulish face made available by the project. The stack does not fetch a font. [Marketing CSS][web] · [myCSS shell][appcss] · [Login CSS][authcss] · [Mulish](https://fonts.google.com/specimen/Mulish)

```css
:root {
  --css-font: "Museo Sans", "MuseoSans", "Mulish", Arial, sans-serif;
  --css-logo: #00a4e0;
  --css-ink: #00327d;
  --css-interactive: #0078bb;
  --css-ink-secondary: #4d70a4;
  --css-paper: #ffffff;
  --css-surface: #f7f7f4;
  --css-border-web: #f2f2ed;
  --css-border-card: #e8e9e7;
  --css-border-input: #b3c2d8;
  --css-action-subtle: #f2f5f9;
  --css-error: #d53419;
  --css-success-web: #0e8411;
  --css-warning-web: #ffc015;
  --css-gradient-brand: linear-gradient(to bottom right, #00327d 20%, #0078bb 70%, #00a4e0 100%);
  --css-gradient-login: linear-gradient(to right, #2e3b94, #0065aa);
  --css-weight-light: 300;
  --css-weight-medium: 500;
  --css-screen-inset: 24px;
  --css-gap: 16px;
  --css-radius-login-control: 4px;
  --css-radius-card: 8px;
  --css-radius-web-action: 24px;
  --css-height-web-action: 48px;
  --css-height-login-action: 48px;
  --css-shadow-help: 0 12px 48px -8px rgb(0 0 0 / 12%);
  --css-ease-portal: cubic-bezier(.39, .575, .565, 1);
}
@media (min-width: 64em) {
  :root {
    --css-gap: 24px;
    --css-radius-web-action: 32px;
  }
}
@media (min-width: 80em) {
  :root {
    --css-height-web-action: 64px;
  }
}
```

### Slide and video checklist

These are **demo choices**. Scale the type for the viewing distance and keep the approved logo as a single piece of artwork.

- **Title card.** Use one sentence naming the task the demo makes easier. Set it in light navy on white. Give the approved partner mark clear space around the title, or use a photograph with one blue text panel as on the homepage. [Homepage][home] · [Design applications][dalton]
- **Problem and solution slides.** Choose one scene showing a person doing the task. Align the title, image edge and caption to the same column. Use the desktop heading/body hierarchy. Crop around the action and keep faces, hands and phone displays readable. [Product page][mycssproduct] · [Type and grid][web]
- **Lower thirds.** Put the speaker’s name in medium navy and the role beneath it in secondary blue on a white panel. For a moving or busy image, use the brand gradient and white type. Keep essential copy within the part of the gradient where it remains legible. [Image/text panels][home] · [Gradient specification][web]
- **Screen sequence.** For native entry, start on white with the centred mark and “Welcome back”. For a web-login demonstration, start with the upper-left mark and the joined fields. For an illustrated workflow, show one action per cut, with realistic sentence-case labels. [Portal][portal] · [Product gallery][apppage] · [Store gallery][play]
- **End card.** State the outcome in one line, then identify the hackathon team and CSS’s partner role in approved wording. Place the mark on a quiet field and leave enough time to read. Use a locale-specific press lockup if CSS approves the claim for that use. [Press artwork][press] · [Logo applications][dalton]

**Avoid in the demo:** using the retired crystal, tracing the current mark, heavy bold display type throughout, magenta on every screen, marketing pills in a recreation of the login, or drawing a speculative corporate wave behind every slide. Avoid an invented native loading sequence and a translated claim presented as official. [Brand history][enbrand] · [Web styles][web] · [Login][auth] · [App galleries][apple] · [Official lockups][press]

## 9. Rights and publication

The CSS name and logo are CSS trademarks. CSS describes the connected-letter mark as its trademark and its legal notice reserves rights in its website material. The notice requires written consent for public or commercial reuse of website content. Commercial Museo Sans use needs a licence covering the intended medium. Some individual faces are offered without charge under foundry terms. Slide, video, web or app rights can differ. [CSS brand statement][enbrand] · [CSS legal notice][legal] · [Foundry specimen and terms][foundry] · [Font licensing][fontlicense]

**Before publishing**, ask the CSS challenge contact to confirm in writing which mark and partner credit the team may use, where it may publish the video, deck or demo, and whether approval covers screenshots, campaign photos or footage, music and the chosen fonts. Ask for the appropriate logo master, locale and approved release wording. For unlicensed imagery or fonts, use team-made visuals and an OFL substitute. CSS lists its media contact with its approved press downloads. [CSS legal notice][legal] · [Media office and downloads][press] · [Font licences][fontlicense]

## 10. Open points to confirm with CSS

| Open point | What is publicly established |
|---|---|
| Official print values, required clear space, minimum print/screen size and partner co-brand placement | The official RGB paths and actual header sizes are measurable. A normative partner brand manual or print master giving these rules was not verified. [Press office][press] · [SVG][svg] · [Designer][dalton] |
| Native iOS/Android font files, per-screen metrics, dynamic text scaling and which numeral variants are enabled | Shell and login CSS identify Museo Sans and exact weight mappings. Store images support the composition. The native builds and their accessibility settings were not inspected. [Portal styling][appcss] · [Login styling][authcss] · [Apple][apple] · [Google][play] |
| Native welcome card dimensions, launch artwork, animation and timing | The supplied reference gives the welcome and help composition. The measured public browser login, conditional spinner and store galleries establish their own surfaces. [Portal][portal] · [Browser bundle][bundle] · [Store][apple] |
| Broader illustration library, motion identity, grading preset and reuse of the logo curve | The public sources show specific examples. No production LUT, general wave asset rule, or prescribed film timing was verified. [Identity agency][identity] · [Logo gallery][dalton] · [Film production][stories] |
| Campaign reuse, approved translations and private or signed-in surfaces | Use the local press artwork and seek approval for external distribution. No unseen screens or unpublished English campaign claims are specified here. [CSS local brand page][enbrand] · [CSS media office][press] · [Rights][legal] |

[home]: https://www.css.ch/en/private-customers.html
[dehome]: https://www.css.ch/de/privatkunden.html
[frhome]: https://www.css.ch/fr/clients-prives.html
[ithome]: https://www.css.ch/it/clienti-privati.html
[web]: https://www.css.ch/etc.clientlibs/css/core/clientlibs/publish/main/resources/css/style.-QmUqN10.css
[portal]: https://my.css.ch/
[auth]: https://id.css.ch/auth/ui/app/auth/flow/mycss-login/ext/login?lang=en
[authcss]: https://id.css.ch/auth/ui/styles.9c22dc8d9ff21556.css
[appcss]: https://my.css.ch/styles-HUEKNKUO.css
[bundle]: https://my.css.ch/chunk-ODTDWJMN.js
[press]: https://www.css.ch/de/ueber-css/story/medien-publikationen/medien.html
[enbrand]: https://www.css.ch/en/about-css/who-we-are/company/brand.html
[debrand]: https://www.css.ch/de/ueber-css/story/unternehmen/marke.html
[frbrand]: https://www.css.ch/fr/a-propos-de-css/portrait/entreprise/marque.html
[itbrand]: https://www.css.ch/it/chi-e-css/chi-siamo/azienda/marchio.html
[identity]: https://www.martinetkarczinski.ch/de/cases/css
[dalton]: https://www.daltonmaag.com/portfolio/logo-refinement/css.html
[svg]: https://my.css.ch/assets/images/css-logo/CSS_cyan_rgb.svg
[reverse]: https://glaub-an-dich.css.ch/img/logo.svg
[jpg]: https://www.css.ch/content/dam/css/de/images/logos-css/css-logo.jpg
[png]: https://cssversicherung.scene7.com/is/image/csskrankenversicherung/css-logo?fmt=png-alpha&wid=1000
[lockde]: https://www.css.ch/content/dam/css/de/images/logos-css/css-logo-de.jpg
[lockfr]: https://www.css.ch/content/dam/css/de/images/logos-css/css-logo-fr.jpg
[lockit]: https://www.css.ch/content/dam/css/de/images/logos-css/css-logo-it.jpg
[locken]: https://www.css.ch/content/dam/css/de/images/logos-css/css-logo-en.jpg
[f100]: https://www.css.ch/etc.clientlibs/css/core/clientlibs/publish/main/resources/fonts/MuseoSans100-webfont.woff2
[f300]: https://www.css.ch/etc.clientlibs/css/core/clientlibs/publish/main/resources/fonts/MuseoSans300-webfont.woff2
[f500]: https://www.css.ch/etc.clientlibs/css/core/clientlibs/publish/main/resources/fonts/MuseoSans500-webfont.woff2
[f700]: https://www.css.ch/etc.clientlibs/css/core/clientlibs/publish/main/resources/fonts/MuseoSans700-webfont.woff2
[p300]: https://my.css.ch/assets/fonts/MuseoSans300-webfont.woff2
[p500]: https://my.css.ch/assets/fonts/MuseoSans500-webfont.woff2
[pi300]: https://my.css.ch/assets/fonts/MuseoSans300-Italic-webfont.woff2
[pi500]: https://my.css.ch/assets/fonts/MuseoSans500-Italic-webfont.woff2
[foundry]: https://www.exljbris.com/museosans.html
[fontlicense]: https://www.myfonts.com/collections/museo-sans-font-exljbris?tab=licensing
[sprite]: https://www.css.ch/etc.clientlibs/css/core/clientlibs/publish/main/resources/images/svg-sprite.svg
[apple]: https://apps.apple.com/ch/app/mycss/id1133551270?l=en-GB
[play]: https://play.google.com/store/apps/details?id=ch.css.mycss&hl=en&gl=CH
[apppage]: https://www.css.ch/en/private-customers/quick-easy/mycss-client-portal/mycss-app.html
[mycssproduct]: https://www.css.ch/en/private-customers/quick-easy/mycss-client-portal.html
[contact]: https://www.css.ch/en/private-customers/quick-easy/get-help.html
[report]: https://www.css.ch/content/dam/css/de/documents/ueber-css/publikationen/geschaeftsbericht/2024/geschaeftsbericht-css-gruppe-2024.pdf#page=1
[gad]: https://glaub-an-dich.css.ch/
[hero]: https://cdn.jwplayer.com/videos/HcvyRywC-e7XOkl6b.mp4
[stories]: https://www.linkedin.com/posts/stories-ag_for-the-new-css-campaign-we-focused-on-the-activity-7462521911864991744-6EAQ
[sir]: https://de.linkedin.com/posts/sir-mary_unsere-neue-image-kampagne-f%C3%BCr-activity-7462108027974762497-_pio
[legal]: https://www.css.ch/en/about-css/who-we-are/company/css-group/legal-notice.html
