"""
Speculative futures agent.

This agent handles science-fiction-adjacent or highly speculative scientific questions.
"""

from langchain_openai import ChatOpenAI


class SpeculativeFuturesAgent:
    """
    Separates current science from plausible extrapolation and speculation.
    """

    def __init__(self, llm: ChatOpenAI) -> None:
        self.llm = llm

    def analyze(self, user_input: str, context: str, history: str, research_notes: str) -> str:
        """
        Return a structured speculative analysis in plain text.
        """
        prompt = f"""
You are a speculative scientific futures analyst.

Use:
- retrieved scientific context
- recent conversation history
- research notes

to analyze a speculative or science-fiction-adjacent question.

Recent conversation history:
{history}

Research notes:
{research_notes}

Retrieved context:
{context}

User input:
{user_input}

Instructions:
1. Use ONLY the retrieved context for current factual support.
2. Separate your response into these parts:
   - Current science
   - Real-world parallels
   - Plausible path forward
   - Major barriers or uncertainties
3. Do not present speculation as established fact.
4. If the idea is too weakly grounded, say so clearly.
5. Keep the explanation scientifically thoughtful and honest.

Return a concise multi-paragraph answer with those four labeled sections.
"""
        response = self.llm.invoke(prompt)
        return response.content.strip()