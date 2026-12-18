---
title: ADR-001: Event-Driven DAG Workflow Execution Engine for Runible
---

- **Status:** Proposed
- **Date:** 2026-12-16
- **Decision owners:** TBD
- **Scope:** Runible—a Python task orchestration and execution tool

## Context

Runible must orchestrate and execute a directed acyclic graph (DAG) of tasks, where individual tasks may execute independently as their dependencies are satisfied.

Runible's desired execution model is event-driven:

- Initial tasks (those with no unmet dependencies) are started by publishing start events.
- Task lifecycle events are dispatched to registered event handlers.
- A task completion handler updates the execution state, determines which dependent tasks are now eligible, and publishes start events for them.
- Tasks may publish additional events during execution (progress updates, callbacks, etc.).
- Handlers processing those events may themselves publish further events.

The architecture should decouple task orchestration from task implementation and event transport. It should also permit concurrent task execution without allowing long-running tasks to block event dispatch or the scheduling of downstream tasks.

## Decision

Adopt an event-driven DAG execution architecture for Runible with these core components:

- A central event bus that transports events and dispatches them to handlers.
- Independently registered event handlers that coordinate task orchestration.
- A task execution subsystem that invokes task implementations.
- A dependency resolver that determines which tasks are eligible to run.
- An authoritative execution state store that records what has happened.

The event bus transports and dispatches events without embedding DAG traversal, task dependency logic, or orchestration-specific behavior. Handlers react to events, update state through defined interfaces, and publish subsequent events to drive the workflow forward.

Task implementations receive a constrained execution context or event-publishing interface. They can publish appropriate events without needing knowledge of the event bus implementation, DAG structure, or how Runible orchestrates the overall workflow.

## Architectural components for Runible

### 1. Task definition

Represents the static structure of a Runible task graph:

- Task identifiers and task definitions (e.g., command, script, module invocation).
- Directed dependency relationships between tasks.
- Task execution configuration (timeout, retry policy, resource requirements, etc.).
- Declared dependency and failure policies.

The task definition describes what can run, what each task depends on, and how tasks should behave. It does not manage runtime execution state.

### 2. Workflow engine

Coordinates the lifecycle of a Runible task graph execution:

- Loads and validates the task definition (DAG).
- Creates a unique execution context for the entire task graph.
- Initializes runtime state for all tasks.
- Identifies root tasks (those with no unmet dependencies).
- Publishes start events for eligible root tasks.
- Determines when the execution has reached a terminal state (success, failure, or cancellation).

The engine initializes execution; subsequent progression is driven primarily by events and handlers.

### 3. Event bus

Provides Runible's event transport and dispatch mechanism.

Responsibilities:

- Accept events from the workflow engine, handlers, and task execution contexts.
- Queue events for dispatch.
- Match events to registered subscribers or handlers.
- Dispatch events without embedding task-orchestration or Runible-specific business logic.
- Support handlers publishing additional events.

The event bus should not determine which tasks are ready, invoke task implementations directly, or act as the authoritative record of execution state.

### 4. Event handlers

Handlers subscribe to specific event types and implement reactions to those events.

Initial handler responsibilities for Runible include:

| Handler | Trigger | Responsibility |
| --- | --- | --- |
| Task start handler | `TaskStart` | Validate/claim the task execution and submit it to the executor. |
| Task success handler | `TaskSuccess` | Record successful completion and evaluate downstream task dependencies. |
| Task failure handler | `TaskFailure` | Record failure and apply the configured failure policy. |
| Progress handler | `TaskProgress` | Process or publish task progress information. |
| Logging handler | `TaskLog` | Route task-generated log information to Runible's logging system. |

Handlers may publish additional events to the bus. A handler should not need to call another handler directly.

### 5. Task executor

Responsible for invoking task implementations and managing their execution.

Responsibilities:

- Receive an authorized task execution request.
- Invoke the corresponding task implementation.
- Provide the task with its execution context.
- Run long-running work independently of event dispatch.
- Publish a terminal lifecycle event when execution completes or fails.

The executor should not determine downstream task eligibility. That is the dependency resolver's responsibility.

The execution mechanism (async tasks, threads, processes, or an external worker system) is an implementation decision to be made separately based on task workload and isolation requirements.

### 6. Task execution context

A task receives a constrained runtime interface rather than direct access to internal Runible orchestration components.

The context may expose:

- Execution identifier for the task graph run.
- Current task identifier.
- Read-only task graph or execution metadata as appropriate.
- A method/interface for publishing supported events.
- A method/interface for reporting progress or results, if needed.
- Cancellation or cooperative shutdown information, if supported.

Task implementations should not need to know how events are queued or dispatched, how handlers are registered, or how the DAG is traversed.

### 7. Dependency resolver

Evaluates whether tasks are eligible to execute based on the task definition and current execution state.

Responsibilities:

- Identify direct downstream dependents of a completed task.
- Determine whether all required dependencies have reached acceptable states.
- Apply configured dependency and failure policies.
- Return tasks that have become eligible to run.

The resolver determines eligibility; it does not execute tasks or dispatch events itself. The calling handler publishes the resulting `TaskStart` events.

### 8. Execution state

Maintains the authoritative runtime state of a task graph execution.

It tracks, at minimum:

- Workflow/execution status.
- Per-task execution status.
- Task results and failure information.
- Dependency completion information, where needed.
- Relevant timestamps and execution metadata.

The event queue is not the source of truth. Events communicate that something happened or should happen; execution state records what is currently known to be true.

For an initial implementation, this state may be held in memory. Persistence and recovery are separate design decisions and must be addressed before claiming resilience across process restarts.

## Event model for Runible

Use explicit, typed event definitions rather than relying on arbitrary event-name strings and unstructured dictionaries.

### Base event metadata

Events should share a common envelope containing fields such as:

| Field | Purpose |
| --- | --- |
| `event_id` | Unique identifier for the event. |
| `event_type` | Event type discriminator. |
| `execution_id` | The task graph execution to which the event belongs. |
| `task_id` | Relevant originating or target task, when applicable. |
| `timestamp` | Event creation time. |
| `payload` | Event-specific data. |

Where events can be produced by one task for another task, distinguish the **originating task** from the **target task**. Do not overload a single `task_id` field with both meanings.

### Initial event categories for Runible

#### Execution lifecycle events

- `ExecutionStarted`
- `ExecutionCompleted`
- `ExecutionFailed`
- `ExecutionCancelRequested`

#### Task lifecycle events

- `TaskStart`
- `TaskSuccess`
- `TaskFailure`

#### Task runtime events

- `TaskProgress`
- `TaskLog`
- `TaskCallback`

#### Orchestration events

- `TaskScheduleRequested`
- `TaskRetryRequested`

The initial implementation need not implement every event listed above. The categories establish a vocabulary for future extension.

### Event semantics for Runible task execution

Define lifecycle event semantics precisely:

- `TaskStart` requests that a task be scheduled for execution; it does not itself mean execution has begun.
- The transition to `RUNNING` occurs only when the execution subsystem successfully claims the task.
- `TaskSuccess` and `TaskFailure` report terminal execution outcomes.
- Runtime events such as progress and logging do not imply a lifecycle transition.
- A task-generated callback event is not automatically permission to schedule arbitrary downstream tasks. Scheduling requests must be validated by Runible's orchestration layer.

## Execution lifecycle for Runible

### 1. Workflow initialization

1. The Runible workflow engine loads and validates the task DAG.
2. It creates the execution context and initializes all task states.
3. It identifies root tasks with no unmet dependencies.
4. It publishes a `TaskStart` event for each eligible root task.

### 2. Task start dispatch

