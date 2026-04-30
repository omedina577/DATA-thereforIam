"""
Source ingestion helpers.
"""

from __future__ import annotations

import re
import requests
from pathlib import Path
from urllib.parse import urlparse

from app.config import IMPORTED_SOURCES_DIR


def _safe_filename(text: str, fallback: str = "source") -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", text.strip())
    return cleaned[:120] or fallback


def _write_metadata_sidecar(path: Path, metadata: dict) -> None:
    sidecar = path.with_name(path.name + ".meta.json")
    import json
    sidecar.write_text(json.dumps(metadata, indent=2), encoding="utf-8")


def add_source_from_url(url: str) -> Path:
    """
    Download a source from URL into imported_sources.
    """
    IMPORTED_SOURCES_DIR.mkdir(parents=True, exist_ok=True)

    resp = requests.get(url, timeout=60)
    resp.raise_for_status()

    parsed = urlparse(url)
    filename = Path(parsed.path).name or "downloaded_source"
    filename = _safe_filename(filename)

    if "." not in filename:
        content_type = resp.headers.get("content-type", "").lower()
        if "pdf" in content_type:
            filename += ".pdf"
        elif "html" in content_type:
            filename += ".html"
        else:
            filename += ".txt"

    path = IMPORTED_SOURCES_DIR / filename
    path.write_bytes(resp.content)

    _write_metadata_sidecar(path, {
        "source_type": "url",
        "url": url,
    })

    return path


def add_source_from_identifier(identifier: str) -> Path:
    """
    Add a source via DOI or PMID.
    """
    IMPORTED_SOURCES_DIR.mkdir(parents=True, exist_ok=True)

    identifier = identifier.strip()

    if identifier.isdigit():
        url = f"https://pubmed.ncbi.nlm.nih.gov/{identifier}/"
        filename = f"pmid_{identifier}.txt"
        path = IMPORTED_SOURCES_DIR / filename
        path.write_text(
            f"PubMed source placeholder for PMID {identifier}\nURL: {url}\n",
            encoding="utf-8",
        )
        _write_metadata_sidecar(path, {
            "source_type": "pmid",
            "pmid": identifier,
            "url": url,
        })
        return path

    doi = identifier.replace("https://doi.org/", "").replace("http://doi.org/", "")
    url = f"https://doi.org/{doi}"
    filename = f"doi_{_safe_filename(doi)}.txt"
    path = IMPORTED_SOURCES_DIR / filename
    path.write_text(
        f"DOI source placeholder for DOI {doi}\nURL: {url}\n",
        encoding="utf-8",
    )
    _write_metadata_sidecar(path, {
        "source_type": "doi",
        "doi": doi,
        "url": url,
    })
    return path