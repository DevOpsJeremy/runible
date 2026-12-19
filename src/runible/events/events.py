from dataclasses import dataclass

@dataclass(frozen=True)
class BaseEvent:
    pass

@dataclass(frozen=True)
class WorkflowStartEvent:
    pass

@dataclass(frozen=True)
class WorkflowFinishEvent:
    pass

@dataclass(frozen=True)
class RunStartEvent:
    pass

@dataclass(frozen=True)
class RunFinishEvent:
    pass

@dataclass(frozen=True)
class InterfaceStartEvent:
    pass

@dataclass(frozen=True)
class InterfaceFinishEvent:
    pass
