from __future__ import annotations

from typing import Any, TYPE_CHECKING

import click
import jsonschema

if TYPE_CHECKING:
    from .run.step import Step


class RunibleError(click.UsageError):
    pass


class RunibleConfigValidationError(RunibleError):
    def __init__(self, error: jsonschema.exceptions.ValidationError):
        path = error.json_path.removeprefix("$.")
        msg = f"{error.message} (at {path})" if path else error.message
        super().__init__(msg)


class RunibleMissingStepsError(RunibleError):
    def __init__(self):
        super().__init__("No steps found")


class RunibleMissingPlanError(RunibleError):
    def __init__(self):
        super().__init__("No plan found")


class RunibleUnknownDependencyError(RunibleError):
    def __init__(self, dependency: str, step: Step):
        msg = f"The dependency '{dependency}' needed by {step.name} could not be found"
        super().__init__(msg)


class RunibleCyclicalDependencyError(RunibleError):
    def __init__(self):
        msg = "Graph contains one or more dependency cycles"
        super().__init__(msg)

class RunibleNotInitializedError(RunibleError):
    def __init__(self, object: Any):
        msg = f"The object '{object}' may not be initialized"
        super().__init__(msg)
