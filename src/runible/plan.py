from pathlib import Path

from .config import PlanConfig


class Plan:
    def __init__(
        self,
        env: dict | None = None,
        vars: dict | None = None,
        tags: list | str | None = None,
        skip_tags: list | str | None = None,
        steps: dict | None = None,
        interface: str = "default",
        context: Path | None = None,
        *args,
        **kwargs,
    ):
        print(steps)

    @classmethod
    def from_file(cls, file):
        config = PlanConfig(file)
        return cls(**config)
