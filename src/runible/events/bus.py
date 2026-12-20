from collections import defaultdict
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from enum import Enum, auto
from typing import Any

from ..errors import RunibleNotInitializedError


class HandlerType(Enum):
    ASYNC = auto()
    SYNC = auto()


class EventBus:
    def __init__(self, max_workers: int = 100):
        self._subscribers = defaultdict(lambda: defaultdict(list))
        self._executor = ThreadPoolExecutor(max_workers=max_workers)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, esc_value, traceback):
        self.close()
        return False

    def subscribe(self, event_type: type, handler: Callable, blocking: bool = False):
        handler_type = HandlerType.SYNC if blocking else HandlerType.ASYNC
        self._subscribers[event_type][handler_type].append(handler)

    @staticmethod
    def _process_handler_finish(future):
        if future.cancelled():
            return

        exception = future.exception()
        if exception:
            raise exception

    def publish(self, event: Any):
        if isinstance(event, type):
            raise RunibleNotInitializedError(event)

        event_type = type(event)

        for handler in self._subscribers[event_type][HandlerType.ASYNC]:
            future = self._executor.submit(handler, event)
            future.add_done_callback(self._process_handler_finish)

        for handler in self._subscribers[event_type][HandlerType.SYNC]:
            handler(event)

    def close(self):
        self._executor.shutdown(wait=True)
