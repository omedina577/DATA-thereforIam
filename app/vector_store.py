"""
Vector store module using Chroma.

This version:
- rebuilds only when sources changed
- builds into a fresh temporary directory
- swaps the new DB into place after success
- supports progress callbacks
- uses lighter chunking
- caps per-document chunk count
"""

import json
import math
import shutil
import time
import uuid
from pathlib import Path
from typing import Callable, Optional

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_chroma import Chroma

from app.config import (
    VECTOR_DB_DIR,
    OPENAI_API_KEY,
    DATA_DIR,
    CHUNK_SIZE,
    CHUNK_OVERLAP,
    MAX_CHUNKS_PER_DOCUMENT,
    EMBEDDING_BATCH_SIZE,
)
from app.loader import load_domain_documents


MANIFEST_PATH = VECTOR_DB_DIR / "source_manifest.json"
VECTOR_DB_PARENT = VECTOR_DB_DIR.parent

ProgressCallback = Optional[Callable[[str, int, int, str], None]]


def _emit_progress(
    callback: ProgressCallback,
    status: str,
    current: int,
    total: int,
    eta_text: str = "",
) -> None:
    if callback:
        callback(status, current, total, eta_text)


def _build_source_manifest() -> dict:
    manifest = {}

    if not DATA_DIR.exists():
        return manifest

    for file_path in DATA_DIR.rglob("*"):
        if file_path.is_file():
            suffix = file_path.suffix.lower()
            if suffix in {".pdf", ".epub", ".txt", ".md"}:
                manifest[str(file_path.relative_to(DATA_DIR))] = file_path.stat().st_mtime

    return manifest


def _load_existing_manifest() -> dict:
    if not MANIFEST_PATH.exists():
        return {}

    try:
        return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}


def sources_changed() -> bool:
    current_manifest = _build_source_manifest()
    old_manifest = _load_existing_manifest()
    return current_manifest != old_manifest


def _save_manifest(target_dir: Path) -> None:
    target_dir.mkdir(parents=True, exist_ok=True)
    manifest = _build_source_manifest()
    manifest_path = target_dir / "source_manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2),
        encoding="utf-8"
    )


def count_supported_source_files() -> int:
    if not DATA_DIR.exists():
        return 0

    count = 0
    for path in DATA_DIR.rglob("*"):
        if path.is_file() and path.suffix.lower() in {".pdf", ".epub", ".txt", ".md"}:
            count += 1
    return count


def _swap_in_new_vector_store(temp_dir: Path) -> None:
    """
    Replace the active vector store directory with the freshly built one.
    """
    backup_dir = VECTOR_DB_PARENT / f"vector_db_backup_{uuid.uuid4().hex[:8]}"

    if VECTOR_DB_DIR.exists():
        try:
            VECTOR_DB_DIR.rename(backup_dir)
        except Exception:
            shutil.rmtree(VECTOR_DB_DIR, ignore_errors=True)

    temp_dir.rename(VECTOR_DB_DIR)

    if backup_dir.exists():
        shutil.rmtree(backup_dir, ignore_errors=True)


