"""
Main application entry point.
"""

from app.research_agent import ScientificResearchAssistant
from app.source_ingest import add_source_from_url, add_source_from_identifier
from app.vector_store import build_vector_store
from app.visuals import ascii_bar_chart

from app.evaluation.harness import EvaluationHarness
from app.evaluation.regression import evaluate_regressions
from app.evaluation.storage import save_eval_run, load_eval_history
from app.evaluation.comparison import get_latest_two_runs, compare_runs
from app.evaluation.dashboard import render_eval_dashboard, render_run_comparison_dashboard


def print_help() -> None:
    print("\nScientific Research Assistant")
    print("Type a scientific question or hypothesis directly.")
    print("\nCommands:")
    print("/help                     Show this help message")
    print("/inspect <query>          Inspect retrieved chunks")
    print("/add <url>                Add source from URL")
    print("/add-doi <doi>            Add source from DOI via Crossref")
    print("/add-pmid <pmid>          Add source from PMID via PubMed")
    print("/followups                Suggest follow-up questions and source topics")
    print("/plan                     Generate a research plan")
    print("/open                     Show unresolved claims and suggested next steps")
    print("/map <query>              Generate a literature map")
    print("/visualize <query>        Generate graphs and simple visual aids")
    print("/trace                    Show the latest agent trace")
    print("/trace-json               Show the latest agent trace as JSON")
    print("/memory-reset             Clear persistent session memory")
    print("/eval                     Run benchmark evaluation harness")
    print("/eval-dashboard           Show dashboard for latest saved evaluation run")
    print("/eval-compare             Compare the latest two saved evaluation runs")


def print_citations(citations) -> None:
    print("\nSources:")
    if not citations:
        print("- No sources returned")
        return

    for citation in citations:
        print(f"- File: {citation.source_file}")
        if citation.title:
            print(f"  Title: {citation.title}")
        if citation.authors:
            print(f"  Authors: {', '.join(citation.authors)}")
        if citation.year:
            print(f"  Year: {citation.year}")
        if citation.doi:
            print(f"  DOI: {citation.doi}")
        if citation.pmid:
            print(f"  PMID: {citation.pmid}")
        if citation.url:
            print(f"  URL: {citation.url}")


def print_answer_result(result) -> None:
    print("\nAnswer:")
    print(result.answer)

    print("\nDetected Explanation Level:")
    print(result.explanation_level)

    print("\nKey Points:")
    for point in result.key_points:
        print(f"- {point}")

    print("\nEvidence Strength:")
    print(result.evidence_strength)

    print("\nEvidence Type:")
    print(result.evidence_type)

    print("\nLimitations:")
    if result.limitations:
        for item in result.limitations:
            print(f"- {item}")
    else:
        print("- None noted")

    print("\nConfidence:")
    print(result.confidence)

    print_citations(result.cited_sources)


def print_hypothesis_result(result) -> None:
    print("\nHypothesis:")
    print(result.hypothesis)

    print("\nVerdict:")
    print(result.verdict)

    print("\nEvidence Strength:")
    print(result.evidence_strength)

    print("\nEvidence Type:")
    print(result.evidence_type)

    print("\nSupporting Evidence:")
    if result.supporting_evidence:
        for item in result.supporting_evidence:
            print(f"- {item}")
    else:
        print("- None found")

    print("\nOpposing or Limiting Evidence:")
    if result.opposing_or_limiting_evidence:
        for item in result.opposing_or_limiting_evidence:
            print(f"- {item}")
    else:
        print("- None found")

    print("\nEvidence Gaps:")
    if result.evidence_gaps:
        for item in result.evidence_gaps:
            print(f"- {item}")
    else:
        print("- None noted")

    print("\nReasoning:")
    print(result.reasoning)

    print("\nConfidence:")
    print(result.confidence)

    print_citations(result.cited_sources)


def print_chunk_inspection(chunks: list[dict]) -> None:
    print("\nRetrieved Chunks:")
    for i, chunk in enumerate(chunks, start=1):
        print(f"\n--- Chunk {i} ---")
        print(f"Source: {chunk['source']}")
        print(f"Title: {chunk.get('title')}")
        print(f"Year: {chunk.get('year')}")
        print(f"DOI: {chunk.get('doi')}")
        print(f"PMID: {chunk.get('pmid')}")
        print(f"Page: {chunk['page_label']}")
        print(f"Section: {chunk['section']}")
        print("Preview:")
        print(chunk["preview"])


def print_followups(result) -> None:
    print("\nTopic Summary:")
    print(result.topic_summary)

    print("\nSuggested Follow-Up Questions:")
    for item in result.suggested_follow_up_questions:
        print(f"- {item}")

    print("\nSuggested Source Topics:")
    for item in result.suggested_source_topics:
        print(f"- {item}")

    print("\nUnresolved Claims:")
    if result.unresolved_claims:
        for item in result.unresolved_claims:
            print(f"- {item}")
    else:
        print("- None identified")


def print_research_plan(result) -> None:
    print("\nTopic Summary:")
    print(result.topic_summary)

    print("\nCurrent Understanding:")
    for item in result.current_understanding:
        print(f"- {item}")

    print("\nKey Uncertainties:")
    for item in result.key_uncertainties:
        print(f"- {item}")

    print("\nRecommended Next Questions:")
    for item in result.recommended_next_questions:
        print(f"- {item}")

    print("\nRecommended Sources To Add:")
    for item in result.recommended_sources_to_add:
        print(f"- {item}")

    print("\nPractical Next Steps:")
    for item in result.practical_next_steps:
        print(f"- {item}")