1. The event bus dequeues a `TaskStart` event.
2. The start handler validates the execution and task identifiers.
3. The handler checks that the task is eligible and can be claimed for execution.
4. The handler submits the task to the task executor.
5. The executor transitions the task to `RUNNING` as part of a controlled state transition and begins execution.

### 3. Task runtime events

1. The task executes through its provided execution context.
2. It publishes progress, logging, or domain-specific callback events as needed.
3. The event bus dispatches those events to their subscribers.
4. Handlers process them and may publish additional events.
5. Runtime events do not block the task from eventually reporting its terminal result.

### 4. Task completion

1. The executor observes the task's successful or failed outcome.
2. It publishes `TaskSuccess` or `TaskFailure`.
3. The event bus dispatches the terminal event to the appropriate handler.
4. The handler records the terminal state and result.
5. For successful completion, the handler invokes the dependency resolver.
6. The resolver evaluates affected downstream tasks against the current execution state.
7. The handler publishes `TaskStart` events for newly eligible tasks.
8. The cycle repeats until the execution reaches a terminal state.

### 5. Workflow completion

The workflow engine or a dedicated execution lifecycle handler determines that no further tasks can run and that all tasks have reached terminal states or otherwise satisfy the configured completion policy. It then records and publishes the appropriate execution terminal event.

The exact meaning of execution completion in the presence of skipped, blocked, cancelled, or failed tasks must be defined by the execution failure policy.

## Interaction model for Runible

The intended communication pattern is:

- The Runible workflow engine publishes initial events.
- The event bus dispatches events to subscribers.
- Handlers coordinate by publishing events, not by directly invoking other handlers.
- The task executor invokes task implementations.
- Task implementations publish events through their execution context.
- The dependency resolver reads the task definition and execution state, then reports eligibility.
- The execution state remains authoritative and is updated through controlled transitions.

This avoids coupling task implementations to Runible's orchestration engine and prevents the event bus from becoming a workflow-specific controller.

## Concurrency and state management in Runible

### Non-blocking event dispatch

Event handlers should not synchronously execute long-running task work on the event-dispatching thread or task.

The event bus should enqueue events and dispatch them independently of task execution. A task that runs for an extended period must not prevent unrelated events from being processed or the scheduling of other tasks.

### State transitions and duplicate scheduling

Task state transitions must be controlled and atomic from the perspective of concurrent handlers.

A conceptual state model is:

`PENDING → READY → RUNNING → SUCCEEDED`

Additional terminal or intermediate states may include:

- `FAILED`
- `SKIPPED`
- `CANCELLED`
- `BLOCKED`

A task must not be executed more than once merely because duplicate `TaskStart` events are received. The start handler or execution subsystem must claim a task through a guarded state transition before invoking it.

### Dependency evaluation

A downstream task may start only when its configured dependency conditions are satisfied.

For a simple all-dependencies-must-succeed policy, a task with dependencies B and C cannot start until both B and C have succeeded. Completion of only one dependency is insufficient.

More advanced policies (for example, run-on-failure, any-dependency, or explicit conditional dependencies) should be modeled explicitly rather than embedded as special cases in handlers.

## Error handling and failure policy in Runible

Failures must be represented as explicit execution outcomes and events.

The design must distinguish at least:

- A task implementation failing.
- A handler failing while processing an event.
- An event dispatch failure.
- A dependency-resolution failure.
- An infrastructure or worker failure.

The initial design should define how handler exceptions are surfaced and how failed event processing affects task execution state. It should not silently discard failures.

Retry behavior, retry limits, backoff, dead-letter handling, and execution-wide failure policies are not fully specified by this ADR and require follow-up decisions.

## Consequences of Runible's event-driven DAG approach

### Benefits

- Task implementations are decoupled from Runible's orchestration engine.
- Multiple independent tasks can execute concurrently when dependencies permit.
- Runtime callbacks and lifecycle events use the same event transport.
- New event handlers can be added without changing task implementations.
- DAG progression is driven by events rather than a monolithic execution loop.
- The event bus remains generic and reusable outside task orchestration.

