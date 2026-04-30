"""
Report export helpers for the Scientific Research Assistant.

Phase 5 Step 4 adds:
- Markdown export
- HTML export
- clickable research pack bundles
- export folder management
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, List, Dict
import html

from app.config import BASE_DIR


EXPORT_DIR = BASE_DIR / "data" / "exports"


def ensure_export_dir() -> Path:
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    return EXPORT_DIR


def _timestamp() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def _safe_slug(text: str, fallback: str = "report") -> str:
    cleaned = "".join(ch.lower() if ch.isalnum() else "_" for ch in text[:80])
    cleaned = "_".join(part for part in cleaned.split("_") if part)
    return cleaned or fallback


def _write_text(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def _html_page(title: str, body: str) -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{html.escape(title)}</title>
<style>
body {{
  font-family: Arial, Helvetica, sans-serif;
  max-width: 1100px;
  margin: 40px auto;
  padding: 0 16px;
  line-height: 1.5;
}}
h1, h2, h3 {{ margin-top: 1.2em; }}
pre {{
  white-space: pre-wrap;
  word-wrap: break-word;
  background: #f6f6f6;
  padding: 12px;
  border-radius: 8px;
}}
.card {{
  border: 1px solid #ddd;
  border-radius: 10px;
  padding: 14px;
  margin: 10px 0;
}}
small {{ color: #666; }}
a {{ word-break: break-all; }}
</style>
</head>
<body>
{body}
</body>
</html>
"""


def format_citations_markdown(citations: list[Any]) -> str:
    if not citations:
        return "- No sources returned\n"

    lines = []
    for citation in citations:
        lines.append(f"- File: {citation.source_file}")
        if getattr(citation, "title", None):
            lines.append(f"  - Title: {citation.title}")
        if getattr(citation, "authors", None):
            lines.append(f"  - Authors: {', '.join(citation.authors)}")
        if getattr(citation, "year", None):
            lines.append(f"  - Year: {citation.year}")
        if getattr(citation, "doi", None):
            lines.append(f"  - DOI: {citation.doi}")
        if getattr(citation, "pmid", None):
            lines.append(f"  - PMID: {citation.pmid}")
        if getattr(citation, "url", None):
            lines.append(f"  - URL: {citation.url}")
    return "\n".join(lines) + "\n"


def format_scholarly_results_markdown(results: List[Dict[str, Any]]) -> str:
    if not results:
        return "_No scholarly results available._\n"

    lines = []
    for idx, item in enumerate(results, start=1):
        title = item.get("title") or "Untitled article"
        authors = ", ".join(item.get("authors", [])) if item.get("authors") else "Unknown authors"
        year = item.get("year") or "----"
        source = item.get("source") or "Unknown"
        journal = item.get("journal") or "Unknown journal"
        score = item.get("relevance_score", 0.0)
        doi = item.get("doi") or "N/A"
        pmid = item.get("pmid") or "N/A"
        url = item.get("url") or "N/A"
        abstract = item.get("abstract") or "No abstract available."

        lines.append(f"## {idx}. {title}")
        lines.append(f"- Source: {source}")
        lines.append(f"- Authors: {authors}")
        lines.append(f"- Year: {year}")
        lines.append(f"- Journal: {journal}")
        lines.append(f"- Relevance Score: {score}")
        lines.append(f"- DOI: {doi}")
        lines.append(f"- PMID: {pmid}")
        lines.append(f"- URL: {url}")
        lines.append("")
        lines.append("### Abstract / Summary")
        lines.append(abstract)
        lines.append("")

    return "\n".join(lines)


def format_scholarly_results_html(results: List[Dict[str, Any]]) -> str:
    if not results:
        return "<p>No scholarly results available.</p>"

    blocks = []
    for idx, item in enumerate(results, start=1):
        title = html.escape(item.get("title") or "Untitled article")
        authors = html.escape(", ".join(item.get("authors", [])) if item.get("authors") else "Unknown authors")
        year = html.escape(item.get("year") or "----")
        source = html.escape(item.get("source") or "Unknown")
        journal = html.escape(item.get("journal") or "Unknown journal")
        score = html.escape(str(item.get("relevance_score", 0.0)))
        doi = html.escape(item.get("doi") or "N/A")
        pmid = html.escape(item.get("pmid") or "N/A")
        url = item.get("url") or ""
        abstract = html.escape(item.get("abstract") or "No abstract available.")

        url_html = f'<a href="{html.escape(url)}">{html.escape(url)}</a>' if url else "N/A"

        blocks.append(f"""
<div class="card">
  <h2>{idx}. {title}</h2>
  <p><strong>Source:</strong> {source}<br>
  <strong>Authors:</strong> {authors}<br>
  <strong>Year:</strong> {year}<br>
  <strong>Journal:</strong> {journal}<br>
  <strong>Relevance Score:</strong> {score}<br>
  <strong>DOI:</strong> {doi}<br>
  <strong>PMID:</strong> {pmid}<br>
  <strong>URL:</strong> {url_html}</p>
  <h3>Abstract / Summary</h3>
  <p>{abstract}</p>
</div>
""")
    return "\n".join(blocks)