def print_literature_map(result) -> None:
    print(f"\nActive Query:\n{result.active_query}")

    print("\nTop Sources:")
    for source in result.top_sources:
        print(f"- {source.source_file} | score={source.score}")
        if source.title:
            print(f"  Title: {source.title}")
        print(f"  Topics: {', '.join(source.dominant_topics)}")
        print(f"  Reason: {source.reason}")

    print("\nClusters:")
    for cluster in result.clusters:
        print(f"- {cluster.cluster_name}")
        print(f"  Sources: {', '.join(cluster.source_files)}")
        print(f"  Top terms: {', '.join(cluster.top_terms)}")
        print(f"  Summary: {cluster.summary}")

    print("\nMajor Themes:")
    for theme in result.major_themes:
        print(f"- {theme}")

    print("\nPossible Conflicts or Gaps:")
    for gap in result.possible_conflicts_or_gaps:
        print(f"- {gap}")


def rebuild_and_refresh() -> ScientificResearchAssistant:
    print("[NOTICE] Rebuilding vector database automatically...")
    build_vector_store()
    print("[NOTICE] Vector database rebuilt successfully.")
    return ScientificResearchAssistant()


def main() -> None:
    assistant = ScientificResearchAssistant()
    print_help()

    while True:
        user_input = input("\nYou: ").strip()

        if not user_input:
            continue

        if user_input == "/exit":
            print("\nGoodbye.")
            break

        if user_input == "/help":
            print_help()
            continue

        if user_input == "/trace":
            print()
            print(assistant.get_trace_text())
            continue

        if user_input == "/trace-json":
            print()
            print(assistant.get_trace_json())
            continue

        if user_input == "/eval":
            harness = EvaluationHarness(assistant)
            results = harness.run_all()
            failures = evaluate_regressions(results)

            print()
            print(render_eval_dashboard(results))
            print()

            run_record = save_eval_run(results)
            print("Saved Evaluation Run")
            print("=" * 60)
            print(f"Timestamp: {run_record['timestamp']}")
            print(f"Average Score: {run_record['average_score']}")

            if failures:
                print("\nRegression Failures:")
                for failure in failures:
                    print(f"- {failure}")
            else:
                print("\nAll regression checks passed.")

            continue

            if user_input == "/eval-dashboard":
                history = load_eval_history()
                if not history:
                    print("\nNo saved evaluation runs found.")
                    continue

                latest = history[-1]
                print()
                print(render_eval_dashboard(latest["results"]))
                print()
                print(f"Run Timestamp: {latest['timestamp']}")
                print(f"Average Score: {latest['average_score']}")
                continue

            if user_input == "/eval-compare":
                history = load_eval_history()
                previous, current = get_latest_two_runs(history)

                if not previous or not current or previous is current:
                    print("\nNeed at least two saved evaluation runs to compare.")
                    continue

                comparison = compare_runs(previous, current)
                print()
                print(render_run_comparison_dashboard(comparison))
                continue

            if failures:
                print("\nRegression Failures:")
                for failure in failures:
                    print(f"- {failure}")
            else:
                print("\nAll regression checks passed.")

            continue

        if user_input == "/memory-reset":
            assistant.memory.reset()
            print("\n[NOTICE] Persistent session memory cleared.")
            continue

        if user_input == "/followups":
            result = assistant.suggest_follow_ups()
            print_followups(result)
            continue

        if user_input == "/plan":
            result = assistant.generate_research_plan()
            print_research_plan(result)
            continue

        if user_input == "/open":
            print(assistant.summarize_open_questions())
            continue

        if user_input.startswith("/map "):
            query = user_input[len("/map "):].strip()
            result = assistant.generate_literature_map(query)
            print_literature_map(result)
            continue

        if user_input.startswith("/visualize "):
            query = user_input[len("/visualize "):].strip()
            visuals = assistant.generate_visual_aids(query)

            print("\nSaved Visuals:")
            print(f"- Source distribution chart: {visuals['source_distribution_chart']}")
            print(f"- Topic frequency chart: {visuals['topic_frequency_chart']}")

            print()
            print(
                ascii_bar_chart(
                    "Retrieved Source Distribution",
                    visuals["source_distribution_data"]
                )
            )
            continue

        if user_input.startswith("/inspect "):
            query = user_input[len("/inspect "):].strip()
            chunks = assistant.inspect_retrieved_chunks(query)
            print_chunk_inspection(chunks)
            continue

        if user_input.startswith("/add "):
            url = user_input[len("/add "):].strip()
            try:
                saved_path = add_source_from_url(url)
                print(f"\n[NOTICE] Source saved to: {saved_path}")
                assistant = rebuild_and_refresh()
            except Exception as e:
                print(f"\n[ERROR] Failed to add source: {e}")
            continue

        if user_input.startswith("/add-doi "):
            doi = user_input[len("/add-doi "):].strip()
            try:
                saved_path = add_source_from_identifier(doi)
                print(f"\n[NOTICE] DOI source saved to: {saved_path}")
                assistant = rebuild_and_refresh()
            except Exception as e:
                print(f"\n[ERROR] Failed to add DOI source: {e}")
            continue

        if user_input.startswith("/add-pmid "):
            pmid = user_input[len("/add-pmid "):].strip()
            try:
                saved_path = add_source_from_identifier(pmid)
                print(f"\n[NOTICE] PubMed source saved to: {saved_path}")
                assistant = rebuild_and_refresh()
            except Exception as e:
                print(f"\n[ERROR] Failed to add PubMed source: {e}")
            continue

        question_type, result = assistant.handle_input(user_input)
        print(f"\n[Detected Type: {question_type}]")

        if question_type == "hypothesis":
            print_hypothesis_result(result)
        elif question_type == "plan":
            print_research_plan(result)
        else:
            print_answer_result(result)


if __name__ == "__main__":
    main()