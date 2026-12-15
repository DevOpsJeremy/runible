from __future__ import annotations

import json
from importlib.resources import files

import jsonschema
import yaml

from .errors import RunibleConfigValidationError
from .utilities import as_list


class BaseConfig(dict):
    _SCHEMAS = files("runible.schemas")
    _SCHEMA = None

    def __init__(self, data: dict):
        self.validate(data)
        data = self.clean(data)

        super().__init__(data)

    def validate(self, data: dict) -> bool:
        if self._SCHEMA is None:
            return True

        schema_file = self._SCHEMAS.joinpath(self._SCHEMA)
        with schema_file.open("r") as f:
            schema = json.load(f)

        try:
            jsonschema.validate(instance=data, schema=schema)
            return True

        except jsonschema.exceptions.ValidationError as e:
            raise RunibleConfigValidationError(e) from e

        return False

    def clean(self, data: dict) -> dict:
        return data


class StepConfig(BaseConfig):
    def clean(self, data: dict) -> dict:
        step_data = data.copy()

        # Convert strings to list
        for key in ["when", "after"]:
            try:
                step_data[key] = as_list(data[key])
            except KeyError:
                pass

        return step_data


class PlanConfig(BaseConfig):
    _SCHEMA = "plan.schema.json"

    def __init__(self, file):
        data = self.load(file)
        super().__init__(data)

    def load(self, file):
        return yaml.safe_load(file)

    def clean(self, data: dict) -> dict:
        plan_data = data.copy()

        for step_name, step in data.get("steps", {}).items():
            plan_data["steps"][step_name] = StepConfig(step)

        return plan_data
