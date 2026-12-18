from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .plan import Plan


class Step:
    def __init__(
        self,
        name: str,
        run: str,
        plan: Plan | None = None,
        env: dict | None = None,
        vars: dict | None = None,
        tags: list | str | None = None,
        skip_tags: list | str | None = None,
        after: list | None = None,
        when: list | None = None,
        *args,
        **kwargs,
    ):
        self.name = name
        self.run = run
        self.plan = plan
        self.vars = vars or {}
        self.env = env or {}
        self.tags = tags or []
        self.skip_tags = skip_tags or []
        self.after = after or []
        self.when = when or []

    def __str__(self):
        return f"<Step {self.name}>"

    def __repr__(self):
        return str(self)
