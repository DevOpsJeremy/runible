from dataclasses import dataclass


@dataclass(frozen=True)
class BaseEvent:
    pass


class WorkflowStartEvent(BaseEvent):
    pass
