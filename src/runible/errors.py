import jsonschema
import click

class RunibleConfigValidationError(click.UsageError):
    def __init__(self, error: jsonschema.exceptions.ValidationError):
        path = error.json_path.removeprefix("$.")
        msg = f"{error.message} (at {path})" if path else error.message
        super().__init__(msg)

