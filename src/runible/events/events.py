from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class NodeStarted:
    node_id: str
    timestamp: datetime


@dataclass(frozen=True)
class NodeCompleted:
    node_id: str
    result: dict
    timestamp: datetime


@dataclass(frozen=True)
class NodeFailed:
    node_id: str
    error: Exception
    timestamp: datetime
