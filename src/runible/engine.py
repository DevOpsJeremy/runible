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
from .events.events import (
    BaseEvent,
    InterfaceEndEvent,
    InterfaceStartEvent,
    WorkflowStartEvent,
)
from .run.plan import Plan


class Graph(nx.DiGraph):
    def __init__(self, plan: Plan):
        super().__init__()
        self.build(plan)

    @classmethod
    def from_file(cls, file):
        plan = Plan.from_file(file)
        return cls(plan)

    def build(self, plan: Plan):
        if plan is None:
            raise RunibleMissingPlanError

        for step in plan.steps:
            self.add_node(step.name, step=step)

        for step in plan.steps:
            for dependency in step.after:
                dep = next((d for d in plan.steps if d.name == dependency), None)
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
    blocking: bool = False

    def invoke(self, *args, **kwargs):
        self.bus.publish(self.start_event)
        self.handler(*args, **kwargs)
        self.bus.publish(self.end_event)


class Workflow:
    def __init__(self, bus: EventBus, plan: Plan):
        self.start_event: BaseEvent = WorkflowStartEvent
        self.bus = bus
        self.plan = plan
        self.graph = Graph(self.plan)
        self.sequence: list[WorkflowActivity] = [
            # Example:
            # {
            #   "handler": node_handler,
            #   "start_event": NodeStartEvent(),
            #   "end_event": NodeEndEvent(),
            #   "trigger": TriggerEvent, # optional
            #   "blocking": True,        # optional
            # }
            {
                "handler": self.on_interface(),
                "start_event": InterfaceStartEvent(),
                "end_event": InterfaceEndEvent(),
                "trigger": WorkflowStartEvent,
            }
        ]
        self.register_handlers()

    def on_interface(self):
        return self.plan.interface.start

    def register_handler(self, event_sequence: WorkflowActivity):
        trigger = self.start_event
        if event_sequence.trigger:
            trigger = event_sequence.trigger

        self.bus.subscribe(
            event_type=trigger,
            handler=event_sequence.invoke,
            blocking=event_sequence.blocking,
        )

    def register_handlers(self):
        for handler in self.sequence:
            event_sequence = WorkflowActivity(self.bus, **handler)
            self.register_handler(event_sequence)

    def run(self):
        self.bus.publish(self.start_event())