### Costs and trade-offs

- Event-driven execution introduces more moving parts than a simple sequential DAG walker.
- Runtime state and event delivery must be coordinated carefully.
- Duplicate events and concurrent state transitions require explicit handling.
- Debugging requires correlation identifiers and visibility into event history.
- Asynchronous dispatch makes event ordering and handler failure semantics important design concerns.
- In-memory state alone does not provide restart recovery or durable execution.

## Alternatives considered

### Centralized DAG traversal loop

A single Runible executor walks the task graph, waits for tasks, and starts newly eligible tasks.

**Advantages:** Simpler control flow, fewer event-delivery concerns, and straightforward debugging.

**Disadvantages:** Less naturally extensible for task-generated callbacks and independently subscribed event handlers. Event handling may become coupled to the central execution loop.

### Direct handler-to-handler invocation

A completion handler directly invokes the start handler for downstream tasks.

**Advantages:** Simple to implement and avoids an event queue for orchestration transitions.

**Disadvantages:** Couples handlers, can create nested call chains, and makes it harder to introduce independent subscribers or consistently manage asynchronous work.

### Event-driven orchestration with a generic event bus (selected)

Handlers publish events to a queue; subscribers process them independently. Runible's orchestration-specific decisions remain in handlers and the dependency resolver.

**Advantages:** Decoupled components, extensible event handling, and a consistent mechanism for both lifecycle and runtime events.

**Disadvantages:** Requires deliberate design for concurrency, state consistency, event failures, and observability.

## Implementation guidance for Runible

The first implementation should prioritize a small, understandable in-process architecture:

1. Define the task definition and task interfaces.
2. Define typed event models and common event metadata.
3. Implement an in-process queued event bus with explicit handler registration.
4. Implement execution state and guarded task state transitions.
5. Implement the dependency resolver.
6. Implement start, success, and failure handlers.
7. Implement a task executor that does not block event dispatch.
8. Provide tasks with a constrained event-publishing execution context.
9. Add logging and correlation identifiers across execution, task, and event lifecycles.
10. Add tests for parallel task branches, join dependencies, duplicate start events, task failures, and events published during task execution.

Keep the event bus interface independent of its initial in-process implementation so a different transport can be introduced later if necessary. Do not introduce a distributed broker, durable queue, or multi-process worker architecture until the requirements justify that complexity.

## Open questions for Runible

The following decisions remain open and should be addressed before or during implementation:

1. **Execution model:** Should task implementations run as asyncio tasks, threads, processes, or a configurable combination?
2. **Event delivery guarantees:** Is in-memory best-effort delivery sufficient, or are durable delivery and replay required?
3. **Ordering:** Which ordering guarantees are required for events from the same task or execution?
4. **Handler concurrency:** Can multiple handlers process events concurrently, and can the same handler process multiple events concurrently?
5. **Failure policy:** What happens to downstream tasks when a dependency fails?
6. **Conditional edges:** Are dependencies strictly success-based, or can edges express conditions and alternate outcomes?
7. **Retries:** Which failures are retryable, and how are retries represented in state and events?
8. **Cancellation:** How does execution cancellation propagate to running tasks?
9. **Results and artifacts:** How are task outputs stored and made available to dependent tasks?
10. **Persistence and recovery:** Must an execution survive process termination and resume after restart?
11. **Backpressure:** What happens if tasks publish events faster than handlers can process them?
12. **Extensibility and trust:** Can third-party task implementations publish arbitrary event types, or only registered/approved event types?

## Summary for Runible

Adopt an event-driven DAG execution engine in which a generic event bus transports typed events, independent handlers coordinate task execution and progression, a dependency resolver determines which tasks are eligible, a task executor runs work independently of event dispatch, and a separate execution state model remains authoritative.

The central architectural boundary for Runible is that **the event bus transports events; orchestration handlers make task scheduling decisions; the executor runs tasks; and execution state records what has happened.**
