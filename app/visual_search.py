"""
Visual aids and scientific image search.

Policy:
1. Prefer reputable scientific/article figures first
2. Prefer subject-matching visuals
3. Prefer process diagrams only for process/mechanism queries
4. Use AI-generated diagrams only as fallback
"""

from collections import Counter
from pathlib import Path
from typing import Dict, Any, List
from urllib.parse import urlparse
import hashlib
import re
import requests
import matplotlib.pyplot as plt

from app.config import BASE_DIR, VISUAL_CACHE_DIR, ENABLE_IMAGE_CACHE


VISUAL_DIR = BASE_DIR / "data" / "visuals"
WIKIMEDIA_API = "https://commons.wikimedia.org/w/api.php"

REQUEST_HEADERS = {
    "User-Agent": "ScientificResearchAssistant/1.0 (educational local app)"
}

PROCESS_KEYWORDS = {
    "transcription", "translation", "replication", "meiosis", "mitosis",
    "crispr", "gene editing", "enhancer", "gene regulation", "signal transduction",
    "protein synthesis", "cell cycle", "immune response", "infection cycle",
    "metabolism", "photosynthesis", "respiration", "dna repair", "recombination",
    "chromatin", "epigenetic", "microbial growth", "viral entry", "mutation",
    "phenotype", "genotype", "pathway", "mechanism", "regulation", "workflow",
    "cycle", "division", "editing"
}

SUBJECT_KEYWORDS = {
    "animal", "dog", "cat", "wolf", "fox", "lion", "tiger", "bear", "whale",
    "shark", "bird", "eagle", "hawk", "owl", "fish", "frog", "snake", "lizard",
    "horse", "cow", "pig", "mouse", "rat", "monkey", "ape", "gorilla", "chimpanzee",
    "human", "cell", "neuron", "bacteria", "bacterium", "virus", "fungus", "fungi",
    "yeast", "microbe", "microorganism", "plant", "tree", "flower", "leaf", "insect",
    "butterfly", "bee", "ant", "spider", "octopus"
}


def ensure_visual_dir() -> Path:
    VISUAL_DIR.mkdir(parents=True, exist_ok=True)
    VISUAL_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    return VISUAL_DIR


def _tokenize(text: str) -> List[str]:
    return re.findall(r"[a-zA-Z][a-zA-Z0-9\-]{2,}", text.lower())


def query_intent(query: str) -> str:
    lowered = query.lower()
    if any(term in lowered for term in PROCESS_KEYWORDS):
        return "process"
    if any(term in lowered for term in SUBJECT_KEYWORDS):
        return "subject"
    return "general"


def extract_subject_terms(query: str) -> List[str]:
    lowered = query.lower()
    found = [term for term in SUBJECT_KEYWORDS if term in lowered]
    if found:
        return found[:4]
    return _tokenize(query)[:4]


def extract_process_terms(query: str) -> List[str]:
    lowered = query.lower()
    found = [term for term in PROCESS_KEYWORDS if term in lowered]
    if found:
        return found[:4]
    return _tokenize(query)[:4]


def build_visual_query(query: str) -> str:
    intent = query_intent(query)
    if intent == "subject":
        terms = extract_subject_terms(query)
        return " ".join(terms[:3])
    if intent == "process":
        terms = extract_process_terms(query)
        return " ".join(terms[:3] + ["diagram"])
    return " ".join(_tokenize(query)[:3])


def _looks_like_article_page(title: str, description_url: str) -> bool:
    text = f"{title} {description_url}".lower()
    bad_terms = ["pdf", "paper", "article", "journal", "issue", "volume", "frontispiece", "cover"]
    return any(term in text for term in bad_terms)


def _visual_type_score(query: str, item: Dict[str, Any]) -> float:
    title = (item.get("title") or "").lower()
    description_url = (item.get("description_url") or "").lower()
    text = f"{title} {description_url}"
    intent = query_intent(query)
    score = 0.0

    if intent == "subject":
        for term in extract_subject_terms(query):
            if term in text:
                score += 2.0

        # Penalize diagrams when user likely wants the thing itself
        if "diagram" in text or "schematic" in text or "mechanism" in text:
            score -= 0.75

    elif intent == "process":
        for term in extract_process_terms(query):
            if term in text:
                score += 2.0

        diagram_terms = ["diagram", "schematic", "pathway", "mechanism", "workflow", "process", "cycle", "regulation"]
        for term in diagram_terms:
            if term in text:
                score += 1.0

    else:
        for term in _tokenize(query)[:4]:
            if term in text:
                score += 1.0

    if _looks_like_article_page(title, description_url):
        score -= 2.0

    return round(score, 3)


