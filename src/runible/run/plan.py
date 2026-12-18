from __future__ import annotations

from pathlib import Path

from ..config import PlanConfig
from ..errors import RunibleMissingStepsError
from ..utilities import as_list
from .step import Step


class Plan:
    def __init__(
        self,
        steps: dict,
        env: dict | None = None,
        vars: dict | None = None,
        tags: list | str | None = None,
        skip_tags: list | str | None = None,
        interface: str = "default",
        context: Path | None = None,
        *args,
        **kwargs,
    ):
        self.vars = vars or {}
        self.env = env or {}
        self.tags = tags or []
        self.skip_tags = skip_tags or []
        self.context = context
        self.steps = self.get_steps(steps)

    @classmethod
    def from_file(cls, file):
        config = PlanConfig(file)
        return cls(**config)

    def get_steps(self, steps: dict) -> set:
        step_set = set()

        if not steps:
            raise RunibleMissingStepsError

        for name, step in steps.items():
            # Merge plan-level vars with step vars (step overrides plan vars)
            vars = self.vars | step.get("vars", {})

            # Merge plan-level env vars with step env vars (step overrides plan env vars)
            env = self.env | step.get("env", {})

            # Merge plan-level tags with step tags (plan tags are combined with step tags)
            tags = self.tags + as_list(step.get("tags", []))

            # Merge plan-level skip_tags with step skip_tags (plan skip_tags are combined with step skip_tags)
            skip_tags = self.skip_tags + as_list(step.get("skip_tags", []))

            step_copy = dict(step)
            step_copy["vars"] = vars
            step_copy["env"] = env
            step_copy["tags"] = tags
            step_copy["skip_tags"] = skip_tags
            step_set.add(
                Step(
                    name,
                    plan=self,
                    **step_copy
                )
            )

        return step_set