def export_latest_response(
    query: str,
    route: str,
    result: Any,
    scholarly_results: List[Dict[str, Any]],
) -> Dict[str, Path]:
    ensure_export_dir()
    stamp = _timestamp()
    slug = _safe_slug(query, "response")
    base = EXPORT_DIR / f"{stamp}_{slug}"

    md_lines = [
        "# Latest Assistant Response",
        "",
        f"**Query:** {query}",
        f"**Route:** {route}",
        "",
    ]

    html_body = [
        "<h1>Latest Assistant Response</h1>",
        f"<p><strong>Query:</strong> {html.escape(query)}<br><strong>Route:</strong> {html.escape(route)}</p>",
    ]

    if route == "hypothesis":
        supporting = [f"- {x}" for x in result.supporting_evidence] if result.supporting_evidence else ["- None found"]
        opposing = [f"- {x}" for x in result.opposing_or_limiting_evidence] if result.opposing_or_limiting_evidence else ["- None found"]
        gaps = [f"- {x}" for x in result.evidence_gaps] if result.evidence_gaps else ["- None noted"]

        md_lines.extend([
            "## Hypothesis Evaluation",
            f"**Hypothesis:** {result.hypothesis}",
            f"**Verdict:** {result.verdict}",
            f"**Evidence Strength:** {result.evidence_strength}",
            f"**Evidence Type:** {result.evidence_type}",
            f"**Confidence:** {result.confidence}",
            "",
            "### Supporting Evidence",
            *supporting,
            "",
            "### Opposing / Limiting Evidence",
            *opposing,
            "",
            "### Evidence Gaps",
            *gaps,
            "",
            "### Reasoning",
            result.reasoning,
            "",
            "### Sources",
            format_citations_markdown(result.cited_sources),
        ])

        html_body.append(f"""
<h2>Hypothesis Evaluation</h2>
<p><strong>Hypothesis:</strong> {html.escape(result.hypothesis)}<br>
<strong>Verdict:</strong> {html.escape(result.verdict)}<br>
<strong>Evidence Strength:</strong> {html.escape(result.evidence_strength)}<br>
<strong>Evidence Type:</strong> {html.escape(result.evidence_type)}<br>
<strong>Confidence:</strong> {html.escape(result.confidence)}</p>
<h3>Supporting Evidence</h3>
<ul>{''.join(f'<li>{html.escape(x)}</li>' for x in result.supporting_evidence) if result.supporting_evidence else '<li>None found</li>'}</ul>
<h3>Opposing / Limiting Evidence</h3>
<ul>{''.join(f'<li>{html.escape(x)}</li>' for x in result.opposing_or_limiting_evidence) if result.opposing_or_limiting_evidence else '<li>None found</li>'}</ul>
<h3>Evidence Gaps</h3>
<ul>{''.join(f'<li>{html.escape(x)}</li>' for x in result.evidence_gaps) if result.evidence_gaps else '<li>None noted</li>'}</ul>
<h3>Reasoning</h3>
<p>{html.escape(result.reasoning)}</p>
""")

    elif route == "plan":
        md_lines.extend([
            "## Research Plan",
            f"**Topic Summary:** {result.topic_summary}",
            "",
            "### Current Understanding",
            *[f"- {x}" for x in result.current_understanding],
            "",
            "### Key Uncertainties",
            *[f"- {x}" for x in result.key_uncertainties],
            "",
            "### Recommended Next Questions",
            *[f"- {x}" for x in result.recommended_next_questions],
            "",
            "### Recommended Sources To Add",
            *[f"- {x}" for x in result.recommended_sources_to_add],
            "",
            "### Practical Next Steps",
            *[f"- {x}" for x in result.practical_next_steps],
            "",
        ])

        html_body.append(f"""
<h2>Research Plan</h2>
<p><strong>Topic Summary:</strong> {html.escape(result.topic_summary)}</p>
<h3>Current Understanding</h3>
<ul>{''.join(f'<li>{html.escape(x)}</li>' for x in result.current_understanding)}</ul>
<h3>Key Uncertainties</h3>
<ul>{''.join(f'<li>{html.escape(x)}</li>' for x in result.key_uncertainties)}</ul>
<h3>Recommended Next Questions</h3>
<ul>{''.join(f'<li>{html.escape(x)}</li>' for x in result.recommended_next_questions)}</ul>
<h3>Recommended Sources To Add</h3>
<ul>{''.join(f'<li>{html.escape(x)}</li>' for x in result.recommended_sources_to_add)}</ul>
<h3>Practical Next Steps</h3>
<ul>{''.join(f'<li>{html.escape(x)}</li>' for x in result.practical_next_steps)}</ul>
""")

    else:
        limitations = [f"- {x}" for x in result.limitations] if result.limitations else ["- None noted"]

        md_lines.extend([
            "## Answer",
            result.answer,
            "",
            f"**Detected Explanation Level:** {result.explanation_level}",
            f"**Evidence Strength:** {result.evidence_strength}",
            f"**Evidence Type:** {result.evidence_type}",
            f"**Confidence:** {result.confidence}",
            "",
            "### Key Points",
            *[f"- {x}" for x in result.key_points],
            "",
            "### Limitations",
            *limitations,
            "",
            "### Sources",
            format_citations_markdown(result.cited_sources),
        ])

        html_body.append(f"""
<h2>Answer</h2>
<p>{html.escape(result.answer)}</p>
<p><strong>Detected Explanation Level:</strong> {html.escape(result.explanation_level)}<br>
<strong>Evidence Strength:</strong> {html.escape(result.evidence_strength)}<br>
<strong>Evidence Type:</strong> {html.escape(result.evidence_type)}<br>
<strong>Confidence:</strong> {html.escape(result.confidence)}</p>
<h3>Key Points</h3>
<ul>{''.join(f'<li>{html.escape(x)}</li>' for x in result.key_points)}</ul>
<h3>Limitations</h3>
<ul>{''.join(f'<li>{html.escape(x)}</li>' for x in result.limitations) if result.limitations else '<li>None noted</li>'}</ul>
""")

    md_lines.extend([
        "",
        "## Related Scholarly Results",
        format_scholarly_results_markdown(scholarly_results),
    ])
    html_body.extend([
        "<h2>Related Scholarly Results</h2>",
        format_scholarly_results_html(scholarly_results),
    ])

    md_path = _write_text(base.with_suffix(".md"), "\n".join(md_lines))
    html_path = _write_text(base.with_suffix(".html"), _html_page("Latest Assistant Response", "\n".join(html_body)))
    return {"markdown": md_path, "html": html_path}


