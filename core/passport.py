"""
core/passport.py - Material Passport: persistent pipeline state.

Tracks which stages completed, where outputs live, and pipeline metadata.
Saved as passport.yaml in the work directory.
"""

import yaml
import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Optional


class Passport:
    def __init__(self, work_dir: Path):
        self.work_dir = Path(work_dir)
        self.work_dir.mkdir(parents=True, exist_ok=True)
        self._path = self.work_dir / "passport.yaml"
        self._data = self._load()

    # --- persistence ----------------------------------------------------------

    def _load(self) -> dict:
        if self._path.exists():
            with self._path.open(encoding="utf-8") as f:
                return yaml.safe_load(f) or {}
        return {
            "created_at": datetime.utcnow().isoformat(),
            "work_dir": str(self.work_dir),
            "topic": "",
            "entry_stage": 1,
            "completed_stages": [],
            "stage_outputs": {},
            "checkpoints": [],
            "options": {},
        }

    def save(self):
        self._data["updated_at"] = datetime.utcnow().isoformat()
        with self._path.open("w", encoding="utf-8") as f:
            yaml.dump(self._data, f, allow_unicode=True, default_flow_style=False)

    # --- accessors ------------------------------------------------------------

    @property
    def topic(self) -> str:
        return self._data.get("topic", "")

    @topic.setter
    def topic(self, value: str):
        self._data["topic"] = value
        self.save()

    @property
    def options(self) -> dict:
        return self._data.setdefault("options", {})

    def set_option(self, key: str, value: Any):
        self._data.setdefault("options", {})[key] = value
        self.save()

    # --- stage tracking -------------------------------------------------------

    def stage_done(self, stage: str) -> bool:
        return stage in self._data.get("completed_stages", [])

    def mark_stage_done(self, stage: str, summary: str = ""):
        stages = self._data.setdefault("completed_stages", [])
        if stage not in stages:
            stages.append(stage)
        self._data.setdefault("stage_outputs", {})[stage] = summary
        checkpoint = {
            "stage": stage,
            "completed_at": datetime.utcnow().isoformat(),
            "hash": self._hash(summary),
        }
        self._data.setdefault("checkpoints", []).append(checkpoint)
        self.save()

    def stage_summary(self, stage: str) -> str:
        return self._data.get("stage_outputs", {}).get(stage, "")

    # --- handoff helpers ------------------------------------------------------

    def get_context(self, *stages: str) -> str:
        """Collect stage summaries for the given stage names."""
        parts = []
        for s in stages:
            summary = self.stage_summary(s)
            if summary:
                parts.append(f"=== Stage {s} summary ===\n{summary}")
        return "\n\n".join(parts)

    # --- utilities ------------------------------------------------------------

    @staticmethod
    def _hash(text: str) -> str:
        return hashlib.sha256(text.encode()).hexdigest()[:12]

    def display_status(self):
        print(f"\n{'-'*60}")
        print(f"  PIPELINE STATUS  -  {self.topic}")
        print(f"{'-'*60}")
        all_stages = [
            "1_research", "2_write",
            "2.5_integrity", "3_review",
            "4_revision", "3prime_rereview", "4prime_rerevise",
            "4.5_final_integrity", "5_finalize", "6_summary",
        ]
        for s in all_stages:
            mark = "[OK]" if self.stage_done(s) else "[ ]"
            print(f"  {mark}  Stage {s}")
        print(f"{'-'*60}\n")
