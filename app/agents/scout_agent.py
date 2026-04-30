"""
Scout agent.

This agent is responsible for:
1. retrieving relevant source chunks
2. formatting context
3. extracting enriched source citations
"""

from typing import List

from app.metadata import build_citation_from_metadata, resolve_source_file
from app.schemas import SourceCitation


class ScoutAgent:
    """
    Retrieves and organizes relevant evidence from the vector store.
    """

    def __init__(self, vector_store) -> None:
        self.vector_store = vector_store

    def retrieve_documents(self, query: str, k: int = 6) -> List:
        return self.vector_store.similarity_search(query, k=k)

    def format_context(self, docs: List) -> str:
        formatted_chunks = []

        for doc in docs:
            source = doc.metadata.get("source", "unknown_source")
            page_label = doc.metadata.get("page_label")
            section = doc.metadata.get("section")
            title = doc.metadata.get("title")
            year = doc.metadata.get("year")

            location_parts = []

            if page_label is not None:
                location_parts.append(f"page {page_label}")
            if section is not None:
                location_parts.append(f"section {section}")
            if year is not None:
                location_parts.append(f"year {year}")

            location_text = f" ({', '.join(location_parts)})" if location_parts else ""
            title_prefix = f" title={title};" if title else ""

            formatted_chunks.append(
                f"[Source: {source}{location_text};{title_prefix}]\n{doc.page_content}"
            )

        return "\n\n".join(formatted_chunks)

    def extract_enriched_sources(self, docs: List) -> List[SourceCitation]:
        source_names = sorted({
            doc.metadata.get("source", "unknown_source")
            for doc in docs
        })

        citations: List[SourceCitation] = []

        for source_name in source_names:
            source_path = resolve_source_file(source_name)

            if source_path is None:
                citations.append(
                    SourceCitation(
                        source_file=source_name,
                        title=None,
                        authors=None,
                        year=None,
                        url=None,
                        doi=None,
                        pmid=None,
                    )
                )
                continue

            citation_data = build_citation_from_metadata(
                file_path=source_path,
                default_source_name=source_name
            )

            citations.append(SourceCitation(**citation_data))

        return citations