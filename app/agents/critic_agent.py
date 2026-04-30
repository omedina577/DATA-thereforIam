"""
Critic agent.

This agent challenges the current result by identifying:
1. assumptions
2. weaknesses
3. overconfidence
4. alternative explanations
"""

from typing import List
from langchain_openai import ChatOpenAI


class CriticAgent:
    """
    Produces a short critique of an intermediate result.
    """

    def __init__(self, llm: ChatOpenAI) -> None:
        self.llm = llm

    def critique(self, user_input: str, context: str, draft_summary: str) -> List[str]:
        prompt = f"""
You are a skeptical scientific critic.

User input:
{user_input}

Retrieved context:
{context}

Draft summary:
{draft_summary}

Your task:
Identify possible weaknesses in the draft summary.

Return a concise bullet list of:
- possible assumptions
- missing evidence
- alternative explanations
- places where confidence may be too high

Be concise and scientifically cautious.
"""

        response = self.llm.invoke(prompt)
        text = response.content.strip()

        lines = [
            line.lstrip("- ").strip()
            for line in text.splitlines()
            if line.strip()
        ]

        return lines[:6]