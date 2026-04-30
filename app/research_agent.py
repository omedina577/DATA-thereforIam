"""
Scientific research assistant module with multi-agent orchestration and tracing.
"""
import time
from collections import Counter
from typing import List

from langchain_openai import ChatOpenAI
from app.agents.conflict_detection_agent import ConflictDetectionAgent
from app.agents.coordinator_agent import CoordinatorAgent
from app.agents.scout_agent import ScoutAgent
from app.agents.evidence_agent import EvidenceAgent
from app.agents.hypothesis_agent import HypothesisAgent
from app.agents.critic_agent import CriticAgent
from app.agents.synthesis_agent import SynthesisAgent
from app.agents.mechanism_explainer_agent import MechanismExplainerAgent
from app.agents.research_planner_agent import ResearchPlannerAgent
from app.agents.speculative_futures_agent import SpeculativeFuturesAgent

from app.analysis import (
    score_documents_against_query,
    extract_source_topics,
    cluster_sources_by_topic_overlap,
    enrich_ranked_sources,
)
from app.classifier import detect_explanation_level
from app.config import OPENAI_API_KEY
from app.memory import SessionMemory
from app.prompts import FOLLOW_UP_PROMPT
from app.schemas import (
    FollowUpSuggestions,
    ResearchPlan,
    RankedSource,
    LiteratureCluster,
    LiteratureMap,
)
from app.tracing import TraceSession
from app.vector_store import load_vector_store, build_vector_store, sources_changed
from app.visuals import save_source_distribution_chart, save_topic_frequency_chart


