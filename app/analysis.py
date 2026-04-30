"""
Analysis module for source ranking, topic clustering, and literature mapping.
"""

from collections import Counter, defaultdict
from typing import List, Dict, Any
import math
import re

from app.metadata import build_citation_from_metadata, resolve_source_file


STOPWORDS = {
    "the", "and", "of", "to", "in", "a", "is", "for", "that", "on", "with",
    "as", "by", "an", "are", "be", "this", "from", "or", "at", "it", "can",
    "was", "which", "these", "their", "has", "have", "into", "than", "such",
    "we", "may", "not", "but", "also", "our", "more", "using", "used"
}


def tokenize(text: str) -> List[str]:
    """
    Lightweight tokenizer for topic extraction.
    """
    words = re.findall(r"[A-Za-z][A-Za-z0-9\-]{2,}", text.lower())
    return [w for w in words if w not in STOPWORDS]


def score_documents_against_query(docs: List, query: str) -> Dict[str, float]:
    """
    Rank retrieved docs by overlap with the query.
    """
    query_terms = Counter(tokenize(query))
    scores: Dict[str, float] = defaultdict(float)

    for doc in docs:
        source = doc.metadata.get("source", "unknown_source")
        doc_terms = Counter(tokenize(doc.page_content))
        overlap = sum(min(query_terms[t], doc_terms[t]) for t in query_terms)
        length_penalty = math.log(len(doc.page_content.split()) + 10)
        scores[source] += overlap / max(length_penalty, 1.0)

    return dict(scores)


def extract_source_topics(docs: List, top_n: int = 8) -> Dict[str, List[str]]:
    """
    Extract top terms per source.
    """
    grouped_terms: Dict[str, Counter] = defaultdict(Counter)

    for doc in docs:
        source = doc.metadata.get("source", "unknown_source")
        grouped_terms[source].update(tokenize(doc.page_content))

    results: Dict[str, List[str]] = {}
    for source, counter in grouped_terms.items():
        results[source] = [term for term, _ in counter.most_common(top_n)]

    return results


def cluster_sources_by_topic_overlap(source_topics: Dict[str, List[str]], min_overlap: int = 2) -> List[Dict[str, Any]]:
    """
    Very lightweight topic clustering by shared terms.
    """
    visited = set()
    sources = list(source_topics.keys())
    clusters = []

    for source in sources:
        if source in visited:
            continue

        current_cluster = [source]
        visited.add(source)

        source_set = set(source_topics[source])

        for other in sources:
            if other in visited:
                continue

            other_set = set(source_topics[other])
            if len(source_set.intersection(other_set)) >= min_overlap:
                current_cluster.append(other)
                visited.add(other)

        all_terms = Counter()
        for member in current_cluster:
            all_terms.update(source_topics[member])

        clusters.append(
            {
                "cluster_name": f"Cluster {len(clusters)+1}",
                "source_files": current_cluster,
                "top_terms": [term for term, _ in all_terms.most_common(6)],
            }
        )

    return clusters


def enrich_ranked_sources(source_scores: Dict[str, float], source_topics: Dict[str, List[str]]) -> List[Dict[str, Any]]:
    """
    Add metadata and explanation to ranked sources.
    """
    ranked = sorted(source_scores.items(), key=lambda x: x[1], reverse=True)

    results = []
    for source_file, score in ranked:
        source_path = resolve_source_file(source_file)

        title = None
        if source_path is not None:
            citation = build_citation_from_metadata(source_path, default_source_name=source_file)
            title = citation.get("title")

        topics = source_topics.get(source_file, [])
        reason = "Ranked highly because its content overlaps strongly with the active query."

        results.append(
            {
                "source_file": source_file,
                "title": title,
                "score": round(float(score), 3),
                "reason": reason,
                "dominant_topics": topics[:5],
            }
        )

    return results