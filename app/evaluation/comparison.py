"""
Run-to-run comparison utilities.
"""

from typing import Any, Dict, List


def get_latest_two_runs(history: List[Dict[str, Any]]) -> tuple[Dict[str, Any] | None, Dict[str, Any] | None]:
    """
    Return the previous and latest runs if available.
    """
    if len(history) < 2:
        return None, history[-1] if history else None

    return history[-2], history[-1]


def compare_runs(previous: Dict[str, Any], current: Dict[str, Any]) -> Dict[str, Any]:
    """
    Compare two evaluation runs.
    """
    prev_avg = previous.get("average_score", 0.0)
    curr_avg = current.get("average_score", 0.0)

    delta = round(curr_avg - prev_avg, 3)

    prev_by_id = {item["id"]: item for item in previous.get("results", [])}
    curr_by_id = {item["id"]: item for item in current.get("results", [])}

    case_deltas = []
    for case_id, curr_case in curr_by_id.items():
        prev_case = prev_by_id.get(case_id)
        if not prev_case:
            continue

        case_delta = round(curr_case["overall_score"] - prev_case["overall_score"], 3)
        case_deltas.append(
            {
                "id": case_id,
                "previous_score": prev_case["overall_score"],
                "current_score": curr_case["overall_score"],
                "delta": case_delta,
            }
        )

    return {
        "previous_average": prev_avg,
        "current_average": curr_avg,
        "average_delta": delta,
        "case_deltas": case_deltas,
    }