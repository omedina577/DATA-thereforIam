"""
Visual output helpers.

Provides:
- simple text visual aids for CLI
- saved matplotlib graphs when useful
"""

from collections import Counter
from pathlib import Path
from typing import List, Dict

import matplotlib.pyplot as plt

from app.config import BASE_DIR


VISUALS_DIR = BASE_DIR / "data" / "visuals"


def ensure_visual_dir() -> None:
    VISUALS_DIR.mkdir(parents=True, exist_ok=True)


def ascii_bar_chart(title: str, data: Dict[str, int], max_width: int = 40) -> str:
    """
    Return a text-based bar chart for terminal display.
    """
    if not data:
        return f"{title}\n(no data)"

    max_value = max(data.values())
    lines = [title]

    for label, value in sorted(data.items(), key=lambda x: x[1], reverse=True):
        bar_len = int((value / max_value) * max_width) if max_value else 0
        bar = "#" * bar_len
        lines.append(f"{label[:30]:30} | {bar} {value}")

    return "\n".join(lines)


def save_source_distribution_chart(source_counts: Dict[str, int], filename: str = "source_distribution.png") -> Path:
    """
    Save a source distribution chart.
    """
    ensure_visual_dir()

    labels = list(source_counts.keys())
    values = list(source_counts.values())

    plt.figure(figsize=(10, 6))
    plt.bar(labels, values)
    plt.xticks(rotation=45, ha="right")
    plt.ylabel("Retrieved chunk count")
    plt.title("Source Distribution")
    plt.tight_layout()

    output_path = VISUALS_DIR / filename
    plt.savefig(output_path, dpi=150)
    plt.close()

    return output_path


def save_topic_frequency_chart(topic_terms: List[str], filename: str = "topic_frequency.png") -> Path:
    """
    Save a topic frequency chart.
    """
    ensure_visual_dir()

    counts = Counter(topic_terms)
    labels = [term for term, _ in counts.most_common(10)]
    values = [count for _, count in counts.most_common(10)]

    plt.figure(figsize=(10, 6))
    plt.bar(labels, values)
    plt.xticks(rotation=45, ha="right")
    plt.ylabel("Frequency")
    plt.title("Top Topic Terms")
    plt.tight_layout()

    output_path = VISUALS_DIR / filename
    plt.savefig(output_path, dpi=150)
    plt.close()

    return output_path