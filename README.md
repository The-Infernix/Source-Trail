# SourceTrail

> **Don't just check the claim. Trace the story.**

<div align="center">

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Next.js](https://img.shields.io/badge/Next.js-000000?logo=nextdotjs&logoColor=white)](https://nextjs.org/)
[![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![Tailwind CSS](https://img.shields.io/badge/TailwindCSS-06B6D4?logo=tailwindcss&logoColor=white)](https://tailwindcss.com/)
[![Pydantic](https://img.shields.io/badge/Pydantic-2.0-E92063?logo=pydantic&logoColor=white)](https://docs.pydantic.dev/)
[![Tests](https://img.shields.io/badge/tests-230%20passing-brightgreen)](#testing--quality-gates)
[![License](https://img.shields.io/badge/license-MIT-blue)](#)

</div>

SourceTrail is an AI-assisted, youth-centered **Media and Information Literacy (MIL)** platform that helps young people investigate suspicious digital content — screenshots, images, text, or URLs — without outsourcing their judgment to an automated "truth score."

Instead of reducing a complex information problem to True/False, SourceTrail reconstructs the journey of information: where it came from, how its context changed, what evidence supports the current interpretation, and what the user can learn so they can verify similar content independently.

Built for the UNESCO **"Play Your Part: Youth Designing the Future of Media and Information Literacy"** hackathon.

## The core loop

The whole product runs on a single idea: **investigate the media, compare the context, weigh the evidence, then learn a reusable verification skill.**

```
TRACE  →  WHERE did it originate?
CONTEXT → WHAT changed?
VERIFY  →  WHAT evidence exists?
LEARN  →   HOW can I do this myself?
```

![SourceTrail core loop — TRACE → CONTEXT → VERIFY → LEARN](docs/proposal-figures/flow_core_loop.png)

## See it in action

![SourceTrail demo — investigate a suspicious post from screenshot to Context Card](UI%20GIF.gif)

![SourceTrail UI — the one-screen investigation workspace](UI.png)

## How it works

The A→G investigation engine is a deterministic pipeline — every phase emits structured, auditable output:

```mermaid
flowchart LR
    A[INPUT<br/>normalize media] --> B[CLAIM EXTRACTION<br/>what is being claimed?]
    B --> C[SOURCE DISCOVERY<br/>web + reverse-image search]
    C --> D[TRACE<br/>reconstruct lineage to origin]
    D --> E[CONTEXT<br/>compare original vs current]
    E --> F[VERIFY<br/>organize evidence by role]
    F --> G[GUIDANCE<br/>grounded statements + Your Part]
    G --> LEARN[LEARN<br/>a reusable verification skill]
```

The core loop the product is built around:

```mermaid
flowchart LR
    T[TRACE<br/>where did it originate?] --> C[CONTEXT<br/>what changed?]
    C --> V[VERIFY<br/>what evidence exists?]
    V --> L[LEARN<br/>how can I do this myself?]
    L -. next time .-> T
```

## What it never does

- Never declares a claim **True/False** (`assessment` is always `NO_VERDICT`).
- Never attaches author **intent** ("they wanted to deceive").
- Never invents sources or evidence.
- Never treats repeated copies of the same source as independent confirmation — **repeats are not confirmations** (the Independence Lens).
- Never shows unsupported confidence percentages.

## Features

- **Input:** paste a link, paste text, upload a screenshot, or upload an image.
- **A→G investigation engine:** a deterministic pipeline (input → claim extraction → source discovery → trace → context → verification → guidance) backed by real web providers (DuckDuckGo Lite with Yahoo failover; Yandex reverse-image search).
- **SourceTrail visualization:** a timeline/journey of the media's provenance, with source vs. publisher vs. independent-evidence-group separation.
- **Context comparison:** date, location, event, caption, attribution, photographer, and narrative dimensions compared between the earliest verified version and the submitted claim.
- **Claim breakdown:** every claim is decomposed into atomic dimensions (image identity, location, date, event, attribution, people, organization) so each part can be inspected and investigated on its own.
- **Evidence organization:** findings typed PRIMARY / SUPPORTING / CONFLICTING / INSUFFICIENT — never a raw search-result dump.
- **Evidence Intelligence:** first-class evidence objects with a contextual **Evidence DNA** alignment, an inspectable **source lineage** tree, **narrative mutation** stages, and **counter-evidence** targets the user could check to change the outcome.
- **Evidence cache:** a TTL-bounded on-disk cache reuses previously discovered evidence across runs; reused hits are explicitly labelled `cached`, so every run stays auditable.
- **Your Part:** exactly one evidence-backed next action handed back to the user.
- **Learn & Share:** every investigation teaches a reusable verification skill and produces a copy-ready "check before sharing" summary.
- **Optional Gemini vision:** a free-tier API key upgrades screenshot understanding; without one, the built-in rule-based extractor keeps the pipeline fully usable.

## Repository layout

```
backend/          FastAPI investigation engine (A→G) + tests
  app/engine/     real-run orchestration and golden-case harness
  app/adapters/   real web providers + deterministic analyzers
  app/domain/     phase data models (B–G)
  app/api/        /api/investigations, /api/uploads
  app/services/   pipelines, claim extraction, frontend mapper
  tests/          230 automated tests
frontend/         Next.js 16 + React 19 + Tailwind CSS app
  app/investigate/ single-screen investigation workspace (Trace → Compare → Connect → Question → Decide) + learn/share
golden_cases/     11-case dataset (1 verified end-to-end, 10 documented)
docs/             proposal, engine freeze, Phase G design, validation records
```

## Getting started

### Backend

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate   |   macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env            # adjust as needed (GEMINI_API_KEY is optional)
uvicorn app.main:app --reload
```

The API runs at `http://localhost:8000` (`/health` for a status check, `/docs` for the interactive OpenAPI UI).

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000). The frontend talks to the backend at `http://localhost:8000` (override with the `NEXT_PUBLIC_API_URL` env var).

## Testing & quality gates

```bash
# Backend (230 tests)
cd backend
pytest

# Frontend
cd frontend
npm run lint          # ESLint
npx tsc --noEmit      # TypeScript
npm run build         # production build
```

The multi-case batch evaluator runs the engine A→F against every golden case:

```bash
cd backend
python -m scripts.run_all_cases_report
```

## Golden-case dataset

Ground-truth cases covering distinct manipulation types plus benign negative controls. `case_001` (an authentic 2014 Oso mudslide photo reused as "this rescue dog saved 10 lives in the Turkey earthquake") is verified end-to-end on the real web; cases 002–011 are documented and evidence-locked. See `golden_cases/README.md`.

## Team

SourceTrail was designed and built for the UNESCO "Play Your Part" hackathon.

| Member | Role | Focus |
|---|---|---|
| **Jeswanth Sai Kanchara** | Team Lead & Systems Strategist | Systems architecture, MVP scope, strategy |
| **Pavan Indupudi** | Lead Systems & Machine Learning Engineer | A→G investigation engine, web/reverse-image providers, backend & tests |
| **Sai Durga Akshaya** | Research & Media Literacy Strategist | 100-person youth survey, product blueprint, golden-case dataset, pitch materials |

Built by students, for their own generation.

## Documentation

| Doc | Purpose |
|---|---|
| `docs/PROPOSAL.md` | Full project proposal (problem, research, solution, validation) |
| `docs/ENGINE-v0.1-freeze.md` | Engine v0.1 freeze declaration and amendments |
| `docs/PHASE-G-design.md` | Phase G "Play Your Part" guidance layer design |
| `docs/PLAY-YOUR-PART-v0.3.md` | v0.3 milestone: Your Part, Independence Lens, Evidence Checkmarks |
| `docs/experiments/real-web-a-f-validation.md` | Real-web A→F validation record |

## Image credits

- **Core-loop diagram** — `docs/proposal-figures/flow_core_loop.png` (part of the project proposal figures; see `docs/PROPOSAL.md`).
- **UI screenshot** — `UI.png`, captured from the Next.js investigation workspace.
- **UI demo** — `UI GIF.gif`, recorded walkthrough of the investigation workspace.

*Screenshot and demo courtesy of the SourceTrail team.*
