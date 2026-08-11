# SourceTrail Dataset v0.2 — Content Design (Specs)

**Status:** all 11 cases evidence-locked and `status: verified` (2026-08-11);
media files NOT yet collected; engine-side benign/zero-findings mode and
text/quote-origin matching implemented as v0.1.1 amendments (2026-08-11)
**Version:** 0.2
**Purpose:** a deliberate multi-case evaluation set covering distinct
context-manipulation types, including negative (benign-reuse) controls, to test
whether the frozen v0.1 engine generalizes beyond `case_001`.

## Registry

| Case ID | Manipulation type | What the user sees | Expected final category |
|---|---|---|---|
| case_001 | Old image as new | 2014 rescue-dog photo shown as 2023 Turkey quake | `misleading_context` |
| case_002 | Wrong location | Media shown as another place | `misleading_context` |
| case_003 | Wrong event | Media shown as a different event | `misleading_context` |
| case_004 | Wrong date | Old media shown as recent | `misleading_context` |
| case_005 | Real quote mis-contextualized | Real quote, wrong setting/attribution of meaning | `false_caption` / `misleading_context` |
| case_006 | Video from different event | Real video shown as a different event | `misleading_context` |
| case_007 | Crop changes meaning | Cropped frame removes context/qualification | `misleading_context` |
| case_008 | Authentic image + false caption | Real image, invented caption | `false_caption` |
| case_009 | Fabricated attribution | Real media credited to wrong/fake source | `misleading_attribution` |
| case_010 | Benign reuse (image, negative control) | Authentic image legitimately re-contextualized | `context_valid` / `benign_reuse` |
| case_011 | Benign reuse (text, negative control) | Real quote legitimately re-contextualized | `context_valid` / `benign_reuse` |

> The user enumerated 10 cases (001–010). The design splits the benign control into
> an image negative (010) and a text negative (011) so both media paths are
> regression-tested for false positives.

## Spec template (per case, defined ONLY as content — no media built yet)

1. **Case ID**
2. **Manipulation type**
3. **What the user sees** — the viral/current claim as presented
4. **Original context** — the authentic origin (date, location, event, caption)
5. **Current context** — the claim's context
6. **Expected contextual changes** — dimensions E must flag (date/location/event/caption)
7. **Expected evidence** — the fact-checks/origin that establish the discrepancy
8. **Expected final category** — for the future G phase
9. **Why this case matters** — the generalization lesson

## Verified fact-check anchors (locked via live web search)

All 11 cases are evidence-locked as of 2026-08-11. The doc.afp.com anchors were
web-verified on 2026-08-10; the remaining anchors (cases 002, 005, 007–011) were
web-verified on 2026-08-11. Full anchor lists live in each `case_XXX/case.json`.

| Anchor | Establishes |
|---|---|
| `factcheck.afp.com/doc.afp.com.34YV3HB` | Old China submerged-city photo shown as 2024 floods (case_004) |
| `factcheck.afp.com/doc.afp.com.44WX6KD` | Kakhovka dam image shown as India (case_002) |
| `factcheck.afp.com/doc.afp.com.33978YU` | Dated clips linked to the Turkey quake (case_003) |
| `factcheck.afp.com/doc.afp.com.36TB3TQ` | Old Turkey photo shown as Tibet (unused; design reference) |
| `factcheck.afp.com/doc.afp.com.B8QG7GA` | Video-game simulation shown as Venezuela quake (case_006) |
| `factcheck.afp.com/doc.afp.com.36HT3YU` | Animated plane-crash clip shown as Brazil air disaster (case_006, pattern) |
| `apnews.com/article/fact-check-video-turkey-earthquake-413293639446` | Nepal 2015 + Trinidad 2018 clips shown as Turkey 2023 (case_003) |
| `fullfact.org/online/Turkey-video-Nepal-earthquake/` | Turkey video actually Nepal earthquake footage (case_003) |
| `leadstories.com/.../hillary-clinton-did-not-appeal-to-china...html` (2026-07-17, Hypothetical) | Clinton 'ask China' quote was a hypothetical, not a plea (case_005) |
| `leadstories.com/.../elfath-asking-for-a-photo-with-messi.html` (2026-07-15, Cropped Image) | Cropped 2022 World Cup Final photo shown as Elfath/Messi (case_007) |
| `gettyimages.com` photo ID `1450682119` (2022-12-18) | Origin of the cropped World Cup Final photo (case_007) |
| `leadstories.com/.../austin-tucker-martin...` (2026-02-23, Not That Guy) | Authentic photos of unrelated person captioned as Austin Tucker Martin (case_008) |
| `factcheck.afp.com/doc.afp.com.98NQ2NQ` (2026-02-24) | False identity claim in case_008 |
| `reuters.com/...fact-check-quote-on-a-divided-world-misattributed-to-nelson-mandela...` (2020-10-12, False) | 'Divided world' quote is by Mohamad Safa, not Mandela (case_009) |
| `factcheck.afp.com/reflections-racial-divisions-were-tweeted-un-official-wrongly-attributed-nelson-mandela` (2020-10-20) | Quote traced to a tweet by Mohamad Safa (case_009) |
| `africacheck.org/.../our-world-divided-quote-not-nelson-mandela...` (2020-09-16) | Quote not by Mandela; traced to Safa (case_009) |
| `snopes.com/fact-check/quote-nelson-mandela/` (2020-09-09) | Quote misattributed to Mandela (case_009) |
| `facebook.com/mhdksafa/posts/...` (2020-08-06) | Safa's original post (case_009 origin) |
| `leadstories.com/.../messi-bathing-lamine-yamal...html` (2026-07-16, True!) | Messi/Yamal 2007 charity-calendar photo is real and correctly captioned (case_010) |
| `uk.sports.yahoo.com/news/fact-check-photo-shows-messi-191800627.html` (2026-07-17) | Reuters confirms photo authenticity and context (case_010) |
| `apnews.com/article/messi-yamal-euro-photo-59f929c17bc0994134e7b63facd0ea0e` (2024-07-09) | Photo resurfaces; origin confirmed (case_010) |
| `jfklibrary.org/.../inaugural-address-19610120` (1961-01-20) | Origin transcript of JFK 'Ask not' quote (case_011) |
| `archives.gov/milestone-documents/president-john-f-kennedys-inaugural-address` | National Archives confirms the quote (case_011) |

All `[URL TO VERIFY]` placeholders across cases 001–011 are now locked to real,
web-verified sources — **never fabricated**.

## Design notes / open items

- **Benign mode: DONE (v0.1.1).** `_check_verification` now has a benign/zero-findings
  allowance for negative controls (`case.type == "context_valid"`), so cases 010/011
  can legitimately produce zero findings. See `docs/ENGINE-v0.1-freeze.md`.
- **Text cases (005/011): DONE (v0.1.1).** `GoldenCaseSearchProvider` now emits a
  `role="origin"` result for text quotes, and the source matcher creates a
  `SAME_MEDIA` edge on overlapping quote text, so the trail has an origin node for
  same-media matching.
- **Attribution case (009).** The fabricated credit must live inside the claim text
  so the current-side `SourceContext` carries it and E can flag the attribution change.
  Locked with the viral meme text attributing Mohamad Safa's words to Nelson Mandela.
- **Crop tolerance (007).** Hard crops may exceed the 12-bit dHash tolerance;
  the Tryon crop measured 2–4 bits as calibration. Keep the 007 crop within tolerance
  or document why the engine's image match must still fire.
- **Video cases (003/006).** Use `media_type="screenshot"` plus a poster/frame URL for
  now; the engine does not ingest video streams in v0.1.
- **Future-G assessment vocabulary:** `misleading_context`, `false_caption`,
  `misleading_attribution`, `misleading_content` (positive); `context_valid`,
  `benign_reuse` (negative).
- **`status: verified` only after** every `[URL TO VERIFY]` is locked to a real source.
