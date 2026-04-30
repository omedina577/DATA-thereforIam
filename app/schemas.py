"""
Structured output schemas for the Scientific Research Assistant.
"""

from typing import List, Optional
from pydantic import BaseModel, Field


class SourceCitation(BaseModel):
    source_file: str = Field(description="Local source file name.")
    title: Optional[str] = Field(default=None, description="Document title if known.")
    authors: Optional[List[str]] = Field(default=None, description="Authors if known.")
    year: Optional[str] = Field(default=None, description="Publication year if known.")
    url: Optional[str] = Field(default=None, description="Original source URL if known.")
    doi: Optional[str] = Field(default=None, description="DOI if known.")
    pmid: Optional[str] = Field(default=None, description="PubMed ID if known.")


class ScientificAnswer(BaseModel):
    answer: str
    explanation_level: str
    key_points: List[str]
    evidence_strength: str
    evidence_type: str
    limitations: List[str]
    confidence: str
    cited_sources: List[SourceCitation]


class ScientificHypothesisEvaluation(BaseModel):
    hypothesis: str
    verdict: str
    evidence_strength: str
    evidence_type: str
    supporting_evidence: List[str]
    opposing_or_limiting_evidence: List[str]
    evidence_gaps: List[str]
    reasoning: str
    confidence: str
    cited_sources: List[SourceCitation]


class FollowUpSuggestions(BaseModel):
    topic_summary: str
    suggested_follow_up_questions: List[str]
    suggested_source_topics: List[str]
    unresolved_claims: List[str]


class ResearchPlan(BaseModel):
    topic_summary: str
    current_understanding: List[str]
    key_uncertainties: List[str]
    recommended_next_questions: List[str]
    recommended_sources_to_add: List[str]
    practical_next_steps: List[str]


class RankedSource(BaseModel):
    source_file: str
    title: Optional[str] = None
    score: float
    reason: str
    dominant_topics: List[str]


class LiteratureCluster(BaseModel):
    cluster_name: str
    source_files: List[str]
    top_terms: List[str]
    summary: str


class LiteratureMap(BaseModel):
    active_query: str
    top_sources: List[RankedSource]
    clusters: List[LiteratureCluster]
    major_themes: List[str]
    possible_conflicts_or_gaps: List[str]