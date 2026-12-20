from collections import defaultdict
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from enum import Enum, auto
from typing import Any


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

    def get_subscribers(self, event_type: type):
        return self._subscribers.get(event_type)

    def get_subscribers_by_handler_type(
        self, event_type: type, handler_type: HandlerType
    ):
        return self.get_subscribers(event_type).get(handler_type)

    def subscribe(self, event_type: type, handler: Callable, blocking: bool = False):
        handler_type = HandlerType.SYNC if blocking else HandlerType.ASYNC
        self.get_subscribers_by_handler_type(event_type, handler_type).append(handler)

    def publish(self, event: Any):
        def process_handler_finish(future):
            if future.cancelled():
                return

            exception = future.exception()
            if exception:
                raise exception

        event_type = type(event)

        for handler in self.get_subscribers_by_handler_type(
            event_type, HandlerType.ASYNC
        ):
            future = self._executor.submit(handler, event)
            future.add_done_callback(process_handler_finish)

        for handler in self.get_subscribers_by_handler_type(
            event_type, HandlerType.SYNC
        ):
            handler(event)

    def close(self):
        self._executor.shutdown(wait=True)
