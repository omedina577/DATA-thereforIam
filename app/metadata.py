"""
Metadata helpers for scholarly source extraction and citation enrichment.
"""

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from bs4 import BeautifulSoup
from pypdf import PdfReader

from app.config import DATA_DIR


DOI_PATTERN = re.compile(r"\b10\.\d{4,9}/[-._;()/:A-Z0-9]+\b", re.IGNORECASE)
PMID_PATTERN = re.compile(r"\bPMID[:\s]*([0-9]{4,10})\b", re.IGNORECASE)


def sidecar_metadata_path(file_path: Path) -> Path:
    return file_path.with_name(file_path.name + ".meta.json")


def save_sidecar_metadata(file_path: Path, metadata: Dict[str, Any]) -> None:
    meta_path = sidecar_metadata_path(file_path)
    meta_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")


def load_sidecar_metadata(file_path: Path) -> Dict[str, Any]:
    meta_path = sidecar_metadata_path(file_path)
    if not meta_path.exists():
        return {}

    try:
        return json.loads(meta_path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def clean_title(text: Optional[str]) -> Optional[str]:
    if not text:
        return None
    text = re.sub(r"\s+", " ", text).strip()
    return text or None


def infer_year_from_text(text: str) -> Optional[str]:
    matches = re.findall(r"\b(19\d{2}|20\d{2})\b", text)
    if not matches:
        return None
    return matches[0]


def infer_doi_from_text(text: str) -> Optional[str]:
    match = DOI_PATTERN.search(text or "")
    return match.group(0) if match else None


def infer_pmid_from_text(text: str) -> Optional[str]:
    match = PMID_PATTERN.search(text or "")
    return match.group(1) if match else None


def extract_pdf_metadata(file_path: Path) -> Dict[str, Any]:
    result: Dict[str, Any] = {}

    try:
        reader = PdfReader(str(file_path))
        meta = reader.metadata or {}

        title = clean_title(meta.get("/Title"))
        author_raw = meta.get("/Author")

        authors: Optional[List[str]] = None
        if author_raw:
            authors = [a.strip() for a in re.split(r";|,| and ", str(author_raw)) if a.strip()]

        year = None
        raw_creation = meta.get("/CreationDate")
        if raw_creation:
            year_match = re.search(r"(19\d{2}|20\d{2})", str(raw_creation))
            if year_match:
                year = year_match.group(1)

        first_page_text = ""
        if len(reader.pages) > 0:
            first_page_text = reader.pages[0].extract_text() or ""

        if not year:
            year = infer_year_from_text(first_page_text)

        doi = infer_doi_from_text(first_page_text)
        pmid = infer_pmid_from_text(first_page_text)

        result.update(
            {
                "title": title,
                "authors": authors,
                "year": year,
                "doi": doi,
                "pmid": pmid,
            }
        )

    except Exception:
        pass

    return result


def extract_html_metadata(html: str, fallback_url: Optional[str] = None) -> Dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")

    def meta_content(*names: str) -> Optional[str]:
        for name in names:
            tag = soup.find("meta", attrs={"name": name}) or soup.find("meta", attrs={"property": name})
            if tag and tag.get("content"):
                return tag.get("content").strip()
        return None

    title = (
        meta_content("citation_title", "dc.title", "og:title")
        or (soup.title.string.strip() if soup.title and soup.title.string else None)
    )
    title = clean_title(title)

    authors: List[str] = []
    for key in ["citation_author", "dc.creator", "author"]:
        for tag in soup.find_all("meta", attrs={"name": key}):
            if tag.get("content"):
                authors.append(tag["content"].strip())

    if not authors:
        og_author = meta_content("article:author")
        if og_author:
            authors = [og_author]

    year = None
    for key in ["citation_publication_date", "article:published_time", "dc.date"]:
        value = meta_content(key)
        if value:
            year_match = re.search(r"(19\d{2}|20\d{2})", value)
            if year_match:
                year = year_match.group(1)
                break

    doi = (
        meta_content("citation_doi", "dc.identifier")
        or infer_doi_from_text(html)
    )
    pmid = meta_content("citation_pmid") or infer_pmid_from_text(html)

    return {
        "title": title,
        "authors": authors or None,
        "year": year,
        "url": fallback_url,
        "doi": doi,
        "pmid": pmid,
    }


def build_citation_from_metadata(file_path: Path, default_source_name: Optional[str] = None) -> Dict[str, Any]:
    sidecar = load_sidecar_metadata(file_path)

    return {
        "source_file": default_source_name or file_path.name,
        "title": sidecar.get("title"),
        "authors": sidecar.get("authors"),
        "year": sidecar.get("year"),
        "url": sidecar.get("url"),
        "doi": sidecar.get("doi"),
        "pmid": sidecar.get("pmid"),
    }


def resolve_source_file(source_name: str) -> Optional[Path]:
    for path in DATA_DIR.rglob("*"):
        if path.is_file() and path.name == source_name:
            return path
    return None