from __future__ import annotations

import os
from pathlib import Path

from app.schemas.golden_case import GoldenCase


class GoldenCaseNotFoundError(FileNotFoundError):
    """Raised when a case id does not map to a case.json on disk."""


def _default_cases_dir() -> Path:
    """Resolve the golden_cases directory without duplicating ground truth.

    Overridable via SOURCETRAIL_GOLDEN_CASES_DIR; otherwise defaults to the
    repo-root golden_cases/ folder (this file lives in backend/app/datasets/,
    so three parents up is the repo root).
    """
    env_dir = os.environ.get("SOURCETRAIL_GOLDEN_CASES_DIR")
    if env_dir:
        return Path(env_dir)
    return Path(__file__).resolve().parents[3] / "golden_cases"


class GoldenCaseLoader:
    """Loads golden-case fixtures from disk into validated GoldenCase models.

    Exposes case.input, case.expected and case.engine_phases so tests and the
    engine share one source of ground truth.
    """

    def __init__(self, cases_dir: str | os.PathLike[str] | None = None) -> None:
        self.cases_dir = Path(cases_dir) if cases_dir else _default_cases_dir()

    def load(self, case_id: str) -> GoldenCase:
        path = self.cases_dir / case_id / "case.json"
        if not path.is_file():
            raise GoldenCaseNotFoundError(f"No golden case '{case_id}' at {path}")
        return GoldenCase.model_validate_json(path.read_text(encoding="utf-8"))

    def load_all(self) -> list[GoldenCase]:
        if not self.cases_dir.is_dir():
            return []
        return [
            self.load(entry.name)
            for entry in sorted(self.cases_dir.iterdir())
            if entry.is_dir() and (entry / "case.json").is_file()
        ]
