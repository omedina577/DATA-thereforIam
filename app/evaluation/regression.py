"""
Regression checks for the Scientific Research Assistant.
"""

from typing import List, Dict, Any


def evaluate_regressions(results: List[Dict[str, Any]], min_overall_score: float = 0.65) -> List[str]:
    """
    Return a list of regression failures.
    """
    failures: List[str] = []

    for result in results:
        case_id = result["id"]
        overall = result["overall_score"]
        route_expected = result["expected_route"]
        route_actual = result["actual_route"]

        if overall < min_overall_score:
            failures.append(
                f"{case_id}: overall score too low ({overall} < {min_overall_score})"
            )

        if route_actual != route_expected:
            failures.append(
                f"{case_id}: route mismatch (expected {route_expected}, got {route_actual})"
            )

        trace_score = result["component_scores"].get("trace_score", 0.0)
        if trace_score < 0.6:
            failures.append(
                f"{case_id}: missing expected agent trace coverage ({trace_score})"
            )

        content_score = result["component_scores"].get("content_score", 0.0)
        if content_score < 1.0:
            failures.append(
                f"{case_id}: output content too weak or empty"
            )

    return failures