# SourceTrail — MVP Development Plan

> **Tagline:** Don't just check the claim. Trace the story.
>
> **Core Loop:** TRACE → CONTEXT → VERIFY → LEARN

---

## 1. Project Overview

### What is SourceTrail?

SourceTrail is an AI-assisted Media and Information Literacy platform designed for young people.

It helps users investigate suspicious digital content by:

1. Extracting the underlying claim
2. Tracing where the content originated
3. Identifying how its context changed
4. Collecting and organizing supporting evidence
5. Explaining the findings in simple language
6. Teaching users how to perform similar verification themselves

SourceTrail is **not intended to replace human judgment with an AI "truth score."**

The goal is to make the verification process:

- Faster
- More understandable
- More transparent
- More accessible
- Educational

---

# 2. Research Foundation

The initial user research contains **100 responses**.

Important findings:

- 77% encounter information they later discover is misleading/inaccurate at least sometimes.
- 74% have encountered genuine images, videos, or quotes presented with misleading context.
- 55% search Google when encountering a surprising or controversial claim.
- 58% look for the original source.
- 59% would use reverse-image search when investigating suspicious imagery.
- 49% say verification takes too much time.
- 40% don't know where to start.
- 38% don't know which sources to trust.
- 37% find the original source difficult to locate.
- 42% experience conflicting sources during verification.

### Core research insight

> Young people are already trying to verify information, but the process is fragmented, time-consuming, and difficult to navigate.

### Product implication

SourceTrail should **bring existing verification activities into one guided workflow** rather than simply becoming another fact-checking website.

---

# 3. Problem Statement

Young people frequently encounter misleading information across social media and messaging platforms.

While many already attempt to verify suspicious claims using search engines, news sources, original sources, and reverse-image search, the process remains fragmented and time-consuming.

The problem becomes especially difficult when authentic media is reused with misleading dates, locations, captions, or narratives.

SourceTrail addresses the gap between:

> "I know I should verify this."

and:

> "I know how to investigate this."

---

# 4. Target Users

## Primary

Young people aged 18–30, especially:

- College students
- Young professionals
- Social-media users
- Digital content consumers
- Young creators

## Secondary

- Educators
- Journalism/media students
- Youth communities
- Student organizations
- MIL educators

---

# 5. MVP Goal

The MVP must demonstrate one complete investigation:

```text
Questionable Content
        ↓
Claim Extraction
        ↓
TRACE
        ↓
CONTEXT
        ↓
VERIFY
        ↓
Context Card
        ↓
LEARN
```

### MVP success condition

A user should be able to submit a screenshot, image, text, or URL and understand:

1. What the content is claiming
2. Where relevant earlier/original content came from
3. What changed
4. What evidence exists
5. Why the current context may be misleading
6. How they could verify similar content themselves

---

# 6. MVP Scope

## IN SCOPE

### Input

- Text
- URL
- Image
- Screenshot

### Processing

- OCR
- Claim extraction
- Entity extraction
- Search
- Source matching
- Context comparison
- Evidence organization
- AI-generated explanation

### User-facing modules

- TRACE
- CONTEXT
- VERIFY
- RESULT / CONTEXT CARD
- LEARN

---

## OUT OF SCOPE FOR MVP

Do NOT build these initially:

- Browser extension
- WhatsApp bot
- Social network
- Community voting
- User profiles
- Gamification
- Full deepfake detection
- Advanced video forensics
- Real-time misinformation warnings
- Global misinformation database
- Complex reputation scoring
- Full C2PA implementation

These can be future features.

---

# 7. User Flow

```text
HOME
  ↓
INPUT
  ↓
CLAIM REVIEW
  ↓
INVESTIGATION
  ↓
TRACE
  ↓
CONTEXT
  ↓
VERIFY
  ↓
CONTEXT CARD
  ↓
LEARN
```

---

# 8. Screen Specifications

## Screen 01 — Home

### Purpose

Immediately communicate what SourceTrail does and allow the user to start an investigation.

### Content

**SourceTrail**

> Don't just check the claim. Trace the story.

Prompt:

> What did you come across?

Input options:

- Paste link
- Paste text
- Upload screenshot
- Upload image

Primary CTA:

> Start Investigation

