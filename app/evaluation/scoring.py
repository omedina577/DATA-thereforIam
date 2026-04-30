"""
Scoring utilities for evaluating answer quality and behavior.
"""

from typing import Any, Dict, List


def extract_text_output(result: Any) -> str:
    """
    Convert a structured result object into a single text blob for scoring.
    """
    if result is None:
        return ""

    parts: List[str] = []

    for attr in [
        "answer",
        "hypothesis",
        "verdict",
        "reasoning",
        "topic_summary",
    ]:
        value = getattr(result, attr, None)
        if isinstance(value, str):
            parts.append(value)

    for attr in [
        "key_points",
        "limitations",
        "supporting_evidence",
        "opposing_or_limiting_evidence",
        "evidence_gaps",
        "recommended_next_questions",
        "recommended_sources_to_add",
        "practical_next_steps",
        "current_understanding",
        "key_uncertainties",
    ]:
        value = getattr(result, attr, None)
        if isinstance(value, list):
            parts.extend(str(item) for item in value)

    return "\n".join(parts).lower()


def score_keyword_coverage(text_output: str, must_include_any: List[str]) -> float:
    """
    Score whether expected indicator phrases appear.
    """
    if not must_include_any:
        return 1.0

    matches = sum(1 for item in must_include_any if item.lower() in text_output)
    return min(matches / max(len(must_include_any), 1), 1.0)


def score_citations(result: Any, should_have_citations: bool) -> float:
    """
    Score whether citations are present when expected.
    """
    citations = getattr(result, "cited_sources", None)

    if should_have_citations:
        if citations and len(citations) > 0:
            return 1.0
        return 0.0

    return 1.0


def score_nonempty_result(result: Any) -> float:
    """
    Score whether the result has meaningful content.
    """
    text = extract_text_output(result)
    return 1.0 if len(text.strip()) > 40 else 0.0


def score_trace_agents(trace_text: str, expected_agents: List[str]) -> float:
    """
    Score whether expected agents appear in the trace.
    """
    if not expected_agents:
        return 1.0

    found = sum(1 for agent in expected_agents if agent in trace_text)
    return found / len(expected_agents)


def score_route(actual_route: str, expected_route: str) -> float:
    """
    Score whether the route matched expectation.
    """
    return 1.0 if actual_route == expected_route else 0.0


def score_faithfulness(result: Any, should_have_citations: bool) -> float:
    """
    Heuristic score for groundedness / source faithfulness.
    """
    text = extract_text_output(result)
    citations = getattr(result, "cited_sources", None)

    score = 0.0

    if len(text) > 80:
        score += 0.4

    if should_have_citations and citations and len(citations) > 0:
        score += 0.6
    elif not should_have_citations:
        score += 0.6

    return min(score, 1.0)


def score_completeness(result: Any) -> float:
    """
    Heuristic score for completeness of structured output.
    """
    score = 0.0

    for attr in ["answer", "reasoning", "topic_summary"]:
        value = getattr(result, attr, None)
        if isinstance(value, str) and value.strip():
            score += 0.25
            break

    for attr in [
        "key_points",
        "supporting_evidence",
        "recommended_next_questions",
        "current_understanding",
    ]:
        value = getattr(result, attr, None)
        if isinstance(value, list) and len(value) > 0:
            score += 0.35
            break

    for attr in [
        "limitations",
        "evidence_gaps",
        "key_uncertainties",
    ]:
        value = getattr(result, attr, None)
        if isinstance(value, list) and len(value) > 0:
            score += 0.4
            break

    return min(score, 1.0)


def score_caution(result: Any) -> float:
    """
    Heuristic score for scientific caution.
    Rewards uncertainty handling and limitations.
    """
    text = extract_text_output(result)

    caution_terms = [
        "uncertain",
        "insufficient",
        "limited",
        "may",
        "might",
        "could",
        "not directly supported",
        "speculative",
        "unclear",
        "barrier",
        "limitation",
    ]

    term_hits = sum(1 for term in caution_terms if term in text)
    limitation_count = 0

    for attr in ["limitations", "evidence_gaps", "key_uncertainties"]:
        value = getattr(result, attr, None)
        if isinstance(value, list):
            limitation_count += len(value)

    score = 0.0
    if term_hits >= 2:
        score += 0.5
    elif term_hits == 1:
        score += 0.25

    if limitation_count >= 2:
        score += 0.5
    elif limitation_count == 1:
        score += 0.25

    return min(score, 1.0)


def aggregate_scores(score_dict: Dict[str, float]) -> float:
    """
    Average all component scores.
    """
    if not score_dict:
        return 0.0
    return round(sum(score_dict.values()) / len(score_dict), 3)