# runible

Runible is a simple command-line based Ansible workflow orchestrator. Define playbooks to run in a [directed acyclic graph (DAG)](https://en.wikipedia.org/wiki/Directed_acyclic_graph)-style workflow and run it right from your terminal.

## Installation

Install from [PyPi](https://pypi.org/project/runible/):

```bash
pip install runible
```

## Usage

### Create a plan

A **Plan** is defined in YAML with a sequence of **Steps**. For each step, specify a playbook to run:

`deploy_infra.yml`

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

Use the `after` keyword to define any steps that need to run first. In the example above, the `setup_local` step starts first and runs the `playbooks/setup.yml` playbook. The `configure_environment` step waits until `setup_local` is finished. The `teardown` step runs last.

```mermaid
flowchart LR
  setup_local--> configure_environment
  configure_environment--> teardown
```

### Run it

Once you have the Plan, run it with:

```bash
runible run deploy_infra.yml
```

### Running in parallel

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

The `test` and `staging` steps run in parallel, while `cleanup` waits until both steps complete before running the `cleanup_environment.yml` playbook.

```mermaid
flowchart LR
  test--> cleanup
  staging--> cleanup
```

See more examples [here](./examples).

## Documentation

Documentation can be found [here](https://DevOpsJeremy.com/runible).
