# Phase G — "Play Your Part" Design

**Status:** Draft (design only; no code yet)
**Engine:** v0.1.1 frozen (A–F)
**Date:** 2026-08-12

## 1. Purpose

Phase G answers one question:

> Given the evidence we have gathered, what can SourceTrail **responsibly tell** a
> young user — and what should it **explicitly leave for the user to judge**?

G is deliberately **not** a verdict layer. It does not classify a post as
TRUE/FALSE/MISLEADING. It converts the evidence trail into three things:

1. **Statements we can make** — every statement is grounded in a specific
   A→F observation (a trail node, a context comparison, an evidence item).
2. **Uncertainties** — what could *not* be established, said plainly.
3. **A boundary** — what SourceTrail will *never* claim, fixed and enforced.
4. **The user's part** — a guided question and concrete actions that hand the
   judgment back to the young user.

This is the "Play Your Part" moment of the project: the tool is the coach, the
user is the decision-maker. G makes that relationship explicit in the product
rather than an afterthought.

## 2. Non-goals (the boundary, enforced)

G never produces:

- a truth/falsehood verdict for the claim
- an attribution of author intent ("they wanted to deceive you")
- a recommendation to trust or distrust a source
- a statement not backed by at least one A→F observation
- "the context differs, therefore the post is false" — the *significance* of a
  context change for the claim is the user's judgment, not the engine's

These are hard invariants, not style guidelines. They are tested.

## 3. Inputs

G consumes the already-frozen A→F outputs (`RealRunOutput`):

| Phase | What G reads |
|---|---|
| B | `structured_claim` (claim text, claim_type) |
| C/D | `phase_d.trail`, `phase_d.normalized_sources` (origin_found via E) |
| E | `phase_e.origin_found`, `phase_e.comparisons` (dimensions & change_type) |
| F | `phase_f.findings` (dimension, evidence items, evidence_summary) |
| — | `sourceIndependence` facts (source count, distinct domains) |

G is a pure, deterministic function of these outputs. No network, no LLM.

## 4. Output schema

### 4.1 Engine domain — `backend/app/domain/phase_g.py`

```python
Confidence = Literal["HIGH", "MODERATE", "LOW"]

class GuidanceStatement(BaseModel):
    text: str            # a statement we can make, plain language
    confidence: Confidence
    basis: str           # e.g. "F finding 'date' (2 PRIMARY, 2 domains)"
    kind: Literal[
        "context_change",   # a dimension changed vs the earliest verified version
        "context_consistent",  # compared and found consistent (benign path)
        "provenance",       # origin established / not established
        "evidence_gap"      # something could not be verified
    ]

class GuidanceBoundary(BaseModel):
    # Fixed text. Non-claims G is bound by.
    no_verdict: str = (
        "SourceTrail does not declare whether this claim is true or false."
    )
    no_intent: str = (
        "We do not attribute intent — we do not say anyone 'wanted to deceive'."
    )
    significance_is_yours: str = (
        "Whether the differences matter for the claim is for you to judge."
    )

class PhaseGOutput(BaseModel):
    statements: list[GuidanceStatement]
    uncertainties: list[str]     # what could not be established
    boundary: GuidanceBoundary
    guidedQuestion: str          # the user's part
    actions: list[str]           # concrete next steps
    notes: list[str] = []
```

### 4.2 Frontend contract — new top-level `guidance` block

`backend/app/schemas/investigation.py` and `frontend/lib/types.ts` gain a
top-level `guidance` object (kept separate from `learning`; G is a first-class
layer, `learning` stays the pedagogical retelling):

```python
class GuidanceBlock(BaseModel):
    statements: list[GuidanceStatementDto]
    uncertainties: list[str]
    boundary: GuidanceBoundaryDto   # three fixed strings
    guidedQuestion: str
    actions: list[str]
```

`assessment` stays `"NO_VERDICT"`. G *reinforces* the no-verdict contract; it
never fills it in.

## 5. Statement derivation rules (deterministic)

Statements are assembled from the frozen phase outputs by fixed rules.

### 5.1 No reliable origin (`origin_found == False`)

The engine can say very little. This is the INSUFFICIENT path.

