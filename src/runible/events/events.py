from dataclasses import dataclass


@dataclass(frozen=True)
class BaseEvent:
    pass


class WorkflowStartEvent(BaseEvent):
    pass


class InterfaceStartEvent(BaseEvent):
    pass


class InterfaceEndEvent(BaseEvent):
    pass
