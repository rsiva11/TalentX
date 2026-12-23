"""Minimal validated task context; no credentials or candidate data in messages.""" 
from dataclasses import dataclass

from bson import ObjectId


@dataclass(frozen=True, slots=True)
class TaskContext:
    actor_id: str
    tenant_id: str
    request_id: str

    def __post_init__(self) -> None:
        if not ObjectId.is_valid(self.actor_id) or not ObjectId.is_valid(self.tenant_id):
            raise ValueError("Invalid task identity")
        if not (1 <= len(self.request_id) <= 128):
            raise ValueError("Invalid request identifier")
