import json
from importlib.resources import files

import jsonschema
import yaml

from .utilities import as_list
from .errors import RunibleConfigValidationError

SCHEMA_DIR = files("runible.schemas")
SCHEMA_FILE = SCHEMA_DIR.joinpath("plan.schema.json")
with SCHEMA_FILE.open("r") as f:
    SCHEMA = json.load(f)

class BaseConfig(dict):
    def __init__(self, data: dict):
        if not self.validate(data):
            raise
        data = self.clean(data)

        super().__init__(data)

    def validate(self, data: dict) -> bool:
        return True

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
    def __init__(self, file):
        data = self.load(file)
        super().__init__(data)

    def load(self, file):
        return yaml.safe_load(file)

    def validate(self, data: dict) -> bool:
        try:
            jsonschema.validate(instance=data, schema=SCHEMA)
            return True

        except jsonschema.exceptions.ValidationError as e:
            raise RunibleConfigValidationError(e) from e

        return False

    def clean(self, data: dict) -> dict:
        plan_data = data.copy()

        for step_name, step in data.get("steps", {}).items():
            plan_data["steps"][step_name] = StepConfig(step)

        return plan_data

