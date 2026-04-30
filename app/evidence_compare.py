"""
Source comparison and evidence conflict detection helpers.
"""

from __future__ import annotations

from collections import Counter
from typing import Any, Dict, List


def _normalize(text: str) -> str:
    return (text or "").strip().lower()


def compare_scholarly_results(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Compare scholarly results at a lightweight metadata level.
    """
    if not results:
        return {
            "top_journals": [],
            "year_distribution": {},
            "common_terms": [],
            "possible_conflicts": [],
            "summary": "No scholarly results available for comparison.",
        }

    journal_counts = Counter((item.get("journal") or "Unknown journal") for item in results)
    year_counts = Counter((item.get("year") or "Unknown") for item in results)

    title_terms = Counter()
    for item in results:
        title = _normalize(item.get("title", ""))
        for token in title.split():
            if len(token) > 4:
                title_terms[token] += 1

    common_terms = [term for term, _ in title_terms.most_common(10)]

    possible_conflicts = []
    years = sorted([y for y in year_counts.keys() if str(y).isdigit()])
    if years:
        possible_conflicts.append(
            f"The selected sources span publication years from {years[0]} to {years[-1]}, which may reflect older and newer interpretations."
        )

    if len(journal_counts) >= 3:
        possible_conflicts.append(
            "The results come from multiple journals, which may indicate differing emphasis, methods, or conclusions."
        )

    return {
        "top_journals": journal_counts.most_common(5),
        "year_distribution": dict(year_counts),
        "common_terms": common_terms,
        "possible_conflicts": possible_conflicts,
        "summary": "Comparison generated from the selected scholarly results.",
    }


def detect_conflicts_from_result(route: str, result: Any) -> Dict[str, Any]:
    """
    Detect evidence tension/conflict from assistant outputs.
    """
    if result is None:
        return {
            "has_conflict": False,
            "conflict_summary": "No result available.",
            "supporting_count": 0,
            "opposing_count": 0,
            "gaps_count": 0,
        }

    if route == "hypothesis":
        supporting = getattr(result, "supporting_evidence", []) or []
        opposing = getattr(result, "opposing_or_limiting_evidence", []) or []
        gaps = getattr(result, "evidence_gaps", []) or []

        has_conflict = len(supporting) > 0 and len(opposing) > 0
        if has_conflict:
            summary = "The current evidence contains both supporting and opposing or limiting points."
        elif len(opposing) > 0:
            summary = "The current evidence appears more limited or critical than supportive."
        elif len(supporting) > 0:
            summary = "The current evidence appears more supportive than conflicting."
        else:
            summary = "No clear support/opposition pattern was detected."

        return {
            "has_conflict": has_conflict,
            "conflict_summary": summary,
            "supporting_count": len(supporting),
            "opposing_count": len(opposing),
            "gaps_count": len(gaps),
        }

    limitations = getattr(result, "limitations", []) or []
    key_points = getattr(result, "key_points", []) or []

    return {
        "has_conflict": len(limitations) > 0 and len(key_points) > 0,
        "conflict_summary": (
            "The answer includes both key claims and limitations, suggesting partial uncertainty."
            if len(limitations) > 0 else
            "No strong internal conflict signal detected."
        ),
        "supporting_count": len(key_points),
        "opposing_count": len(limitations),
        "gaps_count": len(limitations),
    }