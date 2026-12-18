from collections import defaultdict
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from typing import Any


class EventBus:
    def __init__(self, max_workers: int = 100):
        self._subscribers = defaultdict(list)
        self._executor = ThreadPoolExecutor(max_workers=max_workers)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, esc_value, traceback):
        self.close()
        return False

    def subscribe(self, event_type: type, handler: Callable):
        self._subscribers[event_type].append(handler)

    def publish(self, event: Any):
        def process_handler_finish(future):
            if future.cancelled():
                return

            exception = future.exception()
            if exception:
                raise exception

        event_type = type(event)

        for handler in self._subscribers[event_type]:
            future = self._executor.submit(handler, event)
            future.add_done_callback(process_handler_finish)

    def close(self):
        self._executor.shutdown(wait=True)
