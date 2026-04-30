"""
Evidence agent.

This agent extracts evidence-focused reasoning for factual questions.
"""

from langchain_openai import ChatOpenAI

from app.prompts import QUESTION_ANSWER_PROMPT
from app.schemas import ScientificAnswer


class EvidenceAgent:
    """
    Produces structured factual scientific answers.
    """

    def __init__(self, llm: ChatOpenAI) -> None:
        self.llm = llm

    def analyze(
        self,
        question: str,
        context: str,
        history: str,
        research_notes: str,
        explanation_level: str,
    ) -> ScientificAnswer:
        structured_llm = self.llm.with_structured_output(ScientificAnswer)

        prompt = QUESTION_ANSWER_PROMPT.format(
            history=history,
            research_notes=research_notes,
            context=context,
            question=question
        )

        response = structured_llm.invoke(prompt)
        response.explanation_level = explanation_level

        return response