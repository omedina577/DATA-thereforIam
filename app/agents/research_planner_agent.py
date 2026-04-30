"""
Research planner agent.

This agent creates practical next-step research guidance.
"""

from langchain_openai import ChatOpenAI

from app.schemas import ResearchPlan


class ResearchPlannerAgent:
    """
    Generates research plans from session state.
    """

    def __init__(self, llm: ChatOpenAI) -> None:
        self.llm = llm

    def plan(
        self,
        history: str,
        research_notes: str,
        active_topics: str,
        unresolved_claims: str,
        suggested_next_steps: str,
    ) -> ResearchPlan:
        """
        Generate a structured research plan.
        """
        structured_llm = self.llm.with_structured_output(ResearchPlan)

        prompt = f"""
You are a scientific research planner.

Use:
- recent conversation history
- research notes
- active topics
- unresolved claims
- suggested next steps

to build a practical research plan.

Recent conversation history:
{history}

Research notes:
{research_notes}

Active topics:
{active_topics}

Unresolved claims:
{unresolved_claims}

Suggested next steps:
{suggested_next_steps}

Instructions:
1. Summarize the main research topic.
2. Distinguish what is currently supported from what remains uncertain.
3. Recommend the best next questions.
4. Recommend useful new sources or source categories.
5. Suggest practical next actions such as experiments, comparisons, or literature review steps.

Return a response that contains:
- topic_summary
- current_understanding
- key_uncertainties
- recommended_next_questions
- recommended_sources_to_add
- practical_next_steps
"""
        return structured_llm.invoke(prompt)