# v0.3 — "Play Your Part" Features Design

**Status:** Implemented / Verified ✅ (2026-08-12)
**Base:** Engine v0.1 frozen (A–G), frontend contract v0.2 (guidance shipped)
**Date:** 2026-08-12
**Data basis:** 100-response form (`Youth & Digital Information Literacy`), July–Aug 2026

## Implementation status

v0.3 is implemented, integrated with the frontend, and verified. This document
now records what was built; the sections below are the design that shipped.

| Item | Status |
|---|---|
| ① **Your Part** — one evidence-backed next action | ✅ Implemented |
| ② **Independence Lens** — sources → publishers → independent groups | ✅ Implemented |
| ③ **Evidence Checkmarks** — verified / couldn't verify | ✅ Implemented |
| Frontend integration (mock data + real A–F engine + stale-session healing) | ✅ Complete |
| 10-step grouped navigation (with phase labels) | ✅ Complete |
| Share step (copy-to-clipboard, no social API) | ✅ Complete |

### Verification results

| Check | Result |
|---|---|
| Backend pytest | **138 tests passed** (133 existing + 5 new four-state E2E in `tests/test_v03_validation.py`) |
| Frontend TypeScript (`tsc --noEmit`) | Clean |
| Frontend ESLint | Clean |
| Production build (`next build`) | Passed — 11 static routes incl. `/investigate/your-part` and `/investigate/share` |

The three deferred decisions from §10 stand unchanged: educator-facing
confidence exposure, regional-language share text, and further
Learn/checklist refinement.

## Acceptance criteria (v0.3 milestone boundary)

v0.3 is accepted when all of the following hold:

1. **Your Part** — Result ends in exactly one evidence-backed action, and every
   `headline` resolves to an A–F observation through `basis` (asserted in tests).
2. **Independence Lens** — Trace renders the three-level stack (sources →
   publishers → independent evidence groups) with the "repeats ≠ confirmations"
   rule; sources ≠ publishers ≠ independent groups are never conflated.
3. **Evidence Checkmarks** — Result shows *What we verified* / *What we
   couldn't verify*; no item uses "False", "Fake", or "Untrustworthy"; youth
   never see confidence chips.
4. **Flow** — 10-step grouped nav shows phase labels; footer is
   result → your-part → learn → share.
5. **No-verdict boundary** — no new UI or contract block implies a verdict or
   intent; `assessment` stays `"NO_VERDICT"`.
6. **Regression** — backend suite passes; frontend tsc + eslint + build clean,
   and stale v0.2 sessions heal via `normalizeInvestigation`.

