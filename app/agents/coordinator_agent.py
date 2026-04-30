"""
Coordinator agent.

This agent decides:
1. what kind of request the user made
2. which specialist agents should run
3. what execution path to follow
"""


class CoordinatorAgent:
    """
    Routes work to the appropriate agents.
    """

    def route(self, user_input: str) -> dict:
        """
        Decide how to process the user request.

        Returns:
            dict: Routing instructions
        """
        lowered = user_input.lower()

        hypothesis_patterns = [
            "i think", "i hypothesize", "my hypothesis", "could it be",
            "is it possible that", "may cause", "might cause", "can explain",
            "i suspect", "what if"
        ]
        question_type = "hypothesis" if any(p in lowered for p in hypothesis_patterns) else "factual"

        mechanism_markers = [
            "how does", "how do", "mechanism", "pathway",
            "how could", "how might", "step by step",
        ]

        speculative_markers = [
            "science fiction", "sci-fi", "speculative", "future",
            "eventually", "could we", "could humans",
            "is it possible to", "what would it take",
        ]

        planning_markers = [
            "what should i research next", "what next", "research plan",
            "how do i validate", "what experiments", "what sources should i add",
            "next steps",
        ]

        return {
            "question_type": question_type,
            "use_hypothesis_agent": question_type == "hypothesis",
            "use_mechanism_agent": any(marker in lowered for marker in mechanism_markers),
            "use_speculative_agent": any(marker in lowered for marker in speculative_markers),
            "use_planner_agent": any(marker in lowered for marker in planning_markers),
            "use_critic_agent": True,
            "use_synthesis_agent": True,
        }