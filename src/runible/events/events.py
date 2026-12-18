from dataclasses import dataclass
from ..run.step import Step

@dataclass(frozen=True)
class WorkflowStartEvent:
    pass

@dataclass(frozen=True)
class WorkflowFinishEvent:
    pass