def rerank_visual_results(query: str, results: List[Dict[str, Any]], limit: int = 6) -> List[Dict[str, Any]]:
    ranked = []

    for item in results:
        enriched = dict(item)
        enriched["visual_relevance_score"] = _visual_type_score(query, item)
        ranked.append(enriched)

    ranked.sort(key=lambda x: x["visual_relevance_score"], reverse=True)
    # Filter out junky negatives unless nothing else exists
    positives = [r for r in ranked if r["visual_relevance_score"] > 0]
    return (positives or ranked)[:limit]


def search_wikimedia_images(query: str, limit: int = 8) -> List[Dict[str, Any]]:
    candidate_queries = []
    intent = query_intent(query)

    if intent == "subject":
        candidate_queries.extend([
            " ".join(extract_subject_terms(query)[:2]),
            extract_subject_terms(query)[0] if extract_subject_terms(query) else query,
        ])
    elif intent == "process":
        terms = extract_process_terms(query)
        candidate_queries.extend([
            " ".join(terms[:2] + ["diagram"]),
            " ".join(terms[:2]),
            terms[0] if terms else query,
        ])
    else:
        candidate_queries.extend([
            build_visual_query(query),
            " ".join(_tokenize(query)[:2]),
        ])

    seen = set()
    deduped_queries = []
    for q in candidate_queries:
        q = q.strip()
        if q and q not in seen:
            deduped_queries.append(q)
            seen.add(q)

    all_results = []

    for candidate_query in deduped_queries:
        params = {
            "action": "query",
            "generator": "search",
            "gsrsearch": candidate_query,
            "gsrnamespace": 6,
            "gsrlimit": limit,
            "prop": "imageinfo",
            "iiprop": "url",
            "iiurlwidth": 900,
            "format": "json",
        }

        print(f"[DEBUG] Wikimedia search query: {candidate_query}")

        resp = requests.get(
            WIKIMEDIA_API,
            params=params,
            headers=REQUEST_HEADERS,
            timeout=30,
        )
        print(f"[DEBUG] Wikimedia status code: {resp.status_code}")
        resp.raise_for_status()

        pages = resp.json().get("query", {}).get("pages", {})
        if not pages:
            continue

        for _, page in pages.items():
            imageinfo = page.get("imageinfo", [])
            if not imageinfo:
                continue

            info = imageinfo[0]
            all_results.append(
                {
                    "title": page.get("title", "Untitled image"),
                    "url": info.get("url"),
                    "thumb_url": info.get("thumburl") or info.get("url"),
                    "description_url": info.get("descriptionurl"),
                    "source": "Wikimedia Commons",
                    "image_policy": "free scientific/educational source",
                    "matched_query": candidate_query,
                }
            )

        if all_results:
            break

    deduped = []
    seen_urls = set()
    for item in all_results:
        url = item.get("url")
        if url and url not in seen_urls:
            deduped.append(item)
            seen_urls.add(url)

    return rerank_visual_results(query, deduped, limit=limit)


def _cache_path_for_url(image_url: str) -> Path:
    ensure_visual_dir()
    parsed = urlparse(image_url)
    suffix = Path(parsed.path).suffix.lower()
    if suffix not in {".png", ".jpg", ".jpeg", ".gif", ".webp"}:
        suffix = ".png"
    digest = hashlib.md5(image_url.encode("utf-8")).hexdigest()
    return VISUAL_CACHE_DIR / f"{digest}{suffix}"


def download_image_for_ui(image_url: str, filename_hint: str = "visual") -> Path:
    ensure_visual_dir()

    cache_path = _cache_path_for_url(image_url)
    if ENABLE_IMAGE_CACHE and cache_path.exists():
        return cache_path

    resp = requests.get(image_url, headers=REQUEST_HEADERS, timeout=60)
    resp.raise_for_status()
    cache_path.write_bytes(resp.content)
    return cache_path


def save_scholarly_source_bar_chart(results: List[Dict[str, Any]], filename: str = "scholarly_sources_bar.png") -> Path:
    ensure_visual_dir()
    counts = Counter(item.get("source", "Unknown") for item in results)
    labels = list(counts.keys())
    values = list(counts.values())

    plt.figure(figsize=(8, 5))
    plt.bar(labels, values)
    plt.xlabel("Source")
    plt.ylabel("Count")
    plt.title("Scholarly Results by Source")
    plt.tight_layout()

    path = VISUAL_DIR / filename
    plt.savefig(path, dpi=150)
    plt.close()
    return path


def save_scholarly_year_pie_chart(results: List[Dict[str, Any]], filename: str = "scholarly_years_pie.png") -> Path:
    ensure_visual_dir()
    counts = Counter((item.get("year") or "Unknown") for item in results)
    labels = list(counts.keys())
    values = list(counts.values())

    plt.figure(figsize=(7, 7))
    plt.pie(values, labels=labels, autopct="%1.0f%%")
    plt.title("Scholarly Results by Year")
    plt.tight_layout()

    path = VISUAL_DIR / filename
    plt.savefig(path, dpi=150)
    plt.close()
    return path