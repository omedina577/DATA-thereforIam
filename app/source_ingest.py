"""
Source ingestion module.

Supports:
- DOI ingestion via Crossref
- PMID/PubMed ingestion via NCBI E-utilities
- direct PDF URLs
- arXiv abstract and PDF URLs
- general article/web pages
"""

import re
from pathlib import Path
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

from app.config import IMPORTED_SOURCES_DIR
from app.metadata import (
    extract_html_metadata,
    extract_pdf_metadata,
    save_sidecar_metadata,
)
from app.scholarly_lookup import (
    fetch_crossref_metadata,
    fetch_pubmed_metadata,
    looks_like_doi,
)


def slugify_filename(text: str) -> str:
    text = text.strip().lower()
    text = re.sub(r"[^a-z0-9]+", "_", text)
    text = re.sub(r"_+", "_", text).strip("_")
    return text or "source"


def ensure_import_dir() -> None:
    IMPORTED_SOURCES_DIR.mkdir(parents=True, exist_ok=True)


def normalize_url(url: str) -> str:
    url = url.strip()

    if "arxiv.org/abs/" in url:
        paper_id = url.split("/abs/")[-1]
        return f"https://arxiv.org/pdf/{paper_id}.pdf"

    return url


def fetch_url(url: str) -> requests.Response:
    headers = {
        "User-Agent": "Mozilla/5.0 ScientificResearchAssistant/1.0"
    }
    response = requests.get(url, headers=headers, timeout=30)
    response.raise_for_status()
    return response


def save_pdf_from_url(url: str, content: bytes) -> Path:
    ensure_import_dir()

    parsed = urlparse(url)
    filename = Path(parsed.path).name

    if not filename.lower().endswith(".pdf"):
        filename = f"{slugify_filename(filename or 'paper')}.pdf"

    output_path = IMPORTED_SOURCES_DIR / filename
    output_path.write_bytes(content)

    pdf_meta = extract_pdf_metadata(output_path)
    pdf_meta["url"] = url
    save_sidecar_metadata(output_path, pdf_meta)

    return output_path


def extract_text_from_html(html: str) -> tuple[str, str]:
    soup = BeautifulSoup(html, "html.parser")

    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()

    title = "untitled_source"
    if soup.title and soup.title.string:
        title = soup.title.string.strip()

    main_candidates = soup.select("article, main")
    if main_candidates:
        text = "\n".join(
            candidate.get_text(separator="\n", strip=True)
            for candidate in main_candidates
        ).strip()
    else:
        text = soup.get_text(separator="\n", strip=True).strip()

    return title, text


def save_text_source(title: str, url: str, text: str, html: str) -> Path:
    ensure_import_dir()

    filename = f"{slugify_filename(title)}.md"
    output_path = IMPORTED_SOURCES_DIR / filename

    content = f"# {title}\n\nSource URL: {url}\n\n{text}\n"
    output_path.write_text(content, encoding="utf-8")

    html_meta = extract_html_metadata(html, fallback_url=url)
    save_sidecar_metadata(output_path, html_meta)

    return output_path


def save_metadata_only_source(metadata: dict, stem_prefix: str = "scholarly_source") -> Path:
    """
    Save a lightweight markdown source using metadata only.
    Useful for DOI/PMID ingestion when full text is not fetched yet.
    """
    ensure_import_dir()

    title = metadata.get("title") or stem_prefix
    filename = f"{slugify_filename(title)}.md"
    output_path = IMPORTED_SOURCES_DIR / filename

    lines = [
        f"# {metadata.get('title') or 'Untitled source'}",
        "",
    ]

    if metadata.get("authors"):
        lines.append("Authors: " + ", ".join(metadata["authors"]))
        lines.append("")

    if metadata.get("year"):
        lines.append(f"Year: {metadata['year']}")
        lines.append("")

    if metadata.get("doi"):
        lines.append(f"DOI: {metadata['doi']}")
        lines.append("")

    if metadata.get("pmid"):
        lines.append(f"PMID: {metadata['pmid']}")
        lines.append("")

    if metadata.get("url"):
        lines.append(f"Source URL: {metadata['url']}")
        lines.append("")

    lines.append("This source was added through scholarly metadata enrichment.")
    lines.append("Full text may not yet be available locally.")
    lines.append("")

    output_path.write_text("\n".join(lines), encoding="utf-8")
    save_sidecar_metadata(output_path, metadata)

    return output_path


def add_source_from_url(url: str) -> Path:
    normalized = normalize_url(url)

    # DOI URL support
    if "doi.org/" in normalized:
        doi = normalized.split("doi.org/")[-1]
        metadata = fetch_crossref_metadata(doi)
        return save_metadata_only_source(metadata, stem_prefix="doi_source")

    response = fetch_url(normalized)
    content_type = response.headers.get("Content-Type", "").lower()

    if normalized.lower().endswith(".pdf") or "application/pdf" in content_type:
        return save_pdf_from_url(normalized, response.content)

    html = response.text
    title, text = extract_text_from_html(html)

    if not text or len(text.strip()) < 100:
        raise ValueError("The webpage did not yield enough readable text to save as a source.")

    return save_text_source(title=title, url=normalized, text=text, html=html)


def add_source_from_identifier(identifier: str) -> Path:
    """
    Add a source from a DOI, PMID, or PubMed URL.
    """
    identifier = identifier.strip()

    if looks_like_doi(identifier):
        metadata = fetch_crossref_metadata(identifier)
        return save_metadata_only_source(metadata, stem_prefix="doi_source")

    if identifier.isdigit():
        metadata = fetch_pubmed_metadata(identifier)
        return save_metadata_only_source(metadata, stem_prefix="pubmed_source")

    if "pubmed.ncbi.nlm.nih.gov" in identifier:
        pmid = identifier.rstrip("/").split("/")[-1]
        metadata = fetch_pubmed_metadata(pmid)
        return save_metadata_only_source(metadata, stem_prefix="pubmed_source")

    raise ValueError("Identifier not recognized as DOI, PMID, or PubMed URL.")


def add_multiple_sources(urls: list[str]) -> list[Path]:
    saved_paths = []

    for url in urls:
        if not url.strip():
            continue

        saved_path = add_source_from_url(url.strip())
        saved_paths.append(saved_path)

    return saved_paths