def export_literature_map(query: str, literature_map: Any) -> Dict[str, Path]:
    ensure_export_dir()
    stamp = _timestamp()
    slug = _safe_slug(query, "literature_map")
    base = EXPORT_DIR / f"{stamp}_{slug}_literature_map"

    md_lines = [
        "# Literature Map",
        "",
        f"**Active Query:** {literature_map.active_query}",
        "",
        "## Top Sources",
    ]

    html_body = [
        "<h1>Literature Map</h1>",
        f"<p><strong>Active Query:</strong> {html.escape(literature_map.active_query)}</p>",
        "<h2>Top Sources</h2>",
    ]

    for source in literature_map.top_sources:
        md_lines.extend([
            f"- **{source.source_file}** | score={source.score}",
            f"  - Title: {source.title or 'N/A'}",
            f"  - Topics: {', '.join(source.dominant_topics)}",
            f"  - Reason: {source.reason}",
        ])

        html_body.append(f"""
<div class="card">
  <strong>{html.escape(source.source_file)}</strong> | score={html.escape(str(source.score))}<br>
  <strong>Title:</strong> {html.escape(source.title or 'N/A')}<br>
  <strong>Topics:</strong> {html.escape(', '.join(source.dominant_topics))}<br>
  <strong>Reason:</strong> {html.escape(source.reason)}
</div>
""")

    md_lines.extend(["", "## Clusters"])
    html_body.append("<h2>Clusters</h2>")

    for cluster in literature_map.clusters:
        md_lines.extend([
            f"### {cluster.cluster_name}",
            f"- Sources: {', '.join(cluster.source_files)}",
            f"- Top Terms: {', '.join(cluster.top_terms)}",
            f"- Summary: {cluster.summary}",
            "",
        ])

        html_body.append(f"""
<div class="card">
  <h3>{html.escape(cluster.cluster_name)}</h3>
  <p><strong>Sources:</strong> {html.escape(', '.join(cluster.source_files))}<br>
  <strong>Top Terms:</strong> {html.escape(', '.join(cluster.top_terms))}<br>
  <strong>Summary:</strong> {html.escape(cluster.summary)}</p>
</div>
""")

    md_lines.extend([
        "## Major Themes",
        *[f"- {x}" for x in literature_map.major_themes],
        "",
        "## Possible Conflicts or Gaps",
        *[f"- {x}" for x in literature_map.possible_conflicts_or_gaps],
    ])

    html_body.append("<h2>Major Themes</h2><ul>" + "".join(f"<li>{html.escape(x)}</li>" for x in literature_map.major_themes) + "</ul>")
    html_body.append("<h2>Possible Conflicts or Gaps</h2><ul>" + "".join(f"<li>{html.escape(x)}</li>" for x in literature_map.possible_conflicts_or_gaps) + "</ul>")

    md_path = _write_text(base.with_suffix(".md"), "\n".join(md_lines))
    html_path = _write_text(base.with_suffix(".html"), _html_page("Literature Map", "\n".join(html_body)))
    return {"markdown": md_path, "html": html_path}