class ScientificResearchAssistant:
    def __init__(self) -> None:
        self.llm = ChatOpenAI(
            model="gpt-4o-mini",
            temperature=0,
            openai_api_key=OPENAI_API_KEY
        )

        self.memory = SessionMemory.load()
        self.trace = TraceSession()
        self.trace_enabled = True

        self.pending_rebuild = sources_changed()

        if self.pending_rebuild:
            print("\n[NOTICE] Source files changed. Rebuild is pending.")

        self.vector_store = load_vector_store()

        self.coordinator = CoordinatorAgent()
        self.scout = ScoutAgent(self.vector_store)
        self.evidence_agent = EvidenceAgent(self.llm)
        self.hypothesis_agent = HypothesisAgent(self.llm)
        self.critic_agent = CriticAgent(self.llm)
        self.synthesis_agent = SynthesisAgent()
        self.mechanism_agent = MechanismExplainerAgent(self.llm)
        self.research_planner_agent = ResearchPlannerAgent(self.llm)
        self.speculative_agent = SpeculativeFuturesAgent(self.llm)

        self.conflict_agent = ConflictDetectionAgent()
        self.latest_conflict_analysis = None

    def _trace(self, agent: str, action: str, details: dict | None = None) -> None:
        if self.trace_enabled:
            self.trace.add_event(agent=agent, action=action, details=details or {})

    def clear_trace(self) -> None:
        self.trace.clear()

    def get_trace_text(self) -> str:
        return self.trace.to_pretty_text()

    def get_trace_json(self) -> str:
        return self.trace.to_json()

    def inspect_retrieved_chunks(self, query: str, k: int = 6) -> List[dict]:
        self._trace("ScientificResearchAssistant", "inspect_retrieved_chunks_called", {"query": query, "k": k})

        docs = self.scout.retrieve_documents(query, k=k)
        self._trace("ScoutAgent", "retrieve_documents", {"query": query, "retrieved_count": len(docs)})

        inspection = []
        for doc in docs:
            inspection.append(
                {
                    "source": doc.metadata.get("source", "unknown_source"),
                    "title": doc.metadata.get("title"),
                    "year": doc.metadata.get("year"),
                    "doi": doc.metadata.get("doi"),
                    "pmid": doc.metadata.get("pmid"),
                    "page_label": doc.metadata.get("page_label"),
                    "section": doc.metadata.get("section"),
                    "preview": doc.page_content[:500]
                }
            )

        return inspection

    def handle_input(self, user_input: str):
        self.clear_trace()
        self._trace("ScientificResearchAssistant", "handle_input_called", {"user_input": user_input})

        route = self.coordinator.route(user_input)
        question_type = route["question_type"]
        self._trace("CoordinatorAgent", "route_request", route)

        self.memory.add_active_topic(user_input[:120])

        docs = self.scout.retrieve_documents(user_input, k=6)
        self._trace("ScoutAgent", "retrieve_documents", {"query": user_input, "retrieved_count": len(docs)})

        context = self.scout.format_context(docs)
        self._trace("ScoutAgent", "format_context", {"context_length": len(context)})

        citations = self.scout.extract_enriched_sources(docs)
        self._trace("ScoutAgent", "extract_enriched_sources", {"citation_count": len(citations)})

        history = self.memory.get_recent_history()
        research_notes = self.memory.get_research_notes()

        if route["use_planner_agent"]:
            self._trace("ResearchPlannerAgent", "plan_called")
            result = self.research_planner_agent.plan(
                history=history,
                research_notes=research_notes,
                active_topics=self.memory.get_active_topics_text(),
                unresolved_claims=self.memory.get_unresolved_claims_text(),
                suggested_next_steps=self.memory.get_suggested_next_steps_text(),
            )
            self._trace("ResearchPlannerAgent", "plan_completed", {"topic_summary": result.topic_summary})
            return "plan", result

        mechanism_explanation = None
        if route["use_mechanism_agent"]:
            self._trace("MechanismExplainerAgent", "explain_called")
            mechanism_explanation = self.mechanism_agent.explain(
                user_input=user_input,
                context=context,
                history=history,
                research_notes=research_notes,
            )
            self._trace("MechanismExplainerAgent", "explain_completed", {"text_length": len(mechanism_explanation)})

        speculative_analysis = None
        if route["use_speculative_agent"]:
            self._trace("SpeculativeFuturesAgent", "analyze_called")
            speculative_analysis = self.speculative_agent.analyze(
                user_input=user_input,
                context=context,
                history=history,
                research_notes=research_notes,
            )
            self._trace("SpeculativeFuturesAgent", "analyze_completed", {"text_length": len(speculative_analysis)})

        if route["use_hypothesis_agent"]:
            self._trace("HypothesisAgent", "evaluate_called")
            result = self.hypothesis_agent.evaluate(
                hypothesis=user_input,
                context=context,
                history=history,
                research_notes=research_notes,
            )
            self._trace("HypothesisAgent", "evaluate_completed", {"verdict": result.verdict})

            draft_summary = f"Verdict: {result.verdict}. Reasoning: {result.reasoning}"

            critique_points = []
            if route["use_critic_agent"]:
                self._trace("CriticAgent", "critique_called")
                critique_points = self.critic_agent.critique(
                    user_input=user_input,
                    context=context,
                    draft_summary=draft_summary
                )
                self._trace("CriticAgent", "critique_completed", {"critique_count": len(critique_points)})

            self._trace("SynthesisAgent", "synthesize_hypothesis_called")
            final_result = self.synthesis_agent.synthesize_hypothesis(
                result=result,
                citations=citations,
                critique_points=critique_points,
                mechanism_explanation=mechanism_explanation,
                speculative_analysis=speculative_analysis,
            )
            self._trace("SynthesisAgent", "synthesize_hypothesis_completed")

            self.memory.add_turn(user_input, draft_summary, "hypothesis")
            self.memory.add_research_note(draft_summary)

            if final_result.verdict in {"weakly supported", "insufficient evidence"}:
                self.memory.add_unresolved_claim(user_input)

            for gap in final_result.evidence_gaps:
                self.memory.add_suggested_next_step(gap)

            return question_type, final_result

        explanation_level = detect_explanation_level(user_input)
        self._trace("ScientificResearchAssistant", "detect_explanation_level", {"explanation_level": explanation_level})

        self._trace("EvidenceAgent", "analyze_called")
        result = self.evidence_agent.analyze(
            question=user_input,
            context=context,
            history=history,
            research_notes=research_notes,
            explanation_level=explanation_level,
        )
        self._trace("EvidenceAgent", "analyze_completed", {"confidence": result.confidence})

        draft_summary = f"Answer: {result.answer}"

        critique_points = []
        if route["use_critic_agent"]:
            self._trace("CriticAgent", "critique_called")
            critique_points = self.critic_agent.critique(
                user_input=user_input,
                context=context,
                draft_summary=draft_summary
            )
            self._trace("CriticAgent", "critique_completed", {"critique_count": len(critique_points)})

        self._trace("SynthesisAgent", "synthesize_factual_called")
        final_result = self.synthesis_agent.synthesize_factual(
            result=result,
            citations=citations,
            critique_points=critique_points,
            mechanism_explanation=mechanism_explanation,
            speculative_analysis=speculative_analysis,
        )
        self._trace("SynthesisAgent", "synthesize_factual_completed")

        self.memory.add_turn(user_input, draft_summary, "factual")
        self.memory.add_research_note(draft_summary)

        for limitation in final_result.limitations:
            self.memory.add_suggested_next_step(limitation)

        return question_type, final_result

    def suggest_follow_ups(self) -> FollowUpSuggestions:
        self.clear_trace()
        self._trace("ScientificResearchAssistant", "suggest_follow_ups_called")

        structured_llm = self.llm.with_structured_output(FollowUpSuggestions)

        prompt = FOLLOW_UP_PROMPT.format(
            history=self.memory.get_recent_history(),
            research_notes=self.memory.get_research_notes(),
            active_topics=self.memory.get_active_topics_text(),
            unresolved_claims=self.memory.get_unresolved_claims_text(),
        )

        response = structured_llm.invoke(prompt)
        self._trace("ScientificResearchAssistant", "suggest_follow_ups_completed", {"question_count": len(response.suggested_follow_up_questions)})

        for step in response.suggested_follow_up_questions:
            self.memory.add_suggested_next_step(step)

        for claim in response.unresolved_claims:
            self.memory.add_unresolved_claim(claim)

        return response

    def generate_research_plan(self) -> ResearchPlan:
        self.clear_trace()
        self._trace("ScientificResearchAssistant", "generate_research_plan_called")

        result = self.research_planner_agent.plan(
            history=self.memory.get_recent_history(),
            research_notes=self.memory.get_research_notes(),
            active_topics=self.memory.get_active_topics_text(),
            unresolved_claims=self.memory.get_unresolved_claims_text(),
            suggested_next_steps=self.memory.get_suggested_next_steps_text(),
        )

        self._trace("ResearchPlannerAgent", "plan_completed", {"topic_summary": result.topic_summary})
        return result

    def summarize_open_questions(self) -> str:
        self.clear_trace()
        self._trace("ScientificResearchAssistant", "summarize_open_questions_called")

        unresolved = self.memory.get_unresolved_claims_text()
        next_steps = self.memory.get_suggested_next_steps_text()

        return (
            "\nOpen Questions / Unresolved Claims:\n"
            f"{unresolved}\n\n"
            "Suggested Next Steps:\n"
            f"{next_steps}"
        )

    def generate_literature_map(self, query: str) -> LiteratureMap:
        self.clear_trace()
        self._trace("ScientificResearchAssistant", "generate_literature_map_called", {"query": query})

        docs = self.scout.retrieve_documents(query, k=10)
        self._trace("ScoutAgent", "retrieve_documents", {"query": query, "retrieved_count": len(docs)})

        scores = score_documents_against_query(docs, query)
        self._trace("Analysis", "score_documents_against_query", {"scored_sources": len(scores)})

        source_topics = extract_source_topics(docs)
        self._trace("Analysis", "extract_source_topics", {"source_topic_count": len(source_topics)})

        clusters_raw = cluster_sources_by_topic_overlap(source_topics)
        self._trace("Analysis", "cluster_sources_by_topic_overlap", {"cluster_count": len(clusters_raw)})

        ranked_raw = enrich_ranked_sources(scores, source_topics)
        self._trace("Analysis", "enrich_ranked_sources", {"ranked_count": len(ranked_raw)})

        major_theme_counter = Counter()
        for topics in source_topics.values():
            major_theme_counter.update(topics)

        major_themes = [term for term, _ in major_theme_counter.most_common(8)]

        ranked_sources = [
            RankedSource(**item) for item in ranked_raw[:8]
        ]

        clusters = []
        for cluster in clusters_raw:
            summary = (
                f"This cluster groups sources that overlap around terms such as "
                f"{', '.join(cluster['top_terms'][:4])}."
            )
            clusters.append(
                LiteratureCluster(
                    cluster_name=cluster["cluster_name"],
                    source_files=cluster["source_files"],
                    top_terms=cluster["top_terms"],
                    summary=summary,
                )
            )

        gaps = []
        if len(clusters) > 1:
            gaps.append("The literature appears split across multiple subtopic clusters.")
        if len(major_themes) < 3:
            gaps.append("The current literature sample may be narrow for this query.")
        if not gaps:
            gaps.append("No major structural gaps detected from current retrieval, but deeper review may still be needed.")

        return LiteratureMap(
            active_query=query,
            top_sources=ranked_sources,
            clusters=clusters,
            major_themes=major_themes,
            possible_conflicts_or_gaps=gaps,
        )

    def generate_visual_aids(self, query: str) -> dict:
        self.clear_trace()
        self._trace("ScientificResearchAssistant", "generate_visual_aids_called", {"query": query})

        docs = self.scout.retrieve_documents(query, k=10)
        self._trace("ScoutAgent", "retrieve_documents", {"query": query, "retrieved_count": len(docs)})

        source_counts = Counter(doc.metadata.get("source", "unknown_source") for doc in docs)

        all_terms = []
        for doc in docs:
            all_terms.extend(
                extract_source_topics([doc], top_n=5).get(doc.metadata.get("source", "unknown_source"), [])
            )

        source_chart = save_source_distribution_chart(
            dict(source_counts),
            filename="source_distribution.png"
        )
        topic_chart = save_topic_frequency_chart(
            all_terms,
            filename="topic_frequency.png"
        )

        self._trace("Visuals", "charts_generated", {
            "source_chart": str(source_chart),
            "topic_chart": str(topic_chart),
        })

        return {
            "source_distribution_chart": str(source_chart),
            "topic_frequency_chart": str(topic_chart),
            "source_distribution_data": dict(source_counts),
        }

    def rebuild_index(self, progress_callback=None, force_rebuild: bool = False) -> None:
        """
        Manually rebuild the vector index when needed.
        """
        self.vector_store = None
        time.sleep(1)

        build_vector_store(
            progress_callback=progress_callback,
            force_rebuild=force_rebuild,
        )

        self.vector_store = load_vector_store()
        self.scout = ScoutAgent(self.vector_store)
        self.pending_rebuild = False