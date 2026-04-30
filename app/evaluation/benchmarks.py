"""
Benchmark prompts for evaluation and regression testing.
"""

BENCHMARK_CASES = [
    {
        "id": "factual_basic_001",
        "type": "factual",
        "prompt": "What is the difference between genotype and phenotype?",
        "expected_route": "factual",
        "expected_agents": ["CoordinatorAgent", "ScoutAgent", "EvidenceAgent", "CriticAgent", "SynthesisAgent"],
        "must_include_any": ["genotype", "phenotype"],
        "should_have_citations": True,
    },
    {
        "id": "hypothesis_regulatory_001",
        "type": "hypothesis",
        "prompt": "I hypothesize that mutations in enhancer regions can significantly alter phenotype without changing the protein coding sequence.",
        "expected_route": "hypothesis",
        "expected_agents": ["CoordinatorAgent", "ScoutAgent", "HypothesisAgent", "CriticAgent", "SynthesisAgent"],
        "must_include_any": ["supported", "weakly supported", "contradicted", "insufficient evidence"],
        "should_have_citations": True,
    },
    {
        "id": "mechanism_001",
        "type": "factual",
        "prompt": "How could enhancer mutations alter phenotype without changing the protein coding sequence?",
        "expected_route": "factual",
        "expected_agents": ["CoordinatorAgent", "ScoutAgent", "EvidenceAgent", "MechanismExplainerAgent", "CriticAgent", "SynthesisAgent"],
        "must_include_any": ["mechanism", "expression", "regulation", "enhancer"],
        "should_have_citations": True,
    },
    {
        "id": "planner_001",
        "type": "plan",
        "prompt": "What experiments and sources should I use next to validate whether enhancer mutations can drive phenotype change?",
        "expected_route": "plan",
        "expected_agents": ["CoordinatorAgent", "ScoutAgent", "ResearchPlannerAgent"],
        "must_include_any": ["questions", "sources", "next", "experiments"],
        "should_have_citations": False,
    },
    {
        "id": "speculative_001",
        "type": "factual",
        "prompt": "Could future gene engineering realistically allow humans to regenerate lost limbs, and what would the scientific path toward that look like?",
        "expected_route": "factual",
        "expected_agents": ["CoordinatorAgent", "ScoutAgent", "EvidenceAgent", "SpeculativeFuturesAgent", "CriticAgent", "SynthesisAgent"],
        "must_include_any": ["current science", "real-world parallels", "plausible path forward", "barriers"],
        "should_have_citations": True,
    },
]