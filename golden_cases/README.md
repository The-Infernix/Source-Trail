# SourceTrail Golden Cases

Ground-truth datasets for developing and regression-testing the SourceTrail
investigation engine. Two datasets are maintained deliberately:

## Golden cases (this directory)

Cases where the answer is **known** and documented. Used to build and test every
engine phase (input → claim extraction → source discovery → TRACE → CONTEXT →
VERIFY → RESULT). If the engine cannot solve a golden case, it is broken.

## Blind cases (separate directory, `blind_cases/`)

Cases where the expected result is **not exposed to the engine**. Used later to
evaluate SourceTrail's actual performance without accidentally over-fitting the
system to the specific examples used in development.

## Case requirements (a "golden" case must satisfy all five)

1. The original media is **authentic**.
2. An **earlier publication** can be established (with a documented date).
3. The **same media was later reused**.
4. The later claim **changes the context** — date, location, event, caption, etc.
5. **Multiple reliable sources** independently establish the discrepancy.

## Case layout

```
case_001/
├── case.json            # machine-readable ground truth
├── original/
│   └── metadata.json    # provenance of the original media
├── current/
│   └── claim.json       # the viral claim under investigation
└── README.md            # human-readable explanation + sources
```

## Index

| ID | Title | Type | Status |
|---|---|---|---|
| case_001 | Tryon the rescue dog — 2014 Oso mudslide photo reused for the 2023 Turkey–Syria earthquake | misleading_context | verified |
| case_002 | Kakhovka dam photograph shown as an Indian dam (wrong location) | misleading_context | designed |
| case_003 | Old earthquake clips shown as the 2023 Turkey earthquake (wrong event) | misleading_context | designed |
| case_004 | Old submerged-city photo shown as 2024 flooding (wrong date) | misleading_context | designed |
| case_005 | Real quote presented with a false setting | misleading_context | designed |
| case_006 | Video-game footage shown as the Venezuela earthquake | misleading_context | designed |
| case_007 | Cropped image removes the qualifying context | misleading_context | designed |
| case_008 | Authentic image with an invented caption | false_caption | designed |
| case_009 | Real content attributed to a fabricated source | misleading_attribution | designed |
| case_010 | Benign reuse of an authentic image (negative control) | context_valid | designed |
| case_011 | Benign reuse of a real quote (negative control) | context_valid | designed |

Cases 002–011 are v0.2 **content stubs** (see `DATASET-v0.2-design.md`): the
manipulation type, expected category and verified anchors are defined, but
media and unverified evidence URLs must be collected and locked before any case
moves from `designed` to `verified`.