Also show:

### How SourceTrail works

**TRACE**

Find where it came from.

**CONTEXT**

Discover what changed.

**VERIFY**

Examine the evidence.

**LEARN**

Build your verification skills.

---

# 9. Screen 02 — Input / Claim Review

After upload or paste:

### Show

- Uploaded content preview
- Extracted text
- Detected claim
- Detected entities
- Detected date/location if available

Example:

```text
Claim detected:

"This image shows today's earthquake in Vizag."

Entities:
Vizag
Earthquake
Today
```

Ask:

> Is this what you want to investigate?

Buttons:

- Edit
- Investigate

---

# 10. Screen 03 — Investigation

Show investigation progress.

Example:

```text
✓ Extracting claim

✓ Identifying entities

✓ Searching for earlier appearances

✓ Finding related sources

● Comparing context

○ Evaluating evidence

○ Building SourceTrail
```

Avoid a generic loading screen.

The user should understand that SourceTrail is performing multiple investigation steps.

---

# 11. TRACE Module

## Purpose

Answer:

> Where did this information come from?

### Responsibilities

- Search for earlier appearances
- Identify relevant sources
- Identify possible original/earliest accessible sources
- Detect repost relationships
- Identify repeated content
- Build source relationships

### Output

A visual timeline/graph.

Example:

```text
Original Source
      ↓
News Article
      ↓
Social Post
      ↓
Repost
      ↓
Viral Claim
```

### Important feature

## Source Independence

If several posts appear to originate from the same source, do NOT treat them as independent confirmation.

Example:

```text
             Original Source
              /     |     \
             /      |      \
        Account A Account B Account C
             \      |      /
              \     |     /
               Viral Claim
```

Display:

> These accounts appear to trace back to the same source.

---

# 12. CONTEXT Module

## Purpose

Answer:

> What changed?

Compare relevant original/earlier content with the current content.

### Compare

- Date
- Location
- Caption
- Headline
- Event
- Claim
- Meaning
- Important qualifications

### Example

```text
ORIGINAL              CURRENT

Jan 2024              Aug 2026

Location A            Vizag

Event A               Event B

Original caption      New caption
```

### Possible findings

- Date mismatch
- Location mismatch
- Caption change
- Missing context
- Narrative reframing
- Selective presentation
- Claim changed
- Qualification removed

---

# 13. VERIFY Module

## Purpose

Answer:

> What evidence supports the current claim?

Organize evidence instead of displaying an unstructured search-result dump.

### Evidence categories

#### Primary

Original publication, official source, government source, organization statement, dataset, etc.

#### Supporting

Independent credible reporting.

#### Conflicting

Evidence that challenges the current interpretation.

#### Insufficient

Not enough reliable evidence to make a responsible conclusion.

---

# 14. Result / Context Card

The result should be understandable within approximately five seconds.

### Possible assessment categories

- Supported
- Misleading Context
- Contradicted
- Unverified
- Insufficient Evidence

Do NOT use an arbitrary percentage such as:

> 97% true

unless there is a defensible methodology behind it.

---

## Example

### ⚠️ MISLEADING CONTEXT

> The media is authentic, but the current claim is misleading.

### What we found

The image originally appeared in January 2024 in connection with a different event.

### What changed?

- Date: 2024 → 2026
- Location: Original → Current
- Caption: Changed

### Evidence

- Original source found
- Earlier publication found
- Current context unsupported

### Key takeaway

> An authentic image does not automatically authenticate the claim attached to it.

---

# 15. LEARN Module

## Purpose

Turn every investigation into a Media and Information Literacy learning opportunity.

### Include

#### What happened?

Simple explanation of the manipulation.

#### Why is it misleading?

Explain the contextual difference.

#### What techniques were used?

Examples:

- Reverse-image search
- Source tracing
- Date comparison
- Location verification
- Primary-source checking

#### What should you remember?

A short reusable lesson.

Example:

> An authentic image can still be used to tell a misleading story.

---

# 16. Technical Architecture

Recommended initial stack:

### Frontend

- Next.js / React
- TypeScript
- Tailwind CSS
- React Flow or Cytoscape.js for source graphs

### Backend

- Python
- FastAPI

### Database

- PostgreSQL

