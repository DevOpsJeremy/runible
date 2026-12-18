from collections import defaultdict
from collections.abc import Callable
from concurrent.futures import CancelledError, ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime
from typing import Any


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


class EventBus:
    def __init__(self, max_workers: int = 4):
        self._subscribers = defaultdict(list)
        self._executor = ThreadPoolExecutor(max_workers=max_workers)

    def subscribe(self, event_type: type, handler: Callable):
        self._subscribers[event_type].append(handler)

    def publish(self, event: Any):
        def process_handler_finish(future):
            exception = future.exception()
            if exception and exception is not CancelledError:
                raise exception

        event_type = type(event)

        for handler in self._subscribers[event_type]:
            future = self._executor.submit(handler, event)
            future.add_done_callback(process_handler_finish)

    def close(self):
        self._executor.shutdown(wait=True)
