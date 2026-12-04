from .plan import Plan


class Step:
    def __init__(
        self,
        name: str,
        run: str,
        plan: Plan,
        env: dict | None = None,
        vars: dict | None = None,
        tags: list | str | None = None,
        skip_tags: list | str | None = None,
        after: list | None = None,
        when: list | None = None,
        *args,
        **kwargs,
    ):
        pass
