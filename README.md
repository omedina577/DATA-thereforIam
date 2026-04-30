# Scientific Research Assistant

A desktop AI research assistant built in Python. It combines local document retrieval, scholarly article search, scientific visual discovery, research planning, literature mapping, workspace persistence, and export tools.

## Overview

Scientific Research Assistant is designed to help users ask factual scientific questions, evaluate hypotheses, explore research directions, and connect answers to supporting academic sources.

The app can work with local scientific documents such as PDFs, EPUBs, text files, and Markdown files. It also searches for scholarly articles and scientific visuals from reputable sources before using AI-generated diagrams as a fallback.

## Key Features

- Ask scientific questions through a desktop chat interface
- Retrieve answers from local scientific documents
- Evaluate hypotheses against available evidence
- Generate research plans
- Generate literature maps
- Search scholarly articles
- Display source metadata
- Search scientific visuals
- Prefer article-linked or free scientific images before AI-generated diagrams
- Generate fallback AI diagrams when no suitable scientific visual is available
- Display visuals inline
- Open selected visuals externally
- Save and load workspaces
- Export responses, research plans, literature maps, and research packs
- Run evaluation benchmarks
- Inspect retrieved chunks
- Rebuild vector index manually
- Track assistant traces

## Tech Stack

- Python
- Tkinter
- OpenAI API
- Chroma vector database
- LangChain
- Europe PMC
- Wikimedia Commons API
- Pillow
- Matplotlib
- ReportLab
- BeautifulSoup
- dotenv

## Project Structure

```text
Data,ThereforeIAm/
├── app/
│   ├── tkinter_demo.py
│   ├── research_agent.py
│   ├── vector_store.py
│   ├── source_ingest.py
│   ├── scholarly_search.py
│   ├── scientific_figures.py
│   ├── visual_search.py
│   ├── visual_generation.py
│   ├── report_export.py
│   ├── memory.py
│   ├── config.py
│   └── evaluation/
├── data/
│   ├── domain_docs/
│   ├── imported_sources/
│   ├── vector_db/
│   ├── memory/
│   ├── visuals/
│   ├── visual_cache/
│   ├── exports/
│   └── workspaces/
├── .env
├── requirements.txt
└── README.md

## Button and UI Reference

### Left Sidebar: Source and Workspace Controls

| Button | Function |
|---|---|
| Add Local Files | Lets the user upload local source files such as PDF, EPUB, TXT, or Markdown files into the local document library. |
| Add URL | Imports a source from a web URL when supported. |
| Add DOI | Attempts to import scholarly source metadata/content from a DOI identifier. |
| Add PMID | Attempts to import scholarly source metadata/content from a PubMed ID. |
| Reload Assistant | Reloads the assistant object and refreshes the active backend state. |
| Build / Rebuild Index | Rebuilds the vector database from the current local sources. Use this after adding or deleting documents. |
| Open Exports Folder | Opens the folder where exported reports, HTML files, Markdown files, and research packs are saved. |
| Open Latest Pack | Opens the most recently generated research pack. |
| Save | Saves the current workspace state. |
| Load | Loads a previously saved workspace. |
| Delete | Deletes the selected saved workspace. |
| Delete Selected Sources | Removes selected local source files from the source list. |
| Toggle Appearance | Switches between light mode and dark mode. |

### Center Panel: Research Output and Actions

| Button | Function |
|---|---|
| Ask | Sends the current question to the assistant. The assistant detects whether the input is a factual question, hypothesis, or research-planning request. |
| Follow-Ups | Suggests follow-up questions and unresolved research directions based on the current session. |
| Research Plan | Generates a structured research plan for the current topic. |
| Literature Map | Creates a high-level map of sources, themes, clusters, and evidence gaps. |
| Evaluation | Runs benchmark/evaluation checks for answer quality and system behavior. |
| Inspect Retrieval | Shows the retrieved document chunks used by the assistant for a query. |
| Clear Output | Clears the main output panel. This does not delete saved files or local sources. |
| Search 5 Scholarly Articles | Searches for five relevant scholarly articles related to the current query. |
| Export Latest Response | Exports the latest assistant response as supported report files. |
| Export Research Plan | Exports the generated research plan. |
| Export Literature Map | Exports the generated literature map. |
| Build Research Pack | Creates a bundled research pack containing response, sources, scholarly results, and related outputs. |
| Export PDF | Saves the current output panel as a PDF report to the local machine. |

### Right Panel: Scholarly Sources

| Button | Function |
|---|---|
| Import Selected | Imports selected scholarly result(s) into the local source library when possible. |
| Open Article Link | Opens the selected scholarly article link in a browser. |

### Right Panel: Visuals

| Button | Function |
|---|---|
| Generate Charts | Creates charts from the current scholarly results, such as source distribution and publication year distribution. |
| Search Images | Searches for relevant subject/process images from free scientific or educational sources. |
| Open Image | Opens the selected visual in an external viewer or browser. |
| Generate Diagram | Attempts to find a reputable scientific/process visual first. If no suitable source image is found, it generates an AI fallback diagram. |
| Explain Visual | Provides a text explanation of the selected visual based on its metadata, caption, and current query context. |

### Right Panel: Trace

| Button | Function |
|---|---|
| Refresh Trace | Refreshes the trace panel showing recent assistant workflow/debug information. |

## Current Visual Search Policy

The app prioritizes visuals in this order:

1. Reputable scientific article-linked figures or process diagrams.
2. Free scientific or educational visuals that directly match the subject or process.
3. AI-generated diagrams only as a fallback.

The system avoids using full article pages as images. It attempts to show visuals of the actual subject or process being asked about.

## Current Best Practices Followed

- Local source limit prevents overloading the vector database.
- Long-running tasks are moved toward background threads to reduce UI freezing.
- AI-generated diagrams are clearly labeled as fallback visuals.
- Scientific visuals are preferred over generated images for accuracy.
- Output can be exported for review and sharing.
- The app separates local sources, scholarly results, visuals, traces, and exports.
- The project uses a modular structure so components can be improved independently.

## Known Limitations

- Scientific figure extraction is still best-effort.
- Some article databases do not expose direct image URLs.
- AI-generated visuals should not be treated as scientific evidence.
- The desktop UI is functional but not fully native macOS.
- Large document sets can still slow down indexing.
- Explain Visual currently relies mostly on metadata/caption context, not full image understanding.
