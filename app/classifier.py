"""
Classifier module.

This file detects:
1. whether the user is asking a factual question or posing a hypothesis
2. likely complexity level of the question
"""

import re


def detect_question_type(user_input: str) -> str:
    """
    Detect whether the input is more likely a factual question or a hypothesis.

    Returns:
        str: "factual" or "hypothesis"
    """
    hypothesis_patterns = [
        r"\bi think\b",
        r"\bi hypothesize\b",
        r"\bmy hypothesis\b",
        r"\bcould it be\b",
        r"\bis it possible that\b",
        r"\bmay cause\b",
        r"\bmight cause\b",
        r"\bcan explain\b",
        r"\bdoes .* suggest\b",
        r"\bi suspect\b",
        r"\bwhat if\b",
    ]

    lowered = user_input.lower()

    for pattern in hypothesis_patterns:
        if re.search(pattern, lowered):
            return "hypothesis"

    return "factual"


def detect_explanation_level(user_input: str) -> str:
    """
    Infer likely explanation depth from the user's wording.

    Returns:
        str: beginner, intermediate, advanced, phd
    """
    lowered = user_input.lower()

    phd_keywords = [
        "epigenetic", "regulatory", "transcriptional", "allelic",
        "penetrance", "expressivity", "polygenic", "mechanistic",
        "causal inference", "genotype-phenotype", "chromatin",
        "pathway", "expression profile", "upstream", "downstream",
        "quantitative", "causality", "model", "framework"
    ]

    advanced_keywords = [
        "mutation", "inheritance", "gene expression", "phenotype",
        "genotype", "transcription", "translation", "dominant",
        "recessive", "molecular", "regulation", "mechanism",
        "signaling", "protein", "cellular"
    ]

    beginner_keywords = [
        "what is", "simple", "basic", "explain simply", "in simple terms"
    ]

    if any(keyword in lowered for keyword in phd_keywords):
        return "phd"

    if any(keyword in lowered for keyword in advanced_keywords):
        return "advanced"

    if any(keyword in lowered for keyword in beginner_keywords):
        return "beginner"

    return "intermediate"