### AI

Use an LLM for:

- Claim extraction
- Entity extraction
- Semantic comparison
- Context analysis
- Evidence summarization
- Explanation generation

### OCR

Possible options:

- Tesseract
- Cloud OCR
- Vision-capable model

### Search

Use a reliable search/web retrieval API.

The exact provider should be selected based on:

- API availability
- cost
- rate limits
- source quality
- geographic coverage

---

# 17. System Architecture

```text
                         USER
                           │
                           ▼
                  ┌─────────────────┐
                  │    NEXT.JS      │
                  │    FRONTEND     │
                  └────────┬────────┘
                           │
                           ▼
                  ┌─────────────────┐
                  │     FASTAPI     │
                  │      API       │
                  └────────┬────────┘
                           │
              ┌────────────┼────────────┐
              │            │            │
              ▼            ▼            ▼
            OCR           LLM         SEARCH
              │            │            │
              └────────────┼────────────┘
                           ▼
                  ┌─────────────────┐
                  │    EVIDENCE     │
                  │     ENGINE      │
                  └────────┬────────┘
                           │
              ┌────────────┼────────────┐
              ▼            ▼            ▼
           SOURCE       CONTEXT      EVIDENCE
           GRAPH        ANALYZER       RANKER
              │            │            │
              └────────────┼────────────┘
                           ▼
                    CONTEXT CARD
                           │
                           ▼
                         USER
```

---

# 18. Data Flow

## Step 1 — Input

User submits:

```json
{
  "type": "image",
  "content": "uploaded_file"
}
```

## Step 2 — Extraction

OCR / vision extracts text and relevant visual information.

## Step 3 — Claim Extraction

Convert raw content into structured information:

```json
{
  "claim": "...",
  "entities": [],
  "date": null,
  "location": null
}
```

## Step 4 — Source Discovery

Search for:

- exact phrases
- relevant entities
- earlier appearances
- original publications
- related claims

## Step 5 — Source Matching

Determine relationships between discovered sources.

## Step 6 — Context Analysis

Compare relevant versions.

## Step 7 — Evidence Analysis

Organize supporting and conflicting evidence.

## Step 8 — Result

Generate structured result:

```json
{
  "assessment": "misleading_context",
  "summary": "...",
  "original_context": "...",
  "current_context": "...",
  "changes": [],
  "evidence": [],
  "learning": []
}
```

---

# 19. AI Responsibilities

AI should assist investigation rather than make unsupported judgments.

## AI SHOULD

- Extract claims
- Identify entities
- Summarize sources
- Compare text/context
- Identify possible changes
- Group related sources
- Explain evidence
- Generate educational explanations

## AI SHOULD NOT

- Invent sources
- Invent evidence
- Treat search-result repetition as independent confirmation
- Present unsupported certainty
- Automatically label content "fake" without evidence
- Hide the reasoning/evidence behind a result

Every important conclusion should be traceable to evidence.

---

# 20. Backend Service Structure

Suggested:

```text
backend/
├── app/
│   ├── main.py
│   │
│   ├── api/
│   │   ├── investigation.py
│   │   ├── sources.py
│   │   └── health.py
│   │
│   ├── services/
│   │   ├── claim_extractor.py
│   │   ├── ocr_service.py
│   │   ├── search_service.py
│   │   ├── source_matcher.py
│   │   ├── context_analyzer.py
│   │   ├── evidence_analyzer.py
│   │   └── learning_generator.py
│   │
│   ├── models/
│   │   ├── investigation.py
│   │   ├── source.py
│   │   └── evidence.py
│   │
│   └── schemas/
│       ├── investigation.py
│       ├── source.py
│       └── result.py
│
├── tests/
├── requirements.txt
└── README.md
```

---

# 21. Frontend Structure

Suggested:

```text
frontend/
├── app/
│   ├── page.tsx
│   ├── investigate/
│   │   └── page.tsx
│   └── investigation/
│       └── [id]/
│           └── page.tsx
│
├── components/
│   ├── home/
│   ├── input/
│   ├── investigation/
│   ├── trace/
│   │   ├── SourceGraph.tsx
│   │   └── SourceTimeline.tsx
│   ├── context/
│   │   └── ContextComparison.tsx
│   ├── verify/
│   │   └── EvidenceCard.tsx
│   ├── result/
│   │   └── ContextCard.tsx
│   └── learn/
│       └── LearningCard.tsx
│
├── lib/
│   └── api.ts
│
└── types/
    └── investigation.ts
```

