from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed

import networkx as nx

from .errors import (
    RunibleCyclicalDependencyError,
    RunibleMissingPlanError,
    RunibleUnknownDependencyError,
)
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


