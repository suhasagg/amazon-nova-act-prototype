from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import StrEnum

class MemoryKind(StrEnum):
    WORKING='working'; EPISODIC='episodic'; SEMANTIC='semantic'; PROCEDURAL='procedural'

@dataclass
class MemoryRecord:
    actor_id: str
    kind: MemoryKind
    text: str
    session_id: str | None = None
    importance: float = 0.5
    metadata: dict = field(default_factory=dict)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