The four UI states are exercised end to end by
`backend/tests/test_v03_validation.py` (full A→G engine → mapper → frontend
contract): case_001 (changed), case_010 (benign image), case_011 (benign
text), and a derived insufficient-origin run. The golden-case search provider
emits only fixture-grounded labels (the case_001 "Oso/Tryon" text previously
hard-coded for every image case is gone; case_010's D_trace and case_003's
D_trace engine contracts were aligned to the engine's current-post model).
One tolerated, pre-existing gap remains outside the four states: case_007's
Phase B claim extraction misses the entity "Ismail Elfath" and the
"United States (2026 World Cup)" location (dictionary coverage), reported by
the batch evaluator but not asserted.

**Status: accepted** — all criteria verified 2026-08-12.

## 1. Purpose

v0.3 ships exactly three features, each answering one research finding from the
form data. No gamification is invented; every feature maps to a measured user
need and to raw material the engine already produces.

| # | Feature | Research finding it answers | Engine raw material |
|---|---|---|---|
| ① | **Your Part** — one evidence-backed next action | "don't know where to start" (39) + "takes too much time" (48) | `phase_g` guided question + actions |
| ② | **Independence Lens** — sources → publishers → independent evidence groups | "everyone's saying it" trap is half-believed (21 rationalize repetition); "are accounts independent?" wish (multiple) | `phase_d.normalized_sources`, `trail.groups`, F `group_id`/`domain` |
| ③ | **Evidence Checkmarks** — what we verified / couldn't verify | confidence is a bad oracle (median 3/5, inflated in the vulnerable); wishes = "explain WHY" (27) | `guidance.statements` + `uncertainties` + `evidence` groups |

The flow becomes: **Investigate → Understand → Your Part → Learn → Share**.

This is the strongest expression of "Play Your Part" for the UNESCO pitch:

> SourceTrail doesn't ask youth to trust AI. It gives them the evidence, teaches
> them what to look for, and gives them one small action to participate
> responsibly in the information ecosystem.

## 2. Non-goals (unchanged from Phase G, enforced)

- No truth/falsehood verdict; no intent attribution; `assessment` stays
  `"NO_VERDICT"`.
- No scores, percentages, or confidence ladders visible to youth users
  (see ①–③; confidence stays in the contract for tests/traceability only).
- No social-API posting from the Share step — copy-to-clipboard text only.
- No new external providers, no LLM. Everything is deterministic over A–F.

## 3. Feature ① — Your Part (✅ implemented)

### 3.1 Contract — new top-level `yourPart` block

`backend/app/schemas/investigation.py` + `frontend/lib/types.ts`:

```python
class YourPart(BaseModel):
    headline: str      # the ONE action, imperative, plain language
    why: str           # evidence-backed rationale in user language
    basis: str         # traceable: E origin status or F finding the action rests on
    linksTo: str       # what the action opens (trail node label / Verify section)
```

### 3.2 Derivation (deterministic, in `deterministic_guidance_analyzer.py`)

One action per shape, chosen from the shape's existing action list and paired
with a `why` that names the concrete evidence:

| Shape | `headline` | `why` (pattern) | `basis` | `linksTo` |
|---|---|---|---|---|
| changes | "Open the earliest verified version in the trail" | "Because {dimensions} changed, the earliest version shows what was reused before this caption." | `F finding 'Date' (…evidence counts…)` | earliest trail node label |
| consistent | "Check the claim's facts against an independent source" | "The context matched the earliest version we found — the open question is the claim itself, not the context." | `E: 0 dimension changes` | Verify → supporting |
| insufficient | "Look for where this media first appeared" | "No discovered source could be verified as the same media, so the first step is finding who originally posted it." | `E origin_found=False` | Trace |

`PhaseGOutput` gains `your_part: YourPart`. The existing `actions` list is kept:
it still feeds the Learn page's "Try this next time" lead-in.

### 3.3 Frontend

- New step page `/investigate/your-part`: one large action card, the `why`
  beneath it, and a link to the evidence it rests on. Footer: back to Result,
  forward to Learn.
- Result page: the "What you can do" numbered list (3 actions) is replaced by
  the single `yourPart` card. Result now ends at the guided question + one action.
- **Genuinely one action.** The card renders exactly `yourPart.headline` as a
  single imperative — no sub-checklist, no secondary options on this screen
  (the remaining ideas live only on Learn). Every `headline` must resolve to
  an A–F observation via `basis`; this is asserted in tests.

## 4. Feature ② — Independence Lens (✅ implemented)

### 4.1 Engine state (verified, not new work)

The engine already produces the raw material — v0.3 surfaces it:

- `trail.groups` is populated by `DeterministicSourceMatcher._group_sources`
  (`deterministic_source_matcher.py:422`): sources grouped by `publisher_key()`
  (`source.py:8`), so "Reuters Fact Check" + "Reuters Pictures" collapse into
  one group; social-media sources are excluded from grouping.
- Phase F attaches `group_id` to every evidence item
  (`deterministic_evidence_matcher.py:91,103`) and already counts
  "independent publisher groups" per finding.
- The mapper currently ignores both — `_independence`
  (`investigation_mapper.py:142`) only counts raw domains. **The v0.3 work is
  mapper + UI, not Phase D.** No A–F behavior changes.

### 4.2 Contract — `sourceIndependence` becomes the lens

`SourceIndependence` (`schemas/investigation.py:85`) is extended (the old
`posts` list is replaced):

```python
class LensSource(BaseModel):
    name: str
    domain: str | None = None
    role: str | None = None          # origin / social / article / viral

class LensPublisher(BaseModel):
    publisher: str
    sourceCount: int
    independent: bool                # True when it isn't a mirror of another publisher

class IndependentGroup(BaseModel):
    publisher: str
    evidenceTypes: list[str]         # PRIMARY / SUPPORTING seen in F evidence
    note: str | None

class SourceIndependence(BaseModel):
    conclusion: str                  # "N sources across M publishers — but only K independent evidence groups"
    sources: list[LensSource]        # LEVEL 1: every source on the trail
    publishers: list[LensPublisher]  # LEVEL 2: grouped by publisher
    groups: list[IndependentGroup]   # LEVEL 3: independent corroboration groups
```

### 4.3 Derivation (mapper `_independence`, `investigation_mapper.py:142`)

The three levels are distinct counts and must never be conflated:

- **Sources ≠ Publishers ≠ Independent groups.**
  - **Level 1 — sources**: every `normalized_sources` entry (name/domain/role).
  - **Level 2 — publishers**: grouped by `publisher_key`; `independent=True`
    when the publisher is a distinct entity, not a mirror of another.
  - **Level 3 — independent evidence groups**: distinct publishers that appear
    in F evidence (`domain` / `group_id`) across findings.
- `conclusion` names the numbers plainly: "4 sources across 3 publishers — but
  only 1 independent evidence group." The UI copy around it states the rule
  explicitly: **multiple websites repeating the same source are not multiple
  confirmations.**
- **Structural claim, not a truth claim.** "Only 1 independent group" describes
  the evidence structure; it never implies the claim is false, and the UI never
  says so. The no-verdict boundary is untouched.

### 4.4 Frontend

Trace page "Source relationships" card (`trace/page.tsx:33`) is re-rendered as a
three-level stack — Sources found → Publishers → Independent evidence groups —
with the conclusion line on top and the "repeats ≠ confirmations" rule as the
card's caption. The old `SourceIndependence` component's hard-coded "Kyodo News
article" mock cards are replaced by data-driven rows.

## 5. Feature ③ — Evidence Checkmarks (✅ implemented)

### 5.1 Contract — new top-level `checklist` block

```python
class ChecklistItem(BaseModel):
    text: str                # plain-language claim we verified / could not verify
    evidence: list[str]      # source labels backing a verified item (empty for notVerified)
    verified: bool           # True → "What we verified", False → "What we couldn't verify"

class EvidenceChecklist(BaseModel):
    verified: list[ChecklistItem]
    notVerified: list[ChecklistItem]
```

### 5.2 Derivation (mapper, deterministic from `phase_f` + `guidance`)

Conservative by construction:

- **✓ verified** — only when an F finding actually carries PRIMARY or
  SUPPORTING evidence. One item per such guidance statement ("We verified the
  Date changed from X to Y.") with the evidence source labels attached; plus
  one item for the consistent path ("We verified the context matches the
  earliest version.").
- **✗ couldn't verify** — every `uncertainties` line ("Conflicting evidence
  exists for the Date change", "No credible reporting of a Vizag
  earthquake…"), plus findings with no evidence or only INSUFFICIENT evidence.
- **Wording guard.** Neither list ever uses "False", "Fake", or "Untrustworthy".
  The lists describe what the engine could and could not establish; the
  no-verdict boundary holds. This is asserted in tests.

### 5.3 Frontend

Result page: the "What we found" section (currently confidence-chipped
statements) becomes a two-column checkmark list — green ✓ rows under
**What we verified**, amber ✗ rows under **What we couldn't verify** — each
row opening the evidence in Verify. `confidenceMeta` chips (HIGH/MODERATE/LOW)
are removed from the Result page UI. The confidence values stay in the
contract (tests, future power-user view); the design decision that youth never
see the ladder is enforced in the UI.

## 6. Flow restructure (✅ implemented)

The milestone: **SourceTrail v0.3 = "Play Your Part"**. A successful
investigation ends with:

> Here's what we found. · Here's what we could verify. · Here's how independent
> the evidence really is. · Here's one thing you can do. · Here's something
> useful you can share.

`lib/steps.ts` (currently a flat 8) becomes a 10-step, grouped nav:

| Phase | Step | Page | Change |
|---|---|---|---|
| Input | Input | `/investigate` | — |
| Input | Claim | `/investigate/review` | — |
| Investigate | Investigate | `/investigate/progress` | — |
| **Understand** | Trace | `/investigate/trace` | lens (②) |
| **Understand** | Context | `/investigate/context` | — |
| **Understand** | Verify | `/investigate/verify` | — |
| **Understand** | Result | `/investigate/result` | checkmarks (③) + Your Part card (①) |
| Your Part | Your Part | `/investigate/your-part` | **new** |
| Learn | Learn | `/investigate/learn` | footer → Share |
| Share | Share | `/investigate/share` | **new** |

- `Step` gains an optional `phase: string`. `StepNav` renders a small phase
  label when the phase changes, so "Understand" wraps Trace→Result without
  losing the existing sub-screens (chosen over collapsing them).
- Footer CTAs: result → your-part → learn → share.

## 7. Share step (minimal) (✅ implemented)

`/investigate/share` — a static "share responsibly" card that assembles a
copy-ready block from the investigation:

```
I checked this before sharing it.
SourceTrail found {N} contextual difference(s) (e.g. date, location).
What I verified: {verified texts}
What I couldn't verify: {notVerified texts}
My part: {yourPart.headline}
Trail: {labels joined by →}
```

A copy button (`navigator.clipboard.writeText`) plus a gentleness line per the
form data ("warn me without being annoying" — 12 responses). No social API,
no posting.

## 8. Plumbing

Backend:
- `app/steps/phase_d.py` — populate `trail.groups` (publisher grouping).
- `app/domain/phase_g.py` + `app/adapters/deterministic_guidance_analyzer.py` —
  add `your_part` to `PhaseGOutput`, shape-paired emission.
- `app/schemas/investigation.py` — `YourPart`, `EvidenceChecklist`,
  `SourceIndependence` lens types.
- `app/services/investigation_mapper.py` — `_independence` (lens),
  `_checklist`, `_your_part`.
- `app/services/investigation_service.py` — `MOCK_INVESTIGATION` gains the new
  fields (mirrors `frontend/lib/mockInvestigation.ts`).
- `app/engine/real_run.py` — unchanged (G already wired; new fields flow
  through `phase_g` + mapper).

Frontend:
- `lib/types.ts` — new types; `lib/mockInvestigation.ts` — new demo fields.
- `lib/steps.ts` + `components/StepNav.tsx` — grouped 10-step nav.
- `app/investigate/your-part/page.tsx`, `app/investigate/share/page.tsx` — new.
- `app/investigate/result/page.tsx` — checkmarks + Your Part card.
- `app/investigate/trace/page.tsx` — 3-level lens.
- `lib/guidance.ts` — `normalizeInvestigation` fallback gains `yourPart` +
  `checklist` so stale session data (persisted before v0.3) heals on load.

## 9. Test plan

1. **Phase D groups** — unit: "Reuters Fact Check" + "Reuters Pictures" →
   one `same_publisher` group; distinct publishers → separate groups.
2. **Lens** — mapper: sources/publishers/groups counts and `conclusion`
   correct for case_001 (many reposts, 1 origin) and case_010 (benign).
3. **Checklist** — verified vs notVerified correct for changed, consistent,
   and insufficient shapes (incl. an evidence-less finding → notVerified).
4. **Your Part** — one action per shape, `basis` traceable, `linksTo` resolves
   to a trail label / Verify section.
5. **No-verdict invariants** — new blocks never introduce verdict/intent text.
6. **Frontend contract** — mock + demo render the three blocks; tsc + eslint
   clean; stale-session fallback test for `normalizeInvestigation`.
7. **Regression** — existing A–G suite stays green (**138 tests passed**,
   verified 2026-08-12).

## 10. Resolved questions

| Question | Decision |
|---|---|
| Confidence exposure for educators | **Deferred.** Confidence stays internal to the evidence/guidance machinery; it is never shown in the v0.3 youth UI. |
| Regional-language share text | **Deferred to a later milestone.** English MVP share text is enough. |
| Learn/checklist refinement | **Deferred.** Current split kept: `checklist` = what the engine verified/couldn't verify; `learning` = what the user learned and how to apply it next time. Learn references, it does not restate, the checklist. |

## 11. Implementation order

1. Backend contract (schemas)
2. Phase D publisher grouping (`trail.groups`)
3. G → Your Part (`phase_g` + analyzer)
4. F → Evidence Checkmarks (mapper)
5. D/F → Independence Lens (mapper)
6. Mapper wiring
7. Result UI (checkmarks + Your Part card)
8. `/your-part`
9. `/share`
10. Full regression

**A–F freeze is untouched.** v0.3 is a strictly additive layer on the validated
engine: Phase D gains group population (an existing but unfilled field), G gains
`your_part`, and the mapper produces the three new contract blocks. No A–F
verdict or evidence behavior changes.
