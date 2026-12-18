from collections import defaultdict
from typing import Callable, Any

class EventBus:

    def __init__(self):
        self._subscribers = defaultdict(list)
    def subscribe(self, event_type: type, handler: Callable):
        self._subscribers[event_type].append(handler)

    def publish(self, event: Any):
        event_type = type(event)

        for handler in self._subscribers[event_type]:
            handler(event)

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

def log_node_started(event: NodeStarted):
    print(f"Node {event.node_id} started")


bus = EventBus()
print(bus)

bus.subscribe(NodeStarted, log_node_started)
print(bus._subscribers)
evt = NodeStarted(node_id = 123, timestamp = 'abc')
bus.publish(evt)
