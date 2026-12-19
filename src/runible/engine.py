from __future__ import annotations

import networkx as nx
from importlib.metadata import entry_points
from dataclasses import dataclass

from .errors import (
    RunibleCyclicalDependencyError,
    RunibleMissingPlanError,
    RunibleUnknownDependencyError,
)
from .run.plan import Plan
from .events.bus import EventBus
from .events.events import BaseEvent, WorkflowStartEvent
from .interface import ENTRY_GROUP, Interface
from collections.abc import Callable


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
class WorkflowEventSequence:
    bus: EventBus
    handler: Callable
    start_event: BaseEvent
    end_event: BaseEvent
    trigger: Event | None = None

    def invoke(self):
        self.bus.publish(self.start_event)
        self.handler()
        self.bus.publish(self.end_event)

class Workflow:
    start_event: BaseEvent = WorkflowStartEvent

    def __init__(self, event_bus: EventBus):
        self.event_bus = event_bus

        self._HANDLERS = [
            # Example:
            # {
            #   "handler": node_handler,
            #   "start_event": NodeStartEvent,
            #   "end_event": NodeEndEvent,
            #   "trigger": OptionalTriggerEvent,
            # }
        ]

    def register_handler(self, event_sequence: WorkflowEventSequence):
        trigger = self.start_event
        if event_sequence.trigger:
            trigger = event_sequence.trigger

        self.event_bus.subscribe(trigger, event_sequence.handler)

    def register_handlers(self):
        for handler in self._HANDLERS:
            event_sequence = WorkflowEventSequence(
                self.event_bus,
                **handler
            )
            self.register_handler(event_sequence)

    def start(self):
        pass
