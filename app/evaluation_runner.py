"""
Standalone evaluation runner.
"""

from app.research_agent import ScientificResearchAssistant
from app.evaluation.harness import EvaluationHarness
from app.evaluation.regression import evaluate_regressions
from app.evaluation.storage import save_eval_run, load_eval_history
from app.evaluation.comparison import get_latest_two_runs, compare_runs
from app.evaluation.dashboard import render_eval_dashboard, render_run_comparison_dashboard


def main() -> None:
    assistant = ScientificResearchAssistant()
    harness = EvaluationHarness(assistant)

    print("\nRunning benchmark evaluation...\n")
    results = harness.run_all()

    print(render_eval_dashboard(results))
    print()

    failures = evaluate_regressions(results)

    run_record = save_eval_run(results)

    print("Saved Evaluation Run")
    print("=" * 60)
    print(f"Timestamp: {run_record['timestamp']}")
    print(f"Average Score: {run_record['average_score']}")
    print()

    if failures:
        print("Regression Failures:")
        for failure in failures:
            print(f"- {failure}")
    else:
        print("All regression checks passed.")

    history = load_eval_history()
    previous, current = get_latest_two_runs(history)

    if previous and current and previous is not current:
        comparison = compare_runs(previous, current)
        print()
        print(render_run_comparison_dashboard(comparison))


if __name__ == "__main__":
    main()