def build_vector_store(
    max_retries: int = 3,
    progress_callback: ProgressCallback = None,
    force_rebuild: bool = False,
) -> Chroma:
    """
    Build a Chroma vector store from the domain documents with retries.

    Rebuild only happens if sources changed, unless force_rebuild=True.
    """
    if not force_rebuild and not sources_changed():
        _emit_progress(progress_callback, "No source changes detected. Skipping rebuild.", 100, 100, "")
        return load_vector_store()

    start_time = time.time()
    _emit_progress(progress_callback, "Loading documents...", 0, 100, "")

    documents = load_domain_documents()

    if not documents:
        raise ValueError(
            "No documents were loaded. Check data/domain_docs/ and make sure it contains supported non-empty files."
        )

    _emit_progress(
        progress_callback,
        f"Loaded {len(documents)} documents.",
        10,
        100,
        ""
    )

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP
    )

    capped_split_docs = []
    for idx, doc in enumerate(documents, start=1):
        split_docs = splitter.split_documents([doc])

        if len(split_docs) > MAX_CHUNKS_PER_DOCUMENT:
            split_docs = split_docs[:MAX_CHUNKS_PER_DOCUMENT]

        capped_split_docs.extend(split_docs)

        current_progress = 10 + int((idx / max(len(documents), 1)) * 20)
        elapsed = time.time() - start_time
        avg_per_doc = elapsed / idx if idx else 0
        remaining_docs = len(documents) - idx
        eta_seconds = int(avg_per_doc * remaining_docs)
        eta_text = f"ETA ~ {eta_seconds}s"

        _emit_progress(
            progress_callback,
            f"Chunking document {idx}/{len(documents)}...",
            current_progress,
            100,
            eta_text
        )

    if not capped_split_docs:
        raise ValueError(
            "Documents were loaded, but no chunks were created. Check file contents."
        )

    _emit_progress(
        progress_callback,
        f"Created {len(capped_split_docs)} chunks.",
        35,
        100,
        ""
    )

    embeddings = OpenAIEmbeddings(
        openai_api_key=OPENAI_API_KEY,
        chunk_size=EMBEDDING_BATCH_SIZE,
    )

    last_error = None
    batches = math.ceil(len(capped_split_docs) / EMBEDDING_BATCH_SIZE)

    for attempt in range(1, max_retries + 1):
        temp_dir = VECTOR_DB_PARENT / f"vector_db_build_{uuid.uuid4().hex[:8]}"
        temp_dir.mkdir(parents=True, exist_ok=True)

        try:
            _emit_progress(
                progress_callback,
                f"Building vector store (attempt {attempt}/{max_retries})...",
                40,
                100,
                ""
            )

            vector_store = None

            for batch_index in range(batches):
                start = batch_index * EMBEDDING_BATCH_SIZE
                end = start + EMBEDDING_BATCH_SIZE
                batch_docs = capped_split_docs[start:end]

                if batch_index == 0:
                    vector_store = Chroma.from_documents(
                        documents=batch_docs,
                        embedding=embeddings,
                        persist_directory=str(temp_dir)
                    )
                else:
                    vector_store.add_documents(batch_docs)

                elapsed = time.time() - start_time
                completed_batches = batch_index + 1
                avg_per_batch = elapsed / completed_batches if completed_batches else 0
                remaining_batches = batches - completed_batches
                eta_seconds = int(avg_per_batch * remaining_batches)
                eta_text = f"ETA ~ {eta_seconds}s"

                progress_value = 40 + int((completed_batches / max(batches, 1)) * 55)

                _emit_progress(
                    progress_callback,
                    f"Embedding batch {completed_batches}/{batches}...",
                    progress_value,
                    100,
                    eta_text
                )

            _save_manifest(temp_dir)

            # Release local handle before swap
            vector_store = None
            time.sleep(1)

            _swap_in_new_vector_store(temp_dir)

            total_elapsed = int(time.time() - start_time)
            _emit_progress(
                progress_callback,
                f"Index build complete in ~{total_elapsed}s.",
                100,
                100,
                ""
            )

            return load_vector_store()

        except Exception as exc:
            last_error = exc
            shutil.rmtree(temp_dir, ignore_errors=True)

            if attempt < max_retries:
                wait_seconds = attempt * 3
                _emit_progress(
                    progress_callback,
                    f"Build failed on attempt {attempt}. Retrying in {wait_seconds}s...",
                    40,
                    100,
                    ""
                )
                time.sleep(wait_seconds)

    raise RuntimeError(f"Failed to build vector store after {max_retries} attempts: {last_error}")


def load_vector_store() -> Chroma:
    VECTOR_DB_DIR.mkdir(parents=True, exist_ok=True)

    embeddings = OpenAIEmbeddings(
        openai_api_key=OPENAI_API_KEY,
        chunk_size=EMBEDDING_BATCH_SIZE,
    )

    return Chroma(
        persist_directory=str(VECTOR_DB_DIR),
        embedding_function=embeddings
    )