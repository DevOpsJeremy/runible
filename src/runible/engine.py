from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import networkx as nx

from .errors import (
    RunibleCyclicalDependencyError,
    RunibleMissingPlanError,
    RunibleUnknownDependencyError,
)
from .events.bus import EventBus
from .events.events import BaseEvent, WorkflowStartEvent
from .run.plan import Plan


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


@dataclass(frozen=True)
class WorkflowActivity:
    bus: EventBus
    handler: Callable
    start_event: BaseEvent
    end_event: BaseEvent
    trigger: BaseEvent | None = None

    def invoke(self, *args, **kwargs):
        self.bus.publish(self.start_event)
        self.handler(*args, **kwargs)
        self.bus.publish(self.end_event)


WORKFLOW_SEQUENCE: list[WorkflowActivity] = [
    # Example:
    # {
    #   "handler": node_handler,
    #   "start_event": NodeStartEvent,
    #   "end_event": NodeEndEvent,
    #   "trigger": OptionalTriggerEvent,
    # }
]


class Workflow:
    def __init__(self, bus: EventBus):
        self.start_event: BaseEvent = WorkflowStartEvent
        self.bus = bus
        self.register_handlers(WORKFLOW_SEQUENCE)

    def register_handler(self, event_sequence: WorkflowActivity):
        trigger = self.start_event
        if event_sequence.trigger:
            trigger = event_sequence.trigger

        self.bus.subscribe(trigger, event_sequence.invoke)

    def register_handlers(self, sequence: list):
        for handler in sequence:
            event_sequence = WorkflowActivity(self.bus, **handler)
            self.register_handler(event_sequence)

    def run(self):
        self.bus.publish(self.start_event())