---

# 22. Development Phases

## Phase 0 — Project Setup

### Tasks

- [ ] Create repository
- [ ] Initialize frontend
- [ ] Initialize backend
- [ ] Configure environment variables
- [ ] Configure Git
- [ ] Create README
- [ ] Establish project structure

### Deliverable

Frontend + backend running locally.

---

# Phase 1 — UI Foundation

Build without real AI.

### Tasks

- [ ] Design system
- [ ] Home page
- [ ] Input component
- [ ] Claim review
- [ ] Investigation loading state
- [ ] TRACE screen
- [ ] CONTEXT screen
- [ ] VERIFY screen
- [ ] Context Card
- [ ] LEARN screen

### Deliverable

Complete clickable frontend using mock data.

---

# Phase 2 — Investigation API

### Tasks

- [ ] Create investigation endpoint
- [ ] Create investigation model
- [ ] Accept text/image/URL
- [ ] Return mock investigation
- [ ] Connect frontend to backend
- [ ] Handle loading states
- [ ] Handle errors

### Deliverable

Frontend communicates with FastAPI.

---

# Phase 3 — Claim Extraction

### Tasks

- [ ] OCR/image extraction
- [ ] LLM claim extraction
- [ ] Entity extraction
- [ ] Date/location extraction
- [ ] Structured claim schema

### Deliverable

Input becomes a structured claim.

---

# Phase 4 — Source Discovery

### Tasks

- [ ] Search integration
- [ ] Search query generation
- [ ] Source collection
- [ ] Source normalization
- [ ] Duplicate detection
- [ ] Source relevance ranking

### Deliverable

Relevant sources appear for a claim.

---

# Phase 5 — TRACE

### Tasks

- [ ] Source relationship model
- [ ] Timeline
- [ ] Source graph
- [ ] Original/earliest-source detection
- [ ] Source independence detection
- [ ] Graph UI

### Deliverable

User can visually understand the information trail.

---

# Phase 6 — CONTEXT

### Tasks

- [ ] Compare source versions
- [ ] Detect date differences
- [ ] Detect location differences
- [ ] Detect caption differences
- [ ] Detect claim changes
- [ ] Generate context summary

### Deliverable

User can clearly see what changed.

---

# Phase 7 — VERIFY

### Tasks

- [ ] Evidence extraction
- [ ] Evidence categorization
- [ ] Primary/supporting/conflicting grouping
- [ ] Evidence summaries
- [ ] Source links
- [ ] Evidence explanation

### Deliverable

User can understand why the result was reached.

---

# Phase 8 — Context Card

### Tasks

- [ ] Assessment logic
- [ ] Result summary
- [ ] Context mismatch display
- [ ] Evidence summary
- [ ] Key takeaway
- [ ] SourceTrail summary

### Deliverable

Five-second understandable result.

---

# Phase 9 — LEARN

### Tasks

- [ ] Generate learning explanation
- [ ] Identify verification techniques
- [ ] Generate takeaway
- [ ] Provide reusable verification tips
- [ ] Add "Try another investigation"

### Deliverable

Every investigation teaches a verification skill.

---

# Phase 10 — Testing

## Functional testing

Test:

- Text
- Image
- Screenshot
- URL
- Missing information
- No search results
- Conflicting sources
- Broken sources
- Invalid URLs
- OCR failure
- AI failure

## UX testing

Test with real users.

Ask:

1. Did you understand what SourceTrail does?
2. Did you understand the result?
3. Did you understand where the evidence came from?
4. Could you identify what changed?
5. Did SourceTrail feel trustworthy?
6. Did the process feel too complicated?
7. Did you learn something?

---

# 23. Success Metrics

## Product

Track:

- Investigation completion rate
- Average investigation time
- Source discovery success
- Relevant-source rate
- Context detection accuracy
- Evidence relevance

## Media Literacy

More importantly, test:

### Before SourceTrail

Can users identify misleading context?

### After SourceTrail