def export_research_plan(plan: Any, topic_hint: str = "research_plan") -> Dict[str, Path]:
    ensure_export_dir()
    stamp = _timestamp()
    slug = _safe_slug(topic_hint, "research_plan")
    base = EXPORT_DIR / f"{stamp}_{slug}_plan"

    md_lines = [
        "# Research Plan",
        "",
        f"**Topic Summary:** {plan.topic_summary}",
        "",
        "## Current Understanding",
        *[f"- {x}" for x in plan.current_understanding],
        "",
        "## Key Uncertainties",
        *[f"- {x}" for x in plan.key_uncertainties],
        "",
        "## Recommended Next Questions",
        *[f"- {x}" for x in plan.recommended_next_questions],
        "",
        "## Recommended Sources To Add",
        *[f"- {x}" for x in plan.recommended_sources_to_add],
        "",
        "## Practical Next Steps",
        *[f"- {x}" for x in plan.practical_next_steps],
        "",
    ]

    html_body = f"""
<h1>Research Plan</h1>
<p><strong>Topic Summary:</strong> {html.escape(plan.topic_summary)}</p>
<h2>Current Understanding</h2>
<ul>{''.join(f'<li>{html.escape(x)}</li>' for x in plan.current_understanding)}</ul>
<h2>Key Uncertainties</h2>
<ul>{''.join(f'<li>{html.escape(x)}</li>' for x in plan.key_uncertainties)}</ul>
<h2>Recommended Next Questions</h2>
<ul>{''.join(f'<li>{html.escape(x)}</li>' for x in plan.recommended_next_questions)}</ul>
<h2>Recommended Sources To Add</h2>
<ul>{''.join(f'<li>{html.escape(x)}</li>' for x in plan.recommended_sources_to_add)}</ul>
<h2>Practical Next Steps</h2>
<ul>{''.join(f'<li>{html.escape(x)}</li>' for x in plan.practical_next_steps)}</ul>
"""

    md_path = _write_text(base.with_suffix(".md"), "\n".join(md_lines))
    html_path = _write_text(base.with_suffix(".html"), _html_page("Research Plan", html_body))
    return {"markdown": md_path, "html": html_path}


def build_research_pack(
    query: str,
    route: str,
    result: Any,
    scholarly_results: List[Dict[str, Any]],
    literature_map: Any | None = None,
    research_plan: Any | None = None,
) -> Path:
    ensure_export_dir()
    stamp = _timestamp()
    pack_dir = EXPORT_DIR / f"{stamp}_{_safe_slug(query, 'research_pack')}_pack"
    pack_dir.mkdir(parents=True, exist_ok=True)

    response_exports = export_latest_response(query, route, result, scholarly_results)
    copied_names = []

    for path in response_exports.values():
        target = pack_dir / path.name
        target.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
        copied_names.append(target.name)

    if literature_map is not None:
        lit_exports = export_literature_map(query, literature_map)
        for path in lit_exports.values():
            target = pack_dir / path.name
            target.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
            copied_names.append(target.name)

    if research_plan is not None:
        plan_exports = export_research_plan(research_plan, topic_hint=query)
        for path in plan_exports.values():
            target = pack_dir / path.name
            target.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
            copied_names.append(target.name)

    scholarly_html = format_scholarly_results_html(scholarly_results)
    link_items = [f'<li><a href="{html.escape(name)}">{html.escape(name)}</a></li>' for name in copied_names]

    index_body = f"""
<h1>Research Pack</h1>
<p><strong>Query:</strong> {html.escape(query)}<br>
<strong>Route:</strong> {html.escape(route)}<br>
<small>Generated: {html.escape(datetime.now().isoformat(sep=' ', timespec='seconds'))}</small></p>

<h2>Exported Files</h2>
<ul>
{''.join(link_items)}
</ul>

<h2>Scholarly Results Snapshot</h2>
{scholarly_html}
"""

    _write_text(pack_dir / "index.html", _html_page("Research Pack", index_body))
    _write_text(
        pack_dir / "README.md",
        "\n".join([
            "# Research Pack",
            "",
            f"Query: {query}",
            f"Route: {route}",
            "",
            "Generated files:",
            *[f"- {name}" for name in ["index.html"] + copied_names],
            "",
        ])
    )

    return pack_dir