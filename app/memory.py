"""
Persistent memory module for the Scientific Research Assistant.
"""

import json
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any

from app.config import MEMORY_DIR, SESSION_MEMORY_PATH


@dataclass
class SessionMemory:
    conversation_history: List[Dict[str, Any]] = field(default_factory=list)
    research_notes: List[str] = field(default_factory=list)
    active_topics: List[str] = field(default_factory=list)
    unresolved_claims: List[str] = field(default_factory=list)
    suggested_next_steps: List[str] = field(default_factory=list)

    def add_turn(self, user_input: str, assistant_output: str, question_type: str) -> None:
        self.conversation_history.append(
            {
                "user_input": user_input,
                "assistant_output": assistant_output,
                "question_type": question_type,
            }
        )
        self.save()

    def add_research_note(self, note: str) -> None:
        self.research_notes.append(note)
        self.save()

    def add_active_topic(self, topic: str) -> None:
        if topic and topic not in self.active_topics:
            self.active_topics.append(topic)
            self.save()

    def add_unresolved_claim(self, claim: str) -> None:
        if claim and claim not in self.unresolved_claims:
            self.unresolved_claims.append(claim)
            self.save()

    def add_suggested_next_step(self, step: str) -> None:
        if step and step not in self.suggested_next_steps:
            self.suggested_next_steps.append(step)
            self.save()

    def get_recent_history(self, limit: int = 5) -> str:
        recent = self.conversation_history[-limit:]

        if not recent:
            return "No prior conversation history."

        lines = []
        for turn in recent:
            lines.append(f"User: {turn['user_input']}")
            lines.append(f"Assistant: {turn['assistant_output']}")
            lines.append(f"Type: {turn['question_type']}")
            lines.append("")

        return "\n".join(lines).strip()

    def get_research_notes(self, limit: int = 8) -> str:
        notes = self.research_notes[-limit:]

        if not notes:
            return "No research notes yet."

        return "\n".join(f"- {note}" for note in notes)

    def get_active_topics_text(self, limit: int = 8) -> str:
        topics = self.active_topics[-limit:]
        if not topics:
            return "No active topics yet."
        return "\n".join(f"- {topic}" for topic in topics)

    def get_unresolved_claims_text(self, limit: int = 8) -> str:
        claims = self.unresolved_claims[-limit:]
        if not claims:
            return "No unresolved claims recorded."
        return "\n".join(f"- {claim}" for claim in claims)

    def get_suggested_next_steps_text(self, limit: int = 8) -> str:
        steps = self.suggested_next_steps[-limit:]
        if not steps:
            return "No suggested next steps recorded."
        return "\n".join(f"- {step}" for step in steps)

    def save(self) -> None:
        MEMORY_DIR.mkdir(parents=True, exist_ok=True)
        SESSION_MEMORY_PATH.write_text(
            json.dumps(asdict(self), indent=2),
            encoding="utf-8"
        )

    @classmethod
    def load(cls) -> "SessionMemory":
        MEMORY_DIR.mkdir(parents=True, exist_ok=True)

        if not SESSION_MEMORY_PATH.exists():
            return cls()

        try:
            data = json.loads(SESSION_MEMORY_PATH.read_text(encoding="utf-8"))
            return cls(
                conversation_history=data.get("conversation_history", []),
                research_notes=data.get("research_notes", []),
                active_topics=data.get("active_topics", []),
                unresolved_claims=data.get("unresolved_claims", []),
                suggested_next_steps=data.get("suggested_next_steps", []),
            )
        except Exception:
            return cls()

    def reset(self) -> None:
        self.conversation_history = []
        self.research_notes = []
        self.active_topics = []
        self.unresolved_claims = []
        self.suggested_next_steps = []
        self.save()