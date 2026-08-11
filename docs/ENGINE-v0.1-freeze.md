# SourceTrail Engine v0.1 — Freeze Declaration

**Freeze date:** 2026-08-10
**Frozen tag:** `A–F validated`

## Scope

The SourceTrail investigation engine is frozen at **v0.1** after a successful
real-web validation of the full A → F pipeline on golden `case_001`
(Tryon/Oso). This freeze records the validated behavior so that the multi-case
dataset (v0.2) can be built against a stable engine.

## What is frozen

- **Phase pipeline** A input → B claim extraction → C source discovery →
  D trace → E context → F verify (see `backend/app/engine/harness.py`,
  `backend/app/engine/real_run.py`).
- **Real providers** — `RealSearchProvider` (DuckDuckGo Lite → Yahoo failover,
  fact-check role inference) and `RealImageSearchProvider` (Yandex reverse-image
  + perceptual hash + context derivation).
- **Provenance model** — `SearchResult.backend`, `ImageSearchResult.context`,
  origin tagging and dedup in `real_run.py`.
- **Evidence model** — `VerificationResult` with typed evidence
  (PRIMARY/SUPPORTING/CONFLICTING/INSUFFICIENT) and **no verdict**.
- **Golden case contract** — `backend/app/schemas/golden_case.py`
  (`GoldenCase`, `EnginePhases`).
- **Test suite** — 73 tests green (63 unit + 10 no-network real-adapter tests).

## Validation evidence

See `docs/experiments/real-web-a-f-validation.md`:
A PASS, B PASS, C PASS (2/5 golden evidence URLs found), D CLOSE
(2014-03-31 earliest AP-wire copy vs golden 2014-03-30; missing `article` node),
E PASS, F PASS.

## What is explicitly NOT in v0.1

- **No verdict / G phase** — the engine organizes evidence; it does not judge.
- **No multi-case runner** — `run_all_cases()` is deferred to the v0.2 dataset work.
- **No temporal model fix** — the `2014-03-30` vs `2014-03-31` provenance
  distinction (`media_created` vs `first_publication`) is documented but not
  resolved in the engine.
- **No benign/zero-findings mode** in `_check_verification` — required for the
  negative (benign-reuse) cases being added to the dataset.

## Change policy

Any change to frozen behavior must:

1. Be motivated by the v0.2 dataset evaluation (multi-case generalization) or a
   documented bug, not by new features.
2. Keep the 73-test suite green.
3. Be recorded here as a v0.1.x amendment before the engine moves to v0.2.

## v0.1.1 amendments

**Date:** 2026-08-11
**Motivation:** v0.2 dataset evaluation (multi-case generalization across the
11 verified cases).

1. **Text/quote origin vs media origin.** `GoldenCaseSearchProvider` now emits a
   `role="origin"` result for text cases (no media URL), grounded in the quote's
   evidence, and `DeterministicSourceMatcher` creates a `SAME_MEDIA` edge for
   text quotes when the origin's caption and the current post's caption overlap
   on the quoted words (`matching_quote_text`). Text quotes now trace an origin
   node the same way visual media does.
2. **Benign/zero-findings mode in `_check_verification`.** Negative controls
   (`case.type == "context_valid"`) may legitimately produce zero findings; the
   harness now accepts that instead of flagging "phase F produced no findings".
   When findings exist, the full evidence contract still applies.
3. **Harness scoring fixes for the v0.2 dataset.**
   - `_check_trail` accepts `factcheck`-kind nodes for expected `article` nodes
     (the engine models fact-check coverage as the `factcheck` kind) and skips
     date assertions for prose/`unknown` expected dates (case_008).
   - `run_phase_c` checks text cases for an `origin`-role result instead of
     requiring `media_url` (which is null for quotes).
   - `GoldenCase` schema: `OriginalContext.date`/`location` and
     `CurrentContext.location` are nullable (cases 005/006/008/009/010/011).
4. **Test suite:** 79 tests green (2 added; the stale "designed stubs" test was
   replaced by a fully-verified-dataset assertion).

**Known remaining gaps (not engine errors, surfaced by the evaluation):**
- `B_claim_extraction` is a v0.1 rule-based extractor; it does not yet extract
  quotes/identities, broader places/events, or precise dates (affects cases
  002–011).
- `E_context` has no `context` (narrative) dimension, so fixture expectations on
  that dimension fail (cases 005/007/008/009).
- `D_trace` models one current social node; the fixture's multi-hop repost chain
  (case_010: 2007 → 2024 Instagram repost → 2026) needs an intermediate social
  node the engine does not yet build.
