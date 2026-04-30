"""
Mechanism explainer agent.

This agent explains how something works mechanistically.
"""

from langchain_openai import ChatOpenAI


class MechanismExplainerAgent:
    """
    Produces mechanism-focused explanations.
    """

    def __init__(self, llm: ChatOpenAI) -> None:
        self.llm = llm

    def explain(self, user_input: str, context: str, history: str, research_notes: str) -> str:
        """
        Return a mechanism-focused explanation using the retrieved context.
        """
        prompt = f"""
You are a scientific mechanism explainer.

Use:
- retrieved context
- recent conversation history
- research notes

to explain the mechanism relevant to the user's question.

Recent conversation history:
{history}

Research notes:
{research_notes}

Retrieved context:
{context}

User input:
{user_input}

Instructions:
1. Use ONLY the retrieved context for factual support.
2. Explain the mechanism step by step if possible.
3. Distinguish clearly between:
   - known mechanism
   - likely mechanism
   - unclear or missing mechanism
4. Be concise but scientifically precise.
5. If the mechanism is not directly supported in the context, say so.

Return a short mechanism explanation in paragraph form.
"""
        response = self.llm.invoke(prompt)
        return response.content.strip()