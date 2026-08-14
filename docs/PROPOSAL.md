# SourceTrail — Project Proposal

**Project title:** SourceTrail — *Don't just check the claim. Trace the story.*
**Theme:** Play Your Part: Youth Designing the Future of Media and Information Literacy
**Proposal type:** Youth media & information literacy solution (working prototype + validated research)
**Prepared:** August 2026

> The fully formatted version of this proposal (with embedded flow charts and tables) is available as
> `docs/SourceTrail — Project Proposal.docx`.

---

## Contents

1. [Executive Summary](#1-executive-summary)
2. [Problem Statement](#2-problem-statement)
3. [Evidence & User Research](#3-evidence--user-research)
4. [Objectives](#4-objectives)
5. [Target Audience](#5-target-audience)
6. [Proposed Solution — SourceTrail](#6-proposed-solution--sourcetrail)
7. [Prototype & Concept Demonstration](#7-prototype--concept-demonstration)
8. [Demonstration Scenario — a Real, Verified Case](#8-demonstration-scenario--a-real-verified-case)
9. [Working Prototype Status](#9-working-prototype-status)
10. [The Investigation Engine (A→G)](#10-the-investigation-engine-ag)
11. [Creativity & Innovation](#11-creativity--innovation)
12. [Existing Approaches & the Identified Gap](#12-existing-approaches--the-identified-gap)
13. [Technical Feasibility & Architecture](#13-technical-feasibility--architecture)
14. [Current Development & Validation Status](#14-current-development--validation-status)
15. [Sustainability & Scalability](#15-sustainability--scalability)
16. [Expected Impact & Measurement](#16-expected-impact--measurement)
17. [Alignment with "Play Your Part"](#17-alignment-with-play-your-part)
18. [Team & Roles](#18-team--roles)
19. [Risks & Mitigation](#19-risks--mitigation)
20. [Implementation Plan](#20-implementation-plan)
21. [Conclusion](#21-conclusion)
- [Appendix A — Research-to-Feature Mapping](#appendix-a--research-to-feature-mapping)
- [Appendix B — Evaluation Case Coverage (Golden-Case Dataset)](#appendix-b--evaluation-case-coverage-golden-case-dataset)
- [Appendix C — Source Basis](#appendix-c--source-basis)

---

## 1. Executive Summary

SourceTrail is an AI-assisted, youth-centered Media and Information Literacy (MIL) platform that helps
young people investigate suspicious digital content — screenshots, images, text, or URLs — without
outsourcing their judgment to an automated "truth score." Instead of reducing a complex information
problem to True/False, SourceTrail reconstructs the journey of information: where it came from, how its
context changed, what evidence supports the current interpretation, and what the user can learn so they
can verify similar content independently.

The project emerged from a user-research process involving 100 young respondents, and it is already a
working prototype. A real web-search and reverse-image-search engine runs an end-to-end investigation on
a live misinformation case, backed by 138 automated tests, an 11-case golden dataset (case_001 validated
end-to-end, 10 more documented), and a frontend that passes TypeScript, ESLint, and a production build.

| Section | Headline answer |
|---|---|
| What is it? | A guided investigation platform for suspicious media — TRACE → CONTEXT → VERIFY → LEARN. |
| Why it matters | 77% of surveyed youth encounter misleading information; 74% meet authentic media reused with a misleading context — the "cheapfake" pattern. |
| How it works | The user drops in a screenshot, image, link, or text; the engine extracts the claim, traces the media to its origin, compares the context, organizes evidence, and teaches the method. |
| What it never does | It never declares True/False, never attaches intent, never invents evidence, and never shows unsupported confidence. |
| How far along | Real-web A→F validation documented; 138 backend tests green; 11-case golden dataset; "Play Your Part" layer shipped. |

**The core loop is TRACE → CONTEXT → VERIFY → LEARN:**

![Figure 1 — SourceTrail's core loop](proposal-figures/flow_core_loop.png)

*Figure 1 — SourceTrail's core loop: investigate the media, compare the context, weigh the evidence, then learn a reusable verification skill.*

A successful investigation ends by handing the judgment back to the young user: here is what we found,
here is what we could and could not verify, here is how independent the evidence really is, here is one
evidence-backed action you can take, and here is a verification skill you can use next time.

---

## 2. Problem Statement

Young people increasingly encounter information whose original source, context, date, location, caption,
or meaning has been altered or lost as it spreads across social media and messaging apps. The challenge
is not limited to fabricated content: authentic photographs, videos, quotes, and statistics can become
misleading when attached to a different event or narrative.

Existing verification approaches each solve only one part of the problem: a search engine finds pages,
reverse-image search finds visually similar media, fact-checking services provide assessments, and
provenance standards provide technical metadata. For a young user these pieces remain fragmented — they
still have to determine what to search, which sources are independent, what changed between versions,
and why the difference matters.

Our own 100-person survey of youth (65% students, 19% young professionals) quantifies the gap:

- **77%** encounter information they later discover is misleading or inaccurate, at least sometimes.
- **74%** have encountered authentic media presented with a misleading date, location, caption, or context.
- **49%** say verification takes too much time; **40%** don't know where to start; **37%** find the
  original source difficult to locate; **42%** face conflicting sources.

Young people are already trying to verify — 55% search Google, 58% look for the original source, and
59% would use reverse-image search. But existing tools are fragmented, slow, and built for professional
investigators, leaving a gap between two sentences:

> **"I know I should verify this."** → **"I know how to investigate this."**

Binary fact-check labels also fail on context manipulation: an authentic photo reused with a new date
cannot be reduced to "true" or "false" without losing the timeline and nuance.

---

## 3. Evidence & User Research

The project team conducted a structured survey with 100 respondents. The respondents closely match the
intended youth audience: 65% were students, 19% young professionals, 10% entrepreneurs/freelancers, and
6% other. 78% were aged 18–23.

| Research finding | Implication for SourceTrail |
|---|---|
| 77% encounter misleading/inaccurate information at least sometimes | The problem is recurring, not exceptional. |
| 74% encountered genuine media presented with misleading context | Context manipulation is the core use case. |
| 55% search Google for surprising/controversial claims | Source discovery should be integrated into the workflow. |
| 58% look for the original source | TRACE directly supports existing user behavior. |
| 59% would use reverse-image search for suspicious imagery | Image/source investigation should be supported. |
| 49% say verification takes too much time | A guided investigation can reduce friction. |
| 40% don't know where to start | The product should provide a clear investigation path. |
| 38% don't know which sources to trust | Evidence should be organized and explained. |
| 37% find the original source difficult to locate | Provenance tracing is a major product need. |
| 42% experience conflicting sources | Source comparison and evidence categorization are necessary. |
| Most-used platforms: YouTube 85%, Instagram 83%, WhatsApp 72% | A screenshot/text-first MVP fits where content actually spreads. |

The platform data supports a social-first design: the most-used information platforms in the survey are
YouTube (85%), Instagram (83%), and WhatsApp (72%). This supports a screenshot/text-first MVP rather
than a traditional news-fact-checking website.

*Source: project team's 100-response youth digital information literacy survey (July–August 2026) and
subsequent analysis.*

---

## 4. Objectives

1. **Help young people identify the underlying claim** contained in a post, screenshot, image, or message.
2. **Trace relevant earlier/original sources** and visualize relationships between sources.
3. **Identify changes** in date, location, caption, event, claim, and meaning.
4. **Organize evidence transparently** into primary, supporting, conflicting, and insufficient groups;
   distinguish what we verified from what we could not.
5. **Explain findings in simple language** without presenting unsupported certainty.
6. **Turn every investigation into a learning opportunity** so users can verify similar content without
   the tool next time.
7. **Measure learning outcomes** — whether users become better able to identify contextual manipulation
   independently after using the platform.
8. **Build a feasible foundation** that can expand into multilingual, community, educator, and
   platform-integrated MIL tools.

---

## 5. Target Audience

**Primary users**

- Young people aged 18–30, especially college students (65% of surveyed users) and young professionals.
- Frequent social-media users who encounter surprising or controversial claims on Instagram, YouTube, WhatsApp, and X.
- Young creators and online community participants.

**Secondary users**

- MIL educators, teachers, and youth-community facilitators.
- Journalism and media students, student organizations, and youth communities.

---

## 6. Proposed Solution — SourceTrail

SourceTrail is not positioned as an AI system that decides what people should believe. Its role is to
assist investigation and to make the reasoning process visible, evidence-led, and teachable.

### 6.1 Core proposition

> SourceTrail turns fragmented fact-checking into a guided evidence trail that helps young people trace
> where information came from, understand how its context changed, evaluate evidence, and learn how to
> verify information themselves.

### 6.2 The core loop — TRACE → CONTEXT → VERIFY → LEARN

| Stage | Question | Output |
|---|---|---|
| TRACE | Where did it originate? | Earlier/original source + source relationship graph/timeline. |
| CONTEXT | What changed? | Date/location/event/caption/meaning comparison between original and current. |
| VERIFY | What evidence exists? | Primary / supporting / conflicting / insufficient evidence. |
| RESULT | What does this mean? | A concise Context Card — no verdict, no invented certainty. |
| LEARN | How can I do this myself? | A reusable verification lesson for future content. |

### 6.3 The Independence Lens

SourceTrail makes a structural distinction that most tools blur:

- **Level 1 — sources:** every source found on the trail.
- **Level 2 — publishers:** sources grouped by publisher; mirrors are not counted as independent.
- **Level 3 — independent evidence groups:** distinct publishers that actually appear in the evidence.

The conclusion line names the numbers plainly — "4 sources across 3 publishers — but only 1 independent
evidence group" — and the UI states the rule directly: multiple websites repeating the same source are
not multiple confirmations. **Repeats are not confirmations.** This is a structural observation about
the evidence, never a truth claim.

### 6.4 Signature result — the Context Card

Instead of a "97% fake" score, an investigation ends in a readable Context Card:

> **MISLEADING CONTEXT** — The media may be authentic, but the current claim is misleading because the
> date, location, event, caption, or other context differs from the evidence-backed original context.

![Figure 2 — VERIFY evidence grid](proposal-figures/evidence_grid.png)

*Figure 2 — VERIFY organizes evidence by role (primary, supporting, conflicting, insufficient); every item keeps its source URL, timestamps, publisher group, and independence status.*

---

## 7. Prototype & Concept Demonstration

The MVP is intentionally narrow enough to be feasible while still demonstrating the project's
innovation. A user submits text, an image, a screenshot, or a URL; the system extracts the claim,
investigates sources, reconstructs the relevant context, organizes evidence, and produces a Context
Card — then teaches the user how to do it themselves.

![Figure 3 — The guided user journey](proposal-figures/flow_user_journey.png)

*Figure 3 — The guided user journey: a single investigation carries the user from input to a reusable, shareable skill.*

**Screen-by-screen journey**

| Screen | What the user sees |
|---|---|
| HOME | User chooses what they encountered. |
| INPUT | Upload screenshot/image or paste text/URL. |
| CLAIM REVIEW | Extracted claim and entities are shown for confirmation before any search runs. |
| INVESTIGATION | The system visibly performs extraction, search, source matching, and context comparison. |
| TRACE | Source relationships and earliest relevant appearances are visualized as a journey/timeline. |
| CONTEXT | Original and current versions are compared side by side. |
| VERIFY | Evidence is organized by role and relevance — never a raw search-result dump. |
| RESULT (Context Card) | A concise assessment explains what was found and what could not be verified. |
| YOUR PART | Exactly one evidence-backed next action the user can take. |
| LEARN | The verification technique is explained as a reusable skill. |
| SHARE | A copy-ready "check before sharing" summary — no social API, no posting. |

---

## 8. Demonstration Scenario — a Real, Verified Case

The preferred live demonstration is the pattern the product is built for: an authentic old image reused
with a misleading date, location, event, and caption. The golden case that exercises every major module
is an authentic 2014 photo of rescue dog **"Tryon"** at the Oso mudslide, reused in 2023 as *"this
rescue dog saved 10 lives in the Turkey earthquake."*

![Figure 4 — Demo case timeline](proposal-figures/demo_timeline.png)

*Figure 4 — What changed is not the media; it is the date, location, event, and caption attached to it.*

On this case the engine:

- finds the original Reuters photograph (March 2014) via reverse-image search,
- traces the repost chain and reconstructs the provenance timeline,
- detects the changed date, location, event, and caption,
- organizes evidence from Reuters, AP, AFP, Lead Stories, and NewsMobile — while flagging derivative
  fact-checks as non-independent repeats.

A documented provenance nuance strengthens rather than weakens the demo: the engine surfaced the
earliest accessible publication (an AP-wire copy, 2014-03-31) rather than the Reuters archive date
(2014-03-30). The distinction between media-created and first-publication is reported honestly instead
of being hidden — a core reliability principle of the project.

---

## 9. Working Prototype Status

SourceTrail is not an idea-stage proposal. It is a working prototype with documented validation:

- **Real engine, real web.** The full A→F pipeline ran against live web providers (DuckDuckGo Lite with
  Yahoo failover; Yandex reverse-image search) on the Tryon/Oso case with no access to the golden
  fixture (documented in `docs/experiments/real-web-a-f-validation.md`).
- **138 automated tests.** The backend suite passes, including real-adapter tests and v0.3 end-to-end
  validation of the four UI states.
- **Frontend quality gates.** TypeScript (`tsc --noEmit`), ESLint, and production build (`next build`)
  all pass — 11 static routes.
- **Golden-case dataset.** 11 documented cases spanning distinct manipulation types plus benign negative
  controls — case_001 is verified end-to-end on the real web; the remaining 10 are documented content
  stubs ready for media collection and locking.
- **"Play Your Part" layer shipped.** v0.3 added Your Part (one evidence-backed action), the
  Independence Lens, and Evidence Checkmarks — all integrated with the frontend.

---

## 10. The Investigation Engine (A→G)

The engine is a deterministic pipeline frozen at v0.1. Each phase emits structured output (observed +
inference + expected + matched) so every result is auditable end to end. Phase G converts the evidence
into grounded statements, uncertainties, a fixed boundary of what the tool will never claim, and the
user's part.

![Figure 5 — A→G investigation pipeline](proposal-figures/flow_engine_pipeline.png)

*Figure 5 — The A→G investigation pipeline: live providers on the left, traceable evidence output on the right, no verdict at the end.*

| Phase | Responsibility | Key outputs |
|---|---|---|
| A — INPUT | Normalize the submitted media. | Normalized image/text/URL input. |
| B — CLAIM EXTRACTION | Extract the underlying claim and key entities. | Structured claim text, type, entities, date, location. |
| C — SOURCE DISCOVERY | Search the web and run reverse-image search. | Ranked results with role inference and provenance metadata. |
| D — TRACE | Reconstruct the lineage back to the origin. | Trail graph with source/publisher groups. |
| E — CONTEXT | Compare original vs current. | Dimension-level comparisons (date, location, event, caption, meaning). |
| F — VERIFY | Organize evidence and attach publisher groups. | Typed evidence: primary/supporting/conflicting/insufficient — no verdict. |
| G — GUIDANCE | Convert the trail into responsible guidance. | Grounded statements, uncertainties, boundary, Your Part action. |

---

## 11. Creativity & Innovation

The innovation is not simply the use of AI. SourceTrail combines existing verification capabilities
into a youth-centered interaction model that makes provenance and contextual manipulation understandable:

- **From verdicts to investigations.** The user sees how a conclusion could be reached rather than
  receiving a label.
- **From isolated searches to a source trail.** Related sources are connected into a graph instead of
  displayed as a search dump.
- **From true/false to context-aware assessment.** The system identifies misleading context without
  forcing a binary judgment.
- **From detection to education.** LEARN converts each investigation into a reusable MIL skill.
- **From AI authority to AI assistance.** Important conclusions remain tied to visible evidence and
  uncertainty.
- **Source independence.** Repeated copies of the same source are never treated as multiple independent
  confirmations.
- **The no-verdict philosophy.** Where most tools say "True/False" or "X% fake," SourceTrail shows the
  evidence trail and hands judgment to the user.
- **Context-first, not content-first.** The tool targets the most common modern manipulation — *real
  media, misleading context* — which binary fact-checkers cannot represent.
- **Research-driven design.** Every feature maps to a measured need from the 100-person study: *Research
  → User insight → Design → Prototype → Impact.*
- **Youth-built for youth.** Designed and developed by a student team for their own generation.

---

## 12. Existing Approaches & the Identified Gap

A preliminary comparative analysis mapped the landscape. These approaches address useful parts of the
problem, but SourceTrail focuses on the user-facing gap between finding evidence and understanding the
story. This is a project-level gap analysis, not a claim that existing tools are ineffective —
SourceTrail is designed to complement rather than replace specialist systems.

| Approach | What it helps with | SourceTrail's focus |
|---|---|---|
| Provenance / Content Credentials (C2PA) | Technical origin/edit metadata. | Translate evidence and context into a youth-readable investigation. |
| Reverse-image search | Find visually similar or earlier media. | Connect discoveries into a source trail and context comparison. |
| Professional OSINT verification tools (InVID/WeVerify) | Deep investigation workflows. | Simplify the experience for everyday young users. |
| Platform community context | Crowdsourced context. | Cross-platform, evidence-led investigation plus learning. |

---

## 13. Technical Feasibility & Architecture

The architecture uses established web and AI components and deliberately limits the MVP scope. The team
already has working experience with React and Python/FastAPI, reducing the learning curve.

![Figure 6 — Modular architecture](proposal-figures/arch_diagram.png)

*Figure 6 — Modular architecture: the frontend speaks a typed contract to FastAPI; the deterministic A→G engine consumes replaceable providers and is regression-tested against the golden dataset.*

| Layer | Planned technology / responsibility |
|---|---|
| Frontend | React / Next.js + TypeScript + Tailwind CSS — one-screen investigation workspace. |
| Backend | Python + FastAPI + Pydantic schemas; typed frontend–backend contract. |
| Engine | Deterministic A→G pipeline: claim extraction, real web search, reverse-image matching, source matcher, context analyzer, evidence matcher, guidance layer. |
| Search | DuckDuckGo Lite with Yahoo failover; Yandex reverse-image search with perceptual hashing — selected on availability, cost, rate limits, source quality, and coverage. |
| OCR / vision | For screenshots and text embedded in images. |
| Visualization | React Flow / Cytoscape.js for source relationship graphs. |
| Testing | 138 backend tests; TypeScript, ESLint, production build; golden-case regression (case_001 verified end-to-end, 10 more designed). |

**Responsible AI constraints (enforced and tested)**

- Do not fabricate sources or evidence.
- Do not treat repeated search results as independent confirmation.
- Do not present unsupported certainty or arbitrary confidence percentages — youth users never see
  confidence chips.
- Preserve source URLs and timestamps where available.
- Clearly distinguish evidence from AI interpretation.
- If evidence is insufficient, state that the claim cannot be responsibly determined — the tool says so
  honestly rather than guessing.

---

## 14. Current Development & Validation Status

SourceTrail has progressed beyond an idea-only stage. The project documentation records a real-web
investigation pipeline covering the A–F evaluation flow, including a documented date-discrepancy finding
(2014-03-30 vs 2014-03-31) rather than hiding the limitation. The project then moved to a multi-case
evaluation framework to test whether the approach generalizes beyond a single example.

- Core investigation architecture defined and the engine frozen at v0.1.
- MVP user flow and screen specification defined.
- Real-web adapters and pipeline developed for text search and image investigation.
- Evidence and provenance fields added to support traceability.
- A multi-case golden dataset (11 cases) designed to cover distinct manipulation types and negative controls.
- Testing explicitly includes failure conditions: missing evidence, conflicting sources, OCR failure, AI failure, invalid URLs, and broken sources.
- Known limitations are deliberately preserved during evaluation rather than altering the system to make a test pass — a more credible research-to-prototype story.
- v0.3 "Play Your Part" milestone shipped and verified (Your Part, Independence Lens, Evidence Checkmarks).

---

## 15. Sustainability & Scalability

SourceTrail is designed as reusable MIL infrastructure rather than a one-time demonstration. Its
sustainability comes from the educational value of each investigation and from a roadmap that can expand
without changing the core TRACE → CONTEXT → VERIFY → LEARN model.

- **Open educational value:** investigation outputs teach verification skills rather than only deliver verdicts.
- **Institutional adoption:** colleges, youth organizations, journalism programs, and MIL educators can use the workflow for training.
- **Community contribution:** future versions add a youth verification network and community evidence layer.
- **Modular architecture:** search, OCR, AI, and evidence components can be replaced as providers and costs change.
- **Responsible scaling:** multilingual and regional-language support extends access without changing the core learning model.

**Roadmap**

| Stage | Expansion |
|---|---|
| MVP (done) | Screenshot/text/image/URL investigation; TRACE, CONTEXT, VERIFY, Context Card, Your Part, LEARN, SHARE. |
| V2 | Video investigation, multilingual/regional-language support, browser extension, mobile app. |
| V3 | Community verification, youth contributor network, educator dashboard, MIL learning paths, gamification. |
| V4 | Platform integrations, WhatsApp assistant, C2PA/provenance integration, real-time assistance, large-scale source graph. |

---

## 16. Expected Impact & Measurement

**Expected impact**

- Reduce the friction of investigating suspicious digital content.
- Improve young users' understanding of provenance and contextual manipulation.
- Increase the ability to distinguish authentic media from misleading narratives.
- Help users recognize that popularity and repetition do not necessarily mean independent confirmation.
- Develop transferable verification skills rather than dependence on AI verdicts.
- Create a foundation for youth-led community MIL participation.

**Proposed impact measurement**

- Investigation completion rate and average investigation time.
- Source discovery success and relevant-source rate.
- Context-detection accuracy across the golden dataset.
- Evidence relevance and user understanding.
- Before/after ability to identify misleading context.
- Longer-term ability to perform verification techniques without SourceTrail — the success metric is not
  app usage, but independence from the tool.

---

## 17. Alignment with "Play Your Part"

| Theme element | How SourceTrail responds |
|---|---|
| PLAY YOUR PART | Users actively investigate information instead of passively consuming it, and are handed one evidence-backed action they can take. |
| YOUTH | Young people aged 18–30 are the primary users and future contributors of the verification ecosystem. |
| DESIGNING THE FUTURE | The project proposes a new interaction model: Consume → Investigate → Understand → Learn. |
| MEDIA | The system addresses social posts, images, videos, news, screenshots, and other digital content. |
| INFORMATION LITERACY | Users learn source evaluation, provenance, contextual analysis, evidence evaluation, and critical thinking. |

> *SourceTrail does not simply tell young people what to believe. It gives them the tools to make
> better-informed judgments themselves.*

---

## 18. Team & Roles

| Member | Role | Contributions |
|---|---|---|
| **Pavan Indupudi** | Backend / AI Engine Engineer | FastAPI investigation engine (A→G pipeline: claim extraction, source discovery, TRACE, CONTEXT, VERIFY, guidance), real web-search and reverse-image providers, evidence model, backend API and 138-test suite. |
| **Sai Durga Akshaya Pentakota** | Product & Research Lead | User research (100-response survey: design + analysis), product blueprint, MVP development plan, golden-case dataset design, project documentation and pitch materials. |
| **Jeswanth Sai Kanchara** | Frontend Engineer | Next.js frontend, one-screen investigation workspace, TRACE/CONTEXT/VERIFY/Understand/Your Part/Learn/Share interfaces, frontend–backend contract, mock data and frontend quality (TypeScript, lint, build). |

---

## 19. Risks & Mitigation

| Risk | Why it matters | Mitigation |
|---|---|---|
| AI hallucination / fabricated evidence | Could undermine trust. | Evidence-first architecture; preserve URLs; never invent sources; show uncertainty; tested. |
| Search incompleteness | Earliest source may not be discoverable. | Use "earliest accessible source" language and insufficient-evidence outcomes. |
| Context ambiguity | Date, publication date, event date, and media-creation date can differ. | Keep temporal fields distinct and test multiple cases (documented provenance nuance). |
| Overgeneralization | One successful case does not prove general reliability. | Multi-case dataset with positive and negative controls; blind-case evaluation planned. |
| User overload | Professional OSINT workflows can be too complex. | Five-second Context Card + progressive detail + Your Part + LEARN. |
| Scope creep | Real-time warnings, WhatsApp, deepfake detection, etc. can derail the MVP. | Keep those features in the future roadmap; the MVP is deliberately narrow. |
| Repeated sources miscounted as confirmations | Inflates apparent evidence. | The Independence Lens and publisher grouping treat repeats as non-independent. |

---

## 20. Implementation Plan

1. Finalize team roles and the submission narrative.
2. Freeze the MVP around screenshot/text/image/URL investigation (engine already frozen at v0.1).
3. Complete the multi-case evaluation and document limitations.
4. Build the end-to-end user experience with mock data (frontend contract in place).
5. Connect the frontend to the investigation backend (working end-to-end).
6. Integrate claim extraction, source search, image/source matching, context comparison, and evidence organization.
7. Implement the Context Card, Your Part, and LEARN modules.
8. Run functional and UX testing with young users.
9. Measure before/after MIL learning outcomes.
10. Prepare the live demonstration and final impact report.

---

## 21. Conclusion

SourceTrail addresses a specific and increasingly important MIL challenge: information can remain
authentic while its meaning changes as it travels. The project's response is not another black-box
misinformation detector. It is a guided investigation experience that reconstructs provenance, compares
context, organizes evidence, and teaches users how to verify information themselves.

The project is grounded in youth research, has a working and validated prototype, a feasible technical
architecture, a multi-case evaluation strategy, and a clear path toward multilingual, community-led, and
educational expansion. Most importantly, it embodies the theme "Play Your Part" by positioning young
people not as passive recipients who need an AI to decide what is true, but as active investigators
capable of understanding, challenging, and improving the information environment around them.

---

## Appendix A — Research-to-Feature Mapping

Each observed user behavior or pain point maps to a concrete SourceTrail response and expected benefit —
the research-driven design chain: *Research → User insight → Design → Prototype → Impact.*

| Observed behavior / pain point | SourceTrail response | Expected benefit |
|---|---|---|
| Search engines used for verification | Integrated source discovery | Less fragmented investigation. |
| Users look for original sources | TRACE | Faster provenance discovery. |
| Users use reverse-image search | Image/source investigation | Earlier media discovery. |
| Authentic media with misleading context | CONTEXT | Understand what changed. |
| Verification takes too long | Guided workflow | Lower investigation friction. |
| Users don't know where to start | Claim Review + guided stages | Clear first step. |
| Users don't know which sources to trust | Evidence categorization and explanation | More transparent evaluation. |
| Original source is difficult to locate | Source relationship graph | Better provenance visibility. |
| Conflicting sources | Supporting/conflicting evidence | Compare instead of guessing. |
| Need simpler explanations | LEARN | Build transferable MIL skills. |
| "Everyone is saying it" trap | Independence Lens | Repeats are not confirmations. |
| Not sure what to do next | Your Part | One evidence-backed action. |

## Appendix B — Evaluation Case Coverage (Golden-Case Dataset)

The project evaluation design deliberately covers multiple forms of context manipulation so the system is
not validated against only one kind of misinformation. Negative (benign) controls ensure the goal is not
to label every reused piece of media as misleading, but to determine whether the evidence supports the
current context.

| ID | Manipulation type covered | Status |
|---|---|---|
| case_001 | Tryon the rescue dog — 2014 Oso mudslide photo reused for the 2023 Turkey–Syria earthquake (wrong event/date/caption) | verified |
| case_002 | Kakhovka dam photograph shown as an Indian dam (wrong location) | designed |
| case_003 | Old earthquake clips shown as the 2023 Turkey earthquake (wrong event) | designed |
| case_004 | Old submerged-city photo shown as 2024 flooding (wrong date) | designed |
| case_005 | Real quote presented with a false setting | designed |
| case_006 | Video-game footage shown as the Venezuela earthquake (wrong event) | designed |
| case_007 | Cropped image removes the qualifying context | designed |
| case_008 | Authentic image with an invented caption (false caption) | designed |
| case_009 | Real content attributed to a fabricated source | designed |
| case_010 | Benign reuse of an authentic image (negative control) | designed |
| case_011 | Benign reuse of a real quote (negative control) | designed |

## Appendix C — Source Basis

1. SourceTrail — MVP Development Plan: product architecture, MVP scope, user flow, technical
   architecture, reliability rules, success metrics, roadmap, and UNESCO alignment.
2. Youth Shaping Media Literacy project records: theme interpretation, problem framing, comparative
   solution analysis, user research analysis, prototype direction, and research-to-feature mapping.
3. SourceTrail development/evaluation records: real-web validation work, golden-case design, test and
   evaluation methodology, and documented technical limitations (`docs/experiments/real-web-a-f-validation.md`,
   `docs/ENGINE-v0.1-freeze.md`, `docs/PLAY-YOUR-PART-v0.3.md`).
4. 100-response youth digital information literacy survey (July–August 2026) and subsequent analysis.

*Note: survey percentages and development-status claims in this proposal are based on the project's own
records and validation runs. External claims should be independently verified and cited in the final
submission if the competition requires formal academic or web references.*

---

**Team:** Pavan Indupudi · Sai Durga Akshaya Pentakota · Jeswanth Sai Kanchara
**Project:** SourceTrail — Don't just check the claim. Trace the story.
