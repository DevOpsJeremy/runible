# runible

Runible is a simple command-line Ansible workflow orchestrator. It allows you define playbooks to run in sequence or in parallel in a [directed acyclic graph](https://en.wikipedia.org/wiki/Directed_acyclic_graph)-style workflow.

Documentation can be found [here](https://DevOpsJeremy.com/runible).

## Installation

### PyPi

```bash
pip install runible
```

### Source

```bash
git clone https://github.com/DevOpsJeremy/runible
pip install ./runible

# Or: pip install git+https://github.com/DevOpsJeremy/runible
```

## Usage

A **Run** is defined in YAML with a sequence of **Steps**. For each step, specify a playbook to run:

```yaml
steps:
  setup_local:
    run: playbooks/setup.yml

  configure_environment:
    run: playbooks/configure.yml
    after: setup_local

  teardown:
    run: playbooks/destroy.yml
    after: configure_environment
```

Use the `after` keyword to define any steps that need to run first. In the example above, the `setup_local` job starts first and runs the `playbooks/setup.yml` playbook. The ` configure_environment` job waits until `setup_local` is finished. Finally, `teardown` runs once `configure_environment` completes.

Playbooks can also run in parallel:

```yml
steps:
  test:
    run: configure_test.yml
  staging:
    run: configure_staging.yml
  cleanup:
    run: cleanup_environment.yml
    after:
      - test
      - staging
```

The `test` and `staging` jobs run in parallel, while `cleanup` waits until both jobs complete before running the `cleanup_environment.yml` playbook.

See more examples [here](./examples).
