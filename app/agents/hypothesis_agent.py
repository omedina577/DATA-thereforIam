"""
Hypothesis agent.

This agent evaluates scientific hypotheses.
"""

from langchain_openai import ChatOpenAI

from app.prompts import HYPOTHESIS_PROMPT
from app.schemas import ScientificHypothesisEvaluation


class HypothesisAgent:
    """
    Evaluates whether a scientific hypothesis is supported.
    """

    def __init__(self, llm: ChatOpenAI) -> None:
        self.llm = llm

    def evaluate(
        self,
        hypothesis: str,
        context: str,
        history: str,
        research_notes: str,
    ) -> ScientificHypothesisEvaluation:
        structured_llm = self.llm.with_structured_output(
            ScientificHypothesisEvaluation
        )

        prompt = HYPOTHESIS_PROMPT.format(
            history=history,
            research_notes=research_notes,
            context=context,
            hypothesis=hypothesis
        )

        response = structured_llm.invoke(prompt)

        return response