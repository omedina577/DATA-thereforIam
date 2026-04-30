"""
Synthesis agent.

This agent combines the outputs of other agents into the final response.
"""

from typing import List, Optional


class SynthesisAgent:
    """
    Merges specialist-agent outputs into the final result.
    """

    def synthesize_factual(
        self,
        result,
        citations,
        critique_points: List[str],
        mechanism_explanation: Optional[str] = None,
        speculative_analysis: Optional[str] = None,
    ):
        merged_limitations = list(result.limitations)

        for point in critique_points:
            if point and point not in merged_limitations:
                merged_limitations.append(point)

        if mechanism_explanation:
            result.key_points.append(f"Mechanism note: {mechanism_explanation}")

        if speculative_analysis:
            result.limitations.append(
                "Speculative analysis was included. Distinguish carefully between current evidence and extrapolation."
            )
            result.answer = f"{result.answer}\n\nSpeculative Analysis:\n{speculative_analysis}"

        result.limitations = merged_limitations[:8]
        result.cited_sources = citations

        return result

    def synthesize_hypothesis(
        self,
        result,
        citations,
        critique_points: List[str],
        mechanism_explanation: Optional[str] = None,
        speculative_analysis: Optional[str] = None,
    ):
        merged_gaps = list(result.evidence_gaps)

        for point in critique_points:
            if point and point not in merged_gaps:
                merged_gaps.append(point)

        if mechanism_explanation:
            result.reasoning = f"{result.reasoning}\n\nMechanism note: {mechanism_explanation}"

        if speculative_analysis:
            result.reasoning = f"{result.reasoning}\n\nSpeculative analysis:\n{speculative_analysis}"

        result.evidence_gaps = merged_gaps[:8]
        result.cited_sources = citations

        return result