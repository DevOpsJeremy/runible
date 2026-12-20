from __future__ import annotations

from typing import TYPE_CHECKING, Any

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


class RunibleInterfacePluginNotFoundError(RunibleError):
    def __init__(self, plugin_name: str, entry_group: str):
        msg = f"The '{plugin_name}' interface plugin was not found in entry-point group '{entry_group}'. Make sure the plugin is installed."
        super().__init__(msg)


class RunibleTooManyInterfacePlugins(RunibleError):
    def __init__(self, plugin_name: str, entry_group: str):
        msg = f"Multiple {entry_group} plugins named '{plugin_name}' were found; please uninstall the extra plugin(s)"
        super().__init__(msg)


class RunibleInterfacePluginLoadError(RunibleError):
    def __init__(self, plugin_name: str, entry_point: str):
        msg = f"Failed to load interface plugin '{plugin_name}' from '{entry_point}'"
        super().__init__(msg)
