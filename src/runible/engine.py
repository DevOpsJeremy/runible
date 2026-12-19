from __future__ import annotations

import networkx as nx
from importlib.metadata import entry_points

from .errors import (
    RunibleCyclicalDependencyError,
    RunibleMissingPlanError,
    RunibleUnknownDependencyError,
)
from .run.plan import Plan
from .events.bus import EventBus
from .events.events import WorkflowStartEvent, WorkflowFinishEvent
from .interface import ENTRY_GROUP, Interface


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

    def get_interface(self, name: str):
        eps = entry_points()
        if hasattr(eps, "select"):
            interface_plugins = [
                i for i in eps.select(group=ENTRY_GROUP) if isinstance(i, Interface) and i.name == name
            ]
        else:
            interface_plugins = [
                i for i in eps.get(ENTRY_GROUP, []) if isinstance(i, Interface) and i.name == name
            ]
        if len(interface_plugins) == 0:
            raise click.UsageError(
                f"The '{name}' interface plugin was not found in entry-point group '{ENTRY_GROUP}'. "
                "Make sure the plugin is installed so entry points are registered."
            )

        interface_plugin = interface_plugins[0]

        if len(interface_plugins) > 1:
            preferred_plugins = [
                i
                for i in interface_plugins
                if getattr(i, "dist", None) is not None and i.dist.name == __package__
            ]
            if preferred_plugins:
                interface_plugin = preferred_plugins[0]
            else:
                raise click.UsageError(
                    f"Multiple {ENTRY_GROUP} plugins named '{name}' were found; please uninstall the extra plugin(s)"
                )
        try:
            return interface_plugin.load()
        except Exception as e:
            raise click.UsageError(
                f"Failed to load interface plugin '{name}' from '{getattr(interface_plugin, 'value', '<unknown>')}'"
            ) from e

