"""
Tracing module for observability and agent execution visibility.
"""

from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Any, Dict, List
import json


@dataclass
class TraceEvent:
    """
    Represents one agent or system action.
    """
    timestamp: str
    agent: str
    action: str
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TraceSession:
    """
    Stores trace events for the current user request.
    """
    events: List[TraceEvent] = field(default_factory=list)

    def add_event(self, agent: str, action: str, details: Dict[str, Any] | None = None) -> None:
        """
        Add a trace event.
        """
        self.events.append(
            TraceEvent(
                timestamp=datetime.utcnow().isoformat(),
                agent=agent,
                action=action,
                details=details or {},
            )
        )

    def clear(self) -> None:
        """
        Clear all trace events.
        """
        self.events = []

    def to_dict(self) -> List[Dict[str, Any]]:
        """
        Convert trace session to serializable list.
        """
        return [asdict(event) for event in self.events]

    def to_json(self) -> str:
        """
        Convert trace session to pretty JSON.
        """
        return json.dumps(self.to_dict(), indent=2)

    def to_pretty_text(self) -> str:
        """
        Return a readable text version of the trace.
        """
        if not self.events:
            return "No trace events recorded."

        lines = ["Agent Trace:"]
        for i, event in enumerate(self.events, start=1):
            lines.append(f"{i}. [{event.timestamp}] {event.agent} -> {event.action}")
            if event.details:
                for key, value in event.details.items():
                    lines.append(f"   - {key}: {value}")
        return "\n".join(lines)