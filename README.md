# SourceTrail

> **Don't just check the claim. Trace the story.**

SourceTrail is an AI-assisted, youth-centered **Media and Information Literacy (MIL)** platform that helps young people investigate suspicious digital content — screenshots, images, text, or URLs — without outsourcing their judgment to an automated "truth score."

Instead of reducing a complex information problem to True/False, SourceTrail reconstructs the journey of information: where it came from, how its context changed, what evidence supports the current interpretation, and what the user can learn so they can verify similar content independently.

Built for the UNESCO **"Play Your Part: Youth Designing the Future of Media and Information Literacy"** theme.

## The core loop

```
TRACE  →  Find where it came from.
CONTEXT → Discover what changed.
VERIFY  →  Examine the evidence.
LEARN  →   Build your verification skills.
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

## Documentation

| Doc | Purpose |
|---|---|
| `docs/PROPOSAL.md` | Full project proposal (problem, research, solution, validation) |
| `docs/ENGINE-v0.1-freeze.md` | Engine v0.1 freeze declaration and amendments |
| `docs/PHASE-G-design.md` | Phase G "Play Your Part" guidance layer design |
| `docs/PLAY-YOUR-PART-v0.3.md` | v0.3 milestone: Your Part, Independence Lens, Evidence Checkmarks |
| `docs/experiments/real-web-a-f-validation.md` | Real-web A→F validation record |
