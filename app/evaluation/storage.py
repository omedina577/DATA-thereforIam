"""
Persistent storage for evaluation runs.
"""

import json
from datetime import datetime
from typing import Any, Dict, List

from app.config import EVAL_DIR, EVAL_HISTORY_PATH


def _ensure_eval_dir() -> None:
    EVAL_DIR.mkdir(parents=True, exist_ok=True)


def load_eval_history() -> List[Dict[str, Any]]:
    """
    Load all stored evaluation runs.
    """
    _ensure_eval_dir()

    if not EVAL_HISTORY_PATH.exists():
        return []

    try:
        return json.loads(EVAL_HISTORY_PATH.read_text(encoding="utf-8"))
    except Exception:
        return []


def save_eval_run(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Save one evaluation run to history.
    """
    _ensure_eval_dir()

    history = load_eval_history()

    run_record = {
        "timestamp": datetime.utcnow().isoformat(),
        "results": results,
        "average_score": round(
            sum(item["overall_score"] for item in results) / max(len(results), 1),
            3
        ),
    }

    history.append(run_record)

    EVAL_HISTORY_PATH.write_text(
        json.dumps(history, indent=2),
        encoding="utf-8"
    )

    return run_record