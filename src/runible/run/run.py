from __future__ import annotations

from .step import Step


def invoke(step: Step):
    print(step.plan)