- statement (LOW confidence): "No discovered source could be verified as the
  same media, so we could not compare an earlier version of it."
- basis: "E origin_found=False"
- uncertainty: "A reliable earlier version of this media was not established."
- guidedQuestion: "Can you find where this media first appeared, or who
  originally posted it?"
- actions: ["Open the articles about the claim (shown as discovery only)",
            "Look for the media on the original platform or archive"]

### 5.2 Origin found, benign (`origin_found == True`, 0 changes)

- statement (HIGH if PRIMARY evidence exists, else MODERATE): "The media you
  submitted matches the earliest verified version we found; their context is
  consistent."
- basis: "E: 0 dimension changes, N dimensions compared"
- boundary reminder: "Consistent context does not verify the claim's accuracy."
- guidedQuestion: "Now that the context checks out — is the *claim itself*
  accurate?"
- actions: ["Check the claim's facts against an independent source",
            "Verify who is saying it and why"]

### 5.3 Origin found, changes detected

One statement per changed dimension (kind `context_change`):

- text pattern: "The {dimension} changed from '{original}' to '{current}'."
- confidence: HIGH when the finding has PRIMARY evidence from ≥2 independent
  publisher domains; else MODERATE; LOW when conflicting evidence exists or
  evidence is only SUPPORTING.
- basis: "F finding '{dimension}' (P primary, S supporting, D domains)"

Any conflicting/insufficient evidence adds an `uncertainties` line.

### 5.4 Confidence rules

Confidence is computed per statement from the F evidence for that dimension:

| Condition | Confidence |
|---|---|
| ≥2 PRIMARY items across ≥2 distinct publisher domains, no CONFLICTING | HIGH |
| ≥1 PRIMARY item, or ≥2 SUPPORTING across distinct domains, no CONFLICTING | MODERATE |
| otherwise (incl. any CONFLICTING evidence) | LOW |

The rules are enumerated in the code so the mapping is auditable.

## 6. The guided question (the user's part)

G's guided question is generated by shape:

- changes detected: "Does the change in {dimensions} matter for what this media
  is being used to say?"
- consistent context: "Is the claim itself accurate?"
- insufficient origin: "Can you find where this media first appeared?"

It is always a question — never an assertion about what the user should
conclude.

## 7. Plumbing

- New adapter `backend/app/adapters/deterministic_guidance_analyzer.py` with
  `analyze(run: RealRunOutput) -> PhaseGOutput`.
- Wired into `run_investigation` (`backend/app/engine/real_run.py`) after
  Phase F: `phase_g = run_phase_g_pipeline(PhaseGArgs(...))`, added to
  `RealRunOutput` as `phase_g: PhaseGOutput`.
- Mapped to the frontend contract in
  `backend/app/services/investigation_mapper.py` as the new `guidance` block.
- A→F are untouched. Adding G is additive: `run_all()` in the harness does not
  change; a separate `run_phase_g` evaluation + golden `G_result` block is added
  to the case fixtures after the design is approved.

## 8. Test plan

1. **Boundary invariants** — for every golden case, the guidance contains no
   truth/false verdict and no intent attribution (fixed assertions).
2. **Determinism** — same input → identical output.
3. **Grounding** — every statement's `basis` resolves to a real trail
   node/finding; no statement without an A→F observation.
4. **Shape coverage** — one test per shape: insufficient origin (unit-built),
   benign/consistent (case_010, case_011), changes detected (case_001..009).
5. **Confidence** — golden expectations for HIGH/MODERATE/LOW on representative
   cases.
6. **Frontend contract** — mapper emits the `guidance` block; `assessment`
   remains `NO_VERDICT`.

## 9. Open questions for review

1. Should the `guidance` block also power the existing `learning` block (dedupe
   whatHappened/whyMisleading), or stay separate for now? (Proposal: separate
   in v0.2; reconcile later.)
2. Confidence exposure: does the UI show HIGH/MODERATE/LOW chips per statement,
   or only "evidence-backed" (no confidence ladder visible to youth users)?
3. Should G add a fixed "you can disagree with us" line acknowledging the user
   may reach a different judgment than the tool implies?
