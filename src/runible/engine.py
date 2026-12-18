from __future__ import annotations

import click
import networkx as nx


class Plan:
    def __init__(self):
        self.steps = []

    @classmethod
    def from_file(cls, file):
        return file


class Graph(nx.DiGraph):
    def __init__(self, config: Plan = None):
        super().__init__()
        self.config = config

    @classmethod
    def from_file(cls, file):
        graph = cls(Plan.from_file(file))
        graph.build()
        return graph

    def build(self):
        if self.config is None or not self.config.steps:
            raise click.UsageError("No steps found in configuration")

        for step in self.config.steps:
            self.add_node(step.name, step=step)

        for step in self.config.steps:
            for dependency in step.after:
                dep = next((d for d in self.config.steps if d.name == dependency), None)
                if dep is None or dep.name not in self:
                    raise ValueError(
                        f"Unknown step '{dep.name}' referenced by '{step.name}'"
                    )

                self.add_edge(dep.name, step.name)

        if not nx.is_directed_acyclic_graph(self):
            raise ValueError("Graph contains one or more dependency cycles")

class Workflow:
    pass
