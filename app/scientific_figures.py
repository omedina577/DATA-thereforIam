from typing import List, Dict, Any
import requests

EUROPE_PMC_SEARCH_URL = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
REQUEST_HEADERS = {
    "User-Agent": "ScientificResearchAssistant/1.0 (educational local app)"
}


def search_scientific_article_figures(query: str, article_limit: int = 4, figure_limit: int = 6) -> List[Dict[str, Any]]:
    """
    Lightweight first pass: use Europe PMC article search results as a reputable image/figure source proxy.
    This does not scrape images directly from every paper page. It gives article-linked scientific figure candidates.
    """
    params = {
        "query": f"{query} OPEN_ACCESS:y",
        "format": "json",
        "pageSize": article_limit,
        "resultType": "core",
    }

    resp = requests.get(
        EUROPE_PMC_SEARCH_URL,
        params=params,
        headers=REQUEST_HEADERS,
        timeout=30,
    )
    resp.raise_for_status()

    data = resp.json()
    results = data.get("resultList", {}).get("result", [])

    figures: List[Dict[str, Any]] = []

    for item in results:
        pmcid = item.get("pmcid")
        title = item.get("title")
        journal = item.get("journalTitle")
        year = item.get("pubYear")

        if not pmcid:
            continue

        article_url = f"https://pmc.ncbi.nlm.nih.gov/articles/{pmcid}/"

        figures.append(
            {
                "title": f"Figure candidate from: {title}",
                "caption": title or "",
                "url": article_url,
                "thumb_url": article_url,
                "description_url": article_url,
                "source": "Europe PMC / PMC",
                "image_policy": "scientific article figure candidate",
                "visual_relevance_score": 3.0,
                "article_title": title,
                "journal": journal,
                "year": year,
                "pmcid": pmcid,
            }
        )

    return figures[:figure_limit]