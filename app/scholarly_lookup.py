"""
Scholarly lookup helpers.
"""

from typing import Any, Dict, Optional
import re
import requests


CROSSREF_WORKS_URL = "https://api.crossref.org/works/"
NCBI_ESEARCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
NCBI_ESUMMARY_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"


def normalize_doi(raw: str) -> str:
    raw = raw.strip()
    raw = raw.replace("https://doi.org/", "").replace("http://doi.org/", "")
    return raw


def looks_like_doi(text: str) -> bool:
    return bool(re.match(r"^10\.\d{4,9}/[-._;()/:A-Z0-9]+$", text.strip(), re.IGNORECASE))


def fetch_crossref_metadata(doi: str) -> Dict[str, Any]:
    doi = normalize_doi(doi)
    response = requests.get(f"{CROSSREF_WORKS_URL}{doi}", timeout=30)
    response.raise_for_status()

    item = response.json()["message"]

    title = item.get("title", [None])[0] if item.get("title") else None

    authors = None
    if item.get("author"):
        authors = []
        for author in item["author"]:
            given = author.get("given", "")
            family = author.get("family", "")
            full = f"{given} {family}".strip()
            if full:
                authors.append(full)

    year = None
    issued = item.get("issued", {}).get("date-parts", [])
    if issued and issued[0]:
        year = str(issued[0][0])

    url = item.get("URL")

    return {
        "title": title,
        "authors": authors,
        "year": year,
        "url": url,
        "doi": doi,
        "pmid": None,
    }


def fetch_pubmed_summary_by_pmid(pmid: str) -> Dict[str, Any]:
    params = {
        "db": "pubmed",
        "id": pmid,
        "retmode": "json",
    }

    response = requests.get(NCBI_ESUMMARY_URL, params=params, timeout=30)
    response.raise_for_status()

    data = response.json()
    result = data["result"][pmid]

    title = result.get("title")

    pubdate = result.get("pubdate", "")
    year_match = re.search(r"(19\d{2}|20\d{2})", pubdate)
    year = year_match.group(1) if year_match else None

    authors = None
    if result.get("authors"):
        authors = [a.get("name") for a in result["authors"] if a.get("name")]

    article_ids = result.get("articleids", [])
    doi = None
    for entry in article_ids:
        if entry.get("idtype") == "doi":
            doi = entry.get("value")
            break

    return {
        "title": title,
        "authors": authors,
        "year": year,
        "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
        "doi": doi,
        "pmid": pmid,
    }


def lookup_pubmed_pmid_from_query(query: str) -> Optional[str]:
    params = {
        "db": "pubmed",
        "term": query,
        "retmode": "json",
        "retmax": 1,
    }

    response = requests.get(NCBI_ESEARCH_URL, params=params, timeout=30)
    response.raise_for_status()

    data = response.json()
    ids = data.get("esearchresult", {}).get("idlist", [])
    return ids[0] if ids else None


def fetch_pubmed_metadata(query_or_pmid: str) -> Dict[str, Any]:
    if query_or_pmid.isdigit():
        return fetch_pubmed_summary_by_pmid(query_or_pmid)

    pmid = lookup_pubmed_pmid_from_query(query_or_pmid)
    if not pmid:
        raise ValueError("No PubMed result found for the provided query.")

    return fetch_pubmed_summary_by_pmid(pmid)