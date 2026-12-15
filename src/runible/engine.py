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


class Workflow:
    def __init__(self, graph: nx.DiGraph):
        self.graph = graph

    def run(
        self,
        fn,
        max_workers: int = 5,
        thread_pool_initializer=None,
        thread_pool_initargs=(),
        *args,
        **kwargs,
    ):
        remaining = {node: self.graph.in_degree(node) for node in self.graph.nodes}

        future_to_step = {}

        with ThreadPoolExecutor(
            max_workers=max_workers,
            initializer=thread_pool_initializer,
            initargs=thread_pool_initargs,
        ) as executor:
            for node in self.graph.nodes:
                if self.graph.in_degree(node) == 0:
                    node_data = self.graph.nodes[node]
                    f = executor.submit(fn, *args, **kwargs, **node_data)
                    future_to_step[f] = node

            while future_to_step:
                f = next(as_completed(future_to_step))
                completed_node = future_to_step.pop(f)
                f.result()

                for node in self.graph.successors(completed_node):
                    remaining[node] -= 1

                    if remaining[node] == 0:
                        node_data = self.graph.nodes[node]
                        f = executor.submit(fn, *args, **kwargs, **node_data)
                        future_to_step[f] = node
