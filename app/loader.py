"""
Document loading module.

Supports:
- .txt
- .md
- .pdf
- .epub

Also enriches loaded documents with sidecar metadata when available.
"""

from pathlib import Path

from bs4 import BeautifulSoup
from ebooklib import epub, ITEM_DOCUMENT
from langchain_core.documents import Document
from langchain_community.document_loaders import PyPDFLoader

from app.config import DATA_DIR
from app.metadata import load_sidecar_metadata


def _merge_sidecar_metadata(file_path: Path, metadata: dict) -> dict:
    """
    Merge source file metadata with sidecar metadata.
    """
    sidecar = load_sidecar_metadata(file_path)
    merged = dict(metadata)

    for key in ["title", "authors", "year", "url"]:
        if sidecar.get(key) is not None:
            merged[key] = sidecar[key]

    return merged


def load_txt_or_md(file_path: Path) -> list[Document]:
    text = file_path.read_text(encoding="utf-8").strip()

    if not text:
        print(f"[DEBUG] Skipping empty file: {file_path.name}")
        return []

    metadata = _merge_sidecar_metadata(
        file_path,
        {
            "source": file_path.name,
            "file_type": file_path.suffix.lower(),
        },
    )

    return [Document(page_content=text, metadata=metadata)]


def load_pdf(file_path: Path) -> list[Document]:
    loader = PyPDFLoader(str(file_path))
    pdf_docs = loader.load()

    print(f"[DEBUG] Loaded {len(pdf_docs)} pages from {file_path.name}")

    for i, doc in enumerate(pdf_docs, start=1):
        doc.metadata = _merge_sidecar_metadata(
            file_path,
            {
                "source": file_path.name,
                "file_type": ".pdf",
                "page_label": i,
                "trust_score": 0.5,
                "user_trusted": False,
                "excluded": False
            },
        )

    return pdf_docs


def load_epub(file_path: Path) -> list[Document]:
    book = epub.read_epub(str(file_path))
    documents: list[Document] = []
    section_count = 0

    for item in book.get_items():
        if item.get_type() != ITEM_DOCUMENT:
            continue

        html_content = item.get_content()
        soup = BeautifulSoup(html_content, "html.parser")

        for tag in soup(["script", "style"]):
            tag.decompose()

        text = soup.get_text(separator="\n", strip=True).strip()

        if not text or len(text) < 30:
            continue

        section_count += 1

        metadata = _merge_sidecar_metadata(
            file_path,
            {
                "source": file_path.name,
                "file_type": ".epub",
                "section": section_count,
                "item_id": item.get_id(),
                "trust_score": 0.5,
                "user_trusted": False,
                "excluded": False

            },
        )

        documents.append(Document(page_content=text, metadata=metadata))

    print(f"[DEBUG] Loaded {len(documents)} sections from {file_path.name}")
    return documents


def load_domain_documents() -> list[Document]:
    documents: list[Document] = []

    print(f"\n[DEBUG] Looking for documents in: {DATA_DIR}")

    if not DATA_DIR.exists():
        raise FileNotFoundError(
            f"Domain documents folder does not exist: {DATA_DIR}"
        )

    for file_path in DATA_DIR.rglob("*"):
        if not file_path.is_file():
            continue

        # Skip sidecar metadata files
        if file_path.name.endswith(".meta.json"):
            continue

        print(f"[DEBUG] Found file: {file_path.name}")

        suffix = file_path.suffix.lower()

        try:
            if suffix in [".txt", ".md"]:
                documents.extend(load_txt_or_md(file_path))

            elif suffix == ".pdf":
                documents.extend(load_pdf(file_path))

            elif suffix == ".epub":
                documents.extend(load_epub(file_path))

            else:
                print(f"[DEBUG] Skipping unsupported file type: {file_path.name}")

        except Exception as e:
            print(f"[DEBUG] Failed to load {file_path.name}: {e}")

    print(f"[DEBUG] Total loaded documents: {len(documents)}")
    return documents