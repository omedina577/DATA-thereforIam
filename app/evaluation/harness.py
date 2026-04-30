"""
Evaluation harness for the Scientific Research Assistant.
"""

from typing import Any, Dict, List

from app.evaluation.benchmarks import BENCHMARK_CASES
from app.evaluation.scoring import (
    extract_text_output,
    score_keyword_coverage,
    score_citations,
    score_nonempty_result,
    score_trace_agents,
    score_route,
    score_faithfulness,
    score_completeness,
    score_caution,
    aggregate_scores,
)


class EvaluationHarness:
    """
    Runs benchmark cases against the assistant and scores behavior.
    """

    def __init__(self, assistant) -> None:
        self.assistant = assistant

    def run_case(self, case: Dict[str, Any]) -> Dict[str, Any]:
        """
        Run a single benchmark case.
        """
        prompt = case["prompt"]

        route, result = self.assistant.handle_input(prompt)
        trace_text = self.assistant.get_trace_text()
        text_output = extract_text_output(result)

        component_scores = {
            "route_score": score_route(route, case["expected_route"]),
            "trace_score": score_trace_agents(trace_text, case["expected_agents"]),
            "content_score": score_nonempty_result(result),
            "keyword_score": score_keyword_coverage(text_output, case["must_include_any"]),
            "citation_score": score_citations(result, case["should_have_citations"]),
            "faithfulness_score": score_faithfulness(result, case["should_have_citations"]),
            "completeness_score": score_completeness(result),
            "caution_score": score_caution(result),
        }

        overall_score = aggregate_scores(component_scores)

        return {
            "id": case["id"],
            "prompt": prompt,
            "expected_route": case["expected_route"],
            "actual_route": route,
            "component_scores": component_scores,
            "overall_score": overall_score,
            "trace_text": trace_text,
            "text_output_preview": text_output[:800],
        }

    def run_all(self) -> List[Dict[str, Any]]:
        """
        Run all benchmark cases.
        """
        results = []
        for case in BENCHMARK_CASES:
            results.append(self.run_case(case))
        return results