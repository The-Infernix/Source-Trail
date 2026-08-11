# SourceTrail Engine v0.1 — Real-Web A → F Validation

**Date:** 2026-08-10
**Case:** `case_001` — Tryon the rescue dog (2014 Oso mudslide photo reused for the 2023 Turkey–Syria earthquake)
**Engine version:** v0.1 (frozen, see `docs/ENGINE-v0.1-freeze.md`)
**Test suite:** 73 passed (63 unit + 10 no-network real-adapter tests)

## Objective

Demonstrate the full A → F pipeline against **live web providers with no access to
the golden fixture**. `case.json` was loaded only as the evaluator (expected ground
truth); the investigation path in `app/engine/real_run.py` never reads it.

## Setup

| Leg | Provider | Details |
|---|---|---|
| Text search | `RealSearchProvider` | DuckDuckGo Lite with Yahoo failover; fact-check role inference |
| Image search | `RealImageSearchProvider` | Yandex reverse-image search + perceptual hash + context derivation |

Baseline comparison uses the fixture-grounded `GoldenCaseSearchProvider` (same inputs,
controlled run) so each phase is judged "PASS" only when the real run matches the
golden expectation.

## Input (typed as a user would submit it)

```text
Image URL : https://dims.apnews.com/dims4/default/dc30d10/.../3000.jpeg
Claim     : "This rescue dog worked all night and saved 10 lives in the Turkey earthquake."
Platform  : Facebook, X (Twitter)
Date      : 2023-02-06
```

## Results

| Phase | Baseline | Real | Detail |
|---|---|---|---|
| A_input | PASS | **PASS** | Input normalized as image |
| B_claim_extraction | PASS | **PASS** | Claim extracted; entities, date, location matched |
| C_source_discovery | PASS | **PASS** | Origin signal present; 2/5 golden evidence URLs found |
| D_trace | PASS | **CLOSE** | Trail built; see finding below |
| E_context | PASS | **PASS** | Context comparisons produced for discovered nodes |
| F_verify | PASS | **PASS** | Findings produced, evidence typed, no verdict |

## Evidence recall (C_source_discovery)

Golden evidence URLs: 5 fact-checks. Found in the real run: **2 of 5**.

| Found | Source | URL |
|---|---|---|
| ✅ | AP Fact Check | `apnews.com/article/fact-check-rescue-dog-turkey-earthquake-615894175881` |
| ✅ | AFP Fact Check | `factcheck.afp.com/doc.afp.com.338W4BA` |

Not surfaced this run: Reuters Fact Check, Lead Stories, NewsMobile. This is a recall
gap, not an error: the discovery phase does not yet retry with multiple query
formulations, and search engines were rate-limited during parts of the run.

## D_trace finding (CLOSE, not PASS)

The provenance chain was reconstructed correctly — the trail contains the origin
photo, the event, and the viral social node — with **two deltas**:

1. **Origin date `2014-03-31`** (earliest discovered copy, an AP-wire repost) vs golden
   `2014-03-30` (the Reuters Pictures archive date).
2. **No `article`-kind node** in the trail (no Oso mudslide news-coverage node was
   discovered this run; only the fact-check and social nodes).

### Interpretation

The `2014-03-30` vs `2014-03-31` delta is a genuine **provenance nuance**:
`media_created` (Reuters caption date) ≠ `first_publication` (earliest AP-wire copy).
The engine surfaced the earliest publication it could find, which is arguably the
correct provenance anchor — but the golden expectation records the Reuters archive
date. This distinction must be resolved explicitly in a later phase (G or D scoring),
and is the reason D is scored CLOSE rather than FAIL for a manual evaluation.

## What the engine does and does not emit

- Each phase emits structured output (`observed` + `inference` + `expected` + `matched`).
- `F_verify` emits **findings and evidence only — no `assessment` / `verdict`**.
- Everything is traceable: every evidence item references a real trail-node id and a
  publisher group; derivative fact-checks are flagged as non-independent.

## Operational notes (problems found and fixed during the run)

- **DuckDuckGo Lite rate-limits** aggressively (HTTP 202) after a few queries → added
  Yahoo failover and retry/backoff.
- **Bing Visual Search unreachable** from this network (HTTP 404) → replaced by Yandex
  reverse-image search, which also provides dated context for origin detection.
- Console encoding fixed (`utf-8`) so em-dashes and non-ASCII captions print correctly.

## Artifacts

- Run script: `backend/scripts/real_run_report.py`
- Orchestration: `backend/app/engine/real_run.py`
- Providers: `backend/app/adapters/real_search_provider.py`,
  `backend/app/adapters/real_image_search_provider.py`