Can they identify it again?

### Long-term goal

Can users perform the verification technique **without SourceTrail**?

The strongest outcome is:

> SourceTrail increases the user's ability to independently evaluate information.

---

# 24. Security / Reliability Rules

The system must:

- Never fabricate evidence
- Never fabricate sources
- Clearly distinguish evidence from AI interpretation
- Preserve source URLs
- Show timestamps where available
- Indicate uncertainty
- Avoid unsupported confidence percentages
- Handle missing evidence honestly

When evidence is insufficient, say:

> **Insufficient evidence to determine the claim.**

Do not force a verdict.

---

# 25. MVP Demo Scenario

Build the first complete demo around:

> **An authentic old image/video reused with a misleading date, location, or event.**

Why this scenario?

It demonstrates all core modules:

```text
TRACE
Find original
    ↓
CONTEXT
Show what changed
    ↓
VERIFY
Show evidence
    ↓
RESULT
Explain mismatch
    ↓
LEARN
Teach verification
```

Avoid demonstrating a simple:

> "This claim is false."

Use a nuanced context-manipulation example.

---

# 26. Future Roadmap

After MVP:

### V2

- Video investigation
- Multilingual support
- Regional-language support
- Browser extension
- Mobile application

### V3

- Community verification
- Youth contributor network
- Educator dashboard
- MIL learning paths
- Gamification

### V4

- Platform integrations
- WhatsApp assistant
- C2PA/provenance integration
- Real-time content assistance
- Large-scale source graph

---

# 27. UNESCO Alignment

## PLAY YOUR PART

Users actively investigate information rather than passively consuming it.

## YOUTH

Young people are the primary users and future contributors.

## DESIGNING THE FUTURE

SourceTrail proposes a new interaction model:

> Consume → Investigate → Understand → Learn

## MEDIA

The system works with:

- Social posts
- Images
- Videos
- News
- Digital content

## INFORMATION LITERACY

The system teaches:

- Source evaluation
- Provenance
- Contextual analysis
- Evidence evaluation
- Critical thinking

### Central principle

> SourceTrail does not simply tell young people what to believe. It gives them the tools to make better-informed judgments themselves.

---

# 28. Definition of Done — MVP

The MVP is considered complete when:

- [ ] User can submit an image/screenshot/text/URL
- [ ] System extracts a claim
- [ ] System finds relevant sources
- [ ] Sources are displayed
- [ ] Source relationships can be visualized
- [ ] Earlier/original context can be displayed
- [ ] Context changes can be highlighted
- [ ] Evidence is categorized
- [ ] Result is generated
- [ ] Result includes supporting evidence
- [ ] User can understand why the result was reached
- [ ] LEARN module explains the verification technique
- [ ] User can start another investigation
- [ ] Full demo works from beginning to end

---

# 29. First Development Sprint

Do NOT attempt the entire roadmap immediately.

### Sprint 1

```text
Day 1
Project setup
        ↓
Day 2
Design system + Home
        ↓
Day 3
Input + Claim Review
        ↓
Day 4
Investigation screen
        ↓
Day 5
TRACE UI
        ↓
Day 6
CONTEXT + Result
        ↓
Day 7
LEARN + navigation
```

At the end of Sprint 1:

> **The entire SourceTrail experience should work visually using mock data.**

Then we connect the backend.

---

# 30. Immediate Next Action

Start with:

```text
1. Create Git repository
2. Create frontend
3. Create backend
4. Build Home
5. Build Input
6. Build Claim Review
7. Build Investigation
8. Build TRACE
9. Build CONTEXT
10. Build VERIFY
11. Build Context Card
12. Build LEARN
```

### Do not start with AI.

Build the **complete user experience with mock data first**.

Once the flow feels right:

> **UI → API → AI → Search → Evidence → Testing**

That prevents the project from becoming an AI backend with a weak user experience.

---

# SourceTrail MVP North Star

Everything we build should answer one question:

> **Can a young person take a suspicious piece of content and, within a simple guided experience, understand where it came from, what changed, what evidence exists, and learn how to verify something similar next time?**

If the answer is **yes**, we're building SourceTrail.

If a feature doesn't help answer that question, it probably doesn't belong in the MVP.