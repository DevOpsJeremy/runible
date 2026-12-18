from __future__ import annotations

import networkx as nx

from .errors import (
    RunibleCyclicalDependencyError,
    RunibleMissingPlanError,
    RunibleUnknownDependencyError,
)
from .run.plan import Plan
from .events.bus import EventBus
from .events.events import WorkflowStartEvent, WorkflowFinishEvent


class Graph(nx.DiGraph):
    def __init__(self, plan: Plan):
        super().__init__()
        self.plan = plan
        self.build()

    @classmethod
    def from_file(cls, file):
        return cls(Plan.from_file(file))

    def build(self):
        if self.plan is None:
            raise RunibleMissingPlanError

        for step in self.plan.steps:
            self.add_node(step.name, step=step)

        for step in self.plan.steps:
            for dependency in step.after:
                dep = next((d for d in self.plan.steps if d.name == dependency), None)
                if dep is None or dep.name not in self:
                    raise RunibleUnknownDependencyError(dependency, step)

                self.add_edge(dep.name, step.name)

        if not nx.is_directed_acyclic_graph(self):
            raise RunibleCyclicalDependencyError

class Workflow:
    def __init__(self, event_bus: EventBus):
        self.event_bus = event_bus

        self._HANDLERS = [
        ]

    def register_handlers(self):
        for handler in self._HANDLERS:
            self.event_bus.subscribe(*handler)

    def start(self):
        self.event_bus.publish(WorkflowStartEvent())

