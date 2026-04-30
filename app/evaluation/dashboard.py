"""
Simple scoring dashboard for evaluation results.
"""

from typing import Dict, Any, List


def render_eval_dashboard(results: List[Dict[str, Any]]) -> str:
    """
    Render a simple text dashboard for one run.
    """
    if not results:
        return "No evaluation results available."

    avg_score = round(sum(r["overall_score"] for r in results) / len(results), 3)

    component_names = {}
    for result in results:
        for key, value in result["component_scores"].items():
            component_names.setdefault(key, []).append(value)

    lines = []
    lines.append("Evaluation Dashboard")
    lines.append("=" * 60)
    lines.append(f"Cases Run: {len(results)}")
    lines.append(f"Average Overall Score: {avg_score}")
    lines.append("")

    lines.append("Average Component Scores:")
    for component, values in component_names.items():
        avg = round(sum(values) / len(values), 3)
        lines.append(f"- {component}: {avg}")

    lines.append("")
    lines.append("Per-Case Scores:")
    for result in results:
        lines.append(f"- {result['id']}: {result['overall_score']}")

    return "\n".join(lines)


def render_run_comparison_dashboard(comparison: Dict[str, Any]) -> str:
    """
    Render a simple text dashboard for comparing two runs.
    """
    lines = []
    lines.append("Run-to-Run Comparison")
    lines.append("=" * 60)
    lines.append(f"Previous Average: {comparison['previous_average']}")
    lines.append(f"Current Average:  {comparison['current_average']}")
    lines.append(f"Delta:            {comparison['average_delta']}")
    lines.append("")

    lines.append("Case Deltas:")
    for item in comparison["case_deltas"]:
        lines.append(
            f"- {item['id']}: {item['previous_score']} -> {item['current_score']} (delta {item['delta']})"
        )

    return "\n".join(lines)