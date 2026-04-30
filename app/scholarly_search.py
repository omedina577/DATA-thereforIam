"""
Scholarly search helpers.

Improves relevance by:
- expanding the query with topic-aware keywords
- preferring PubMed title/abstract relevance
- boosting review/mechanism/human/genetics-style terms when present
- scoring and re-ranking combined PubMed + Crossref results
- deduplicating results cleanly
"""

from __future__ import annotations

from typing import List, Dict, Any, Tuple
import re
import requests


PUBMED_ESEARCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
PUBMED_ESUMMARY_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"
CROSSREF_WORKS_URL = "https://api.crossref.org/works"

STOPWORDS = {
    "the", "and", "of", "to", "in", "a", "is", "for", "that", "on", "with",
    "as", "by", "an", "are", "be", "this", "from", "or", "at", "it", "can",
    "was", "which", "these", "their", "has", "have", "into", "than", "such",
    "we", "may", "not", "but", "also", "our", "more", "using", "used",
    "i", "think", "hypothesize", "hypothesis", "could", "would", "should",
    "does", "do", "how", "what", "why", "explain", "evaluate"
}


def tokenize(text: str) -> List[str]:
    """
    Lightweight tokenizer for query/result scoring.
    """
    words = re.findall(r"[A-Za-z][A-Za-z0-9\-]{2,}", text.lower())
    return [w for w in words if w not in STOPWORDS]


def expand_query(query: str) -> str:
    """
    Expand the user's scientific query to improve scholarly search relevance.
    """
    lowered = query.lower()
    extra_terms = []

    # Domain-aware boosts
    if "enhancer" in lowered:
        extra_terms.extend(["regulatory dna", "gene expression", "noncoding variant"])
    if "phenotype" in lowered:
        extra_terms.extend(["genotype phenotype", "trait variation"])
    if "mutation" in lowered or "mutations" in lowered:
        extra_terms.extend(["genetic variant", "regulatory mutation"])
    if "mechanism" in lowered or "how" in lowered:
        extra_terms.extend(["mechanism", "pathway"])
    if "hypothesis" in lowered or "evaluate" in lowered:
        extra_terms.extend(["review", "evidence"])
    if "gene" in lowered or "genetic" in lowered:
        extra_terms.extend(["genetics", "molecular biology"])

    # Remove duplicates while preserving order
    seen = set()
    deduped = []
    for item in extra_terms:
        if item not in seen:
            deduped.append(item)
            seen.add(item)

    if deduped:
        return f"{query} " + " ".join(deduped)

    return query


def compute_relevance_score(query: str, item: Dict[str, Any]) -> float:
    """
    Heuristic relevance score for ranking scholarly results.
    """
    query_terms = set(tokenize(query))

    title = (item.get("title") or "").lower()
    authors = " ".join(item.get("authors", [])).lower()
    source = (item.get("source") or "").lower()

    text_blob = f"{title} {authors} {source}"
    title_terms = set(tokenize(title))
    all_terms = set(tokenize(text_blob))

    score = 0.0

    # Stronger weight for title overlap
    title_overlap = len(query_terms.intersection(title_terms))
    score += title_overlap * 3.0

    # General metadata overlap
    general_overlap = len(query_terms.intersection(all_terms))
    score += general_overlap * 1.5

    # Mild scholarly preference boosts
    if "review" in title:
        score += 1.0
    if "mechanism" in title:
        score += 1.0
    if "regulatory" in title:
        score += 1.0
    if "phenotype" in title:
        score += 1.0
    if "enhancer" in title:
        score += 1.0
    if "mutation" in title or "variant" in title:
        score += 1.0

    # Prefer PubMed slightly for biomedical/genetics style queries
    if item.get("source") == "PubMed":
        score += 0.75

    # Slight recency bonus if year exists
    year = item.get("year")
    if year and str(year).isdigit():
        y = int(year)
        if y >= 2020:
            score += 1.0
        elif y >= 2015:
            score += 0.5

    return round(score, 3)


def search_pubmed(query: str, limit: int = 10) -> List[Dict[str, Any]]:
    """
    Search PubMed and return normalized article metadata.
    """
    esearch_params = {
        "db": "pubmed",
        "term": query,
        "retmode": "json",
        "retmax": limit,
        "sort": "relevance",
    }

    esearch_resp = requests.get(PUBMED_ESEARCH_URL, params=esearch_params, timeout=30)
    esearch_resp.raise_for_status()

    id_list = esearch_resp.json().get("esearchresult", {}).get("idlist", [])
    if not id_list:
        return []

    esummary_params = {
        "db": "pubmed",
        "id": ",".join(id_list),
        "retmode": "json",
    }

    esummary_resp = requests.get(PUBMED_ESUMMARY_URL, params=esummary_params, timeout=30)
    esummary_resp.raise_for_status()

    data = esummary_resp.json().get("result", {})
    results: List[Dict[str, Any]] = []

    for pmid in id_list:
        item = data.get(pmid, {})
        if not item:
            continue

        authors = []
        for author in item.get("authors", []):
            name = author.get("name")
            if name:
                authors.append(name)

        doi = None
        for article_id in item.get("articleids", []):
            if article_id.get("idtype") == "doi":
                doi = article_id.get("value")
                break

        results.append(
            {
                "source": "PubMed",
                "title": item.get("title"),
                "authors": authors,
                "year": (item.get("pubdate", "")[:4] if item.get("pubdate") else None),
                "pmid": pmid,
                "doi": doi,
                "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
            }
        )

    return results


def search_crossref(query: str, limit: int = 10) -> List[Dict[str, Any]]:
    """
    Search Crossref and return normalized article metadata.
    """
    params = {
        "query": query,
        "rows": limit,
        "sort": "relevance",
        "order": "desc",
    }

    resp = requests.get(CROSSREF_WORKS_URL, params=params, timeout=30)
    resp.raise_for_status()

    items = resp.json().get("message", {}).get("items", [])
    results: List[Dict[str, Any]] = []

    for item in items:
        title_list = item.get("title", [])
        title = title_list[0] if title_list else None

        authors = []
        for author in item.get("author", []):
            given = author.get("given", "")
            family = author.get("family", "")
            full_name = f"{given} {family}".strip()
            if full_name:
                authors.append(full_name)

        year = None
        issued = item.get("issued", {}).get("date-parts", [])
        if issued and issued[0]:
            year = str(issued[0][0])

        results.append(
            {
                "source": "Crossref",
                "title": title,
                "authors": authors,
                "year": year,
                "pmid": None,
                "doi": item.get("DOI"),
                "url": item.get("URL"),
            }
        )

    return results


def deduplicate_results(results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Deduplicate by DOI, PMID, then title.
    """
    seen = set()
    deduped = []

    for item in results:
        key = item.get("doi") or item.get("pmid") or (item.get("title") or "").strip().lower()
        if not key or key in seen:
            continue

        seen.add(key)
        deduped.append(item)

    return deduped


def rank_results(query: str, results: List[Dict[str, Any]], limit: int = 5) -> List[Dict[str, Any]]:
    """
    Score and rank scholarly search results.
    """
    scored: List[Tuple[float, Dict[str, Any]]] = []

    for item in results:
        score = compute_relevance_score(query, item)
        enriched = dict(item)
        enriched["relevance_score"] = score
        scored.append((score, enriched))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [item for _, item in scored[:limit]]


def search_scholarly_articles(query: str, limit: int = 5) -> List[Dict[str, Any]]:
    """
    Search multiple scholarly sources and return the best combined results.
    """
    expanded_query = expand_query(query)

    pubmed_results = search_pubmed(expanded_query, limit=max(limit * 2, 10))
    crossref_results = search_crossref(expanded_query, limit=max(limit * 2, 10))

    combined = deduplicate_results(pubmed_results + crossref_results)
    return rank_results(query, combined, limit=limit)