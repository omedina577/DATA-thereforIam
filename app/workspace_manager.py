"""
Workspace/session persistence for the Scientific Research Assistant.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from app.config import BASE_DIR


WORKSPACE_DIR = BASE_DIR / "data" / "workspaces"


def ensure_workspace_dir() -> Path:
    WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)
    return WORKSPACE_DIR


def _safe_slug(text: str, fallback: str = "workspace") -> str:
    cleaned = "".join(ch.lower() if ch.isalnum() else "_" for ch in text[:80])
    cleaned = "_".join(part for part in cleaned.split("_") if part)
    return cleaned or fallback


def list_workspaces() -> List[Path]:
    ensure_workspace_dir()
    return sorted(WORKSPACE_DIR.glob("*.json"), key=lambda p: p.name.lower())


def save_workspace(name: str, data: Dict[str, Any]) -> Path:
    ensure_workspace_dir()
    slug = _safe_slug(name)
    path = WORKSPACE_DIR / f"{slug}.json"

    payload = {
        "name": name,
        "saved_at": datetime.now().isoformat(),
        "data": data,
    }

    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return path


def load_workspace(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def delete_workspace(path: Path) -> None:
    if path.exists():
        path.unlink()


def result_to_dict(route: str, result: Any) -> Dict[str, Any]:
    """
    Convert structured result objects into plain JSON-safe dicts.
    """
    if result is None:
        return {"route": route, "result": None}

    data: Dict[str, Any] = {"route": route, "result": {}}

    if route == "hypothesis":
        data["result"] = {
            "hypothesis": getattr(result, "hypothesis", ""),
            "verdict": getattr(result, "verdict", ""),
            "evidence_strength": getattr(result, "evidence_strength", ""),
            "evidence_type": getattr(result, "evidence_type", ""),
            "supporting_evidence": getattr(result, "supporting_evidence", []),
            "opposing_or_limiting_evidence": getattr(result, "opposing_or_limiting_evidence", []),
            "evidence_gaps": getattr(result, "evidence_gaps", []),
            "reasoning": getattr(result, "reasoning", ""),
            "confidence": getattr(result, "confidence", ""),
            "cited_sources": [
                {
                    "source_file": getattr(c, "source_file", ""),
                    "title": getattr(c, "title", None),
                    "authors": getattr(c, "authors", None),
                    "year": getattr(c, "year", None),
                    "url": getattr(c, "url", None),
                    "doi": getattr(c, "doi", None),
                    "pmid": getattr(c, "pmid", None),
                }
                for c in getattr(result, "cited_sources", [])
            ],
        }
    elif route == "plan":
        data["result"] = {
            "topic_summary": getattr(result, "topic_summary", ""),
            "current_understanding": getattr(result, "current_understanding", []),
            "key_uncertainties": getattr(result, "key_uncertainties", []),
            "recommended_next_questions": getattr(result, "recommended_next_questions", []),
            "recommended_sources_to_add": getattr(result, "recommended_sources_to_add", []),
            "practical_next_steps": getattr(result, "practical_next_steps", []),
        }
    else:
        data["result"] = {
            "answer": getattr(result, "answer", ""),
            "explanation_level": getattr(result, "explanation_level", ""),
            "key_points": getattr(result, "key_points", []),
            "evidence_strength": getattr(result, "evidence_strength", ""),
            "evidence_type": getattr(result, "evidence_type", ""),
            "limitations": getattr(result, "limitations", []),
            "confidence": getattr(result, "confidence", ""),
            "cited_sources": [
                {
                    "source_file": getattr(c, "source_file", ""),
                    "title": getattr(c, "title", None),
                    "authors": getattr(c, "authors", None),
                    "year": getattr(c, "year", None),
                    "url": getattr(c, "url", None),
                    "doi": getattr(c, "doi", None),
                    "pmid": getattr(c, "pmid", None),
                }
                for c in getattr(result, "cited_sources", [])
            ],
        }

    return data