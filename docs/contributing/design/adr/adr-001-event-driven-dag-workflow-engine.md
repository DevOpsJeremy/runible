# ADR-001: Event-Driven DAG Workflow Execution Engine

- **Status:** Proposed
- **Date:** 2026-12-16
- **Decision owners:** TBD
- **Scope:** Python workflow execution tool

## Context

The tool must execute a directed acyclic graph (DAG) of work units, where nodes may run independently when their dependencies are satisfied.

The desired execution model is event-driven:

- Initial nodes are started by publishing start events.
- Node lifecycle events are dispatched to registered handlers.
- A node completion handler updates execution state, determines which dependent nodes are eligible, and publishes start events for them.
- Nodes may publish additional events while they are executing.
- Handlers processing those events may themselves publish further events.

The architecture should keep workflow orchestration separate from node implementation and event transport. It should also support concurrent node execution without allowing long-running nodes to block event dispatch.

## Decision

Adopt an event-driven DAG execution architecture with a central event bus, independently registered event handlers, a node execution subsystem, a dependency resolver, and an authoritative workflow execution state store.

The event bus transports and dispatches events. It does not contain DAG traversal or dependency-resolution logic. Event handlers coordinate the workflow by reacting to events, updating state through defined interfaces, and publishing subsequent events.

Node implementations receive a limited execution context or event-publishing interface. They can publish supported events without needing direct knowledge of the event bus implementation, workflow graph, or orchestration handlers.

## Architectural components

### 1. Workflow definition

Represents the static workflow structure:

- Node identifiers and node definitions.
- Directed dependency relationships.
- Node execution configuration.
- Any declared dependency or failure policies.

The workflow definition describes what can run and what each node depends on. It does not manage runtime execution.

### 2. Workflow engine

Coordinates the lifecycle of a workflow execution:

- Loads and validates the workflow definition.
- Creates a unique workflow execution context.
- Initializes runtime state for all nodes.
- Identifies initial nodes with no unmet dependencies.
- Publishes start events for eligible initial nodes.
- Determines when the workflow has reached a terminal state.

The engine initializes execution; subsequent progression is driven primarily by events and handlers.

### 3. Event bus

Provides the application's event transport and dispatch mechanism.

Responsibilities:

- Accept events from the workflow engine, handlers, and node execution contexts.
- Queue events for dispatch.
- Match events to registered subscribers or handlers.
- Dispatch events without embedding workflow-specific behavior.
- Support handlers publishing additional events.

The event bus should not determine which DAG nodes are ready, invoke node implementations directly, or act as the authoritative record of workflow state.

### 4. Event handlers

Handlers subscribe to specific event types and implement reactions to those events.

Initial handler responsibilities include:

| Handler | Trigger | Responsibility |
|---|---|---|
| Node start handler | `NodeStart` | Validate/claim the node execution and submit it to the executor. |
| Node success handler | `NodeSuccess` | Record successful completion and evaluate downstream dependencies. |
| Node failure handler | `NodeFailure` | Record failure and apply the configured failure policy. |
| Progress handler | `NodeProgress` | Process or publish progress information. |
| Logging handler | `NodeLog` | Route node-generated log information to the configured logging system. |

Handlers may publish additional events to the bus. A handler should not need to call another handler directly.

### 5. Node executor

Responsible for invoking node implementations and managing their execution.

Responsibilities:

- Receive an authorized node execution request.
- Invoke the corresponding node implementation.
- Provide the node with its execution context.
- Run long-running work independently of event dispatch.
- Publish a terminal lifecycle event when execution completes or fails.

The executor should not determine downstream DAG eligibility. That is the dependency resolver's responsibility.

The execution mechanism (async tasks, threads, processes, or an external worker system) is an implementation decision to be made separately based on node workload and isolation requirements.

### 6. Node execution context

A node receives a constrained runtime interface rather than direct access to internal orchestration components.

The context may expose:

- Workflow execution identifier.
- Current node identifier.
- Read-only workflow or execution metadata as appropriate.
- A method/interface for publishing supported events.
- A method/interface for reporting progress or results, if needed.
- Cancellation or cooperative shutdown information, if supported.

Node implementations should not need to know how events are queued or dispatched, how handlers are registered, or how the DAG is traversed.

### 7. Dependency resolver

Evaluates whether nodes are eligible to execute based on the workflow definition and current execution state.

Responsibilities:

- Identify direct downstream dependents of a completed node.
- Determine whether all required dependencies have reached acceptable states.
- Apply configured dependency and failure policies.
- Return nodes that have become eligible to run.

The resolver determines eligibility; it does not execute nodes or dispatch events itself. The calling handler publishes the resulting `NodeStart` events.

### 8. Execution state

Maintains the authoritative runtime state of a workflow execution.

It tracks, at minimum:

- Workflow execution status.
- Per-node execution status.
- Node results and failure information.
- Dependency completion information, where needed.
- Relevant timestamps and execution metadata.

The event queue is not the source of truth. Events communicate that something happened or should happen; execution state records what is currently known to be true.

For an initial implementation, this state may be held in memory. Persistence and recovery are separate design decisions and must be addressed before claiming resilience across process restarts.

## Event model

Use explicit, typed event definitions rather than relying on arbitrary event-name strings and unstructured dictionaries.

### Base event metadata

Events should share a common envelope containing fields such as:

| Field | Purpose |
|---|---|
| `event_id` | Unique identifier for the event. |
| `event_type` | Event type discriminator. |
| `workflow_id` | Workflow execution to which the event belongs. |
| `node_id` | Relevant originating or target node, when applicable. |
| `timestamp` | Event creation time. |
| `payload` | Event-specific data. |

Where events can be produced by one node for another node, distinguish the **originating node** from the **target node**. Do not overload a single `node_id` field with both meanings.

### Initial event categories

**Workflow lifecycle events**

- `WorkflowStarted`
- `WorkflowCompleted`
- `WorkflowFailed`
- `WorkflowCancelRequested`

**Node lifecycle events**

- `NodeStart`
- `NodeSuccess`
- `NodeFailure`

**Node runtime events**

- `NodeProgress`
- `NodeLog`
- `NodeCallback`

**Orchestration events**

- `NodeScheduleRequested`
- `NodeRetryRequested`

The initial implementation need not implement every event listed above. The categories establish a vocabulary for future extension.

### Event semantics

Define lifecycle event semantics precisely:

- `NodeStart` requests that a node be scheduled for execution; it does not itself mean execution has begun.
- The transition to `RUNNING` occurs only when the execution subsystem successfully claims the node.
- `NodeSuccess` and `NodeFailure` report terminal execution outcomes.
- Runtime events such as progress and logging do not imply a lifecycle transition.
- A node-generated callback event is not automatically permission to schedule arbitrary workflow work. Scheduling requests must be validated by the orchestration layer.

## Execution lifecycle

### 1. Workflow initialization

1. The workflow engine loads and validates the DAG.
2. It creates the workflow execution context and initializes all node states.
3. It identifies nodes with no unmet dependencies.
4. It publishes a `NodeStart` event for each eligible initial node.

### 2. Node start dispatch

1. The event bus dequeues a `NodeStart` event.
2. The start handler validates the workflow and node identifiers.
3. The handler checks that the node is eligible and can be claimed for execution.
4. The handler submits the node to the node executor.
5. The executor transitions the node to `RUNNING` as part of a controlled state transition and begins execution.

### 3. Node runtime events

1. The node executes through its provided execution context.
2. It publishes progress, logging, or domain-specific callback events as needed.
3. The event bus dispatches those events to their subscribers.
4. Handlers process them and may publish additional events.
5. Runtime events do not block the node from eventually reporting its terminal result.

### 4. Node completion

1. The executor observes the node's successful or failed outcome.
2. It publishes `NodeSuccess` or `NodeFailure`.
3. The event bus dispatches the terminal event to the appropriate handler.
4. The handler records the terminal state and result.
5. For successful completion, the handler invokes the dependency resolver.
6. The resolver evaluates affected downstream nodes against the current execution state.
7. The handler publishes `NodeStart` events for newly eligible nodes.
8. The cycle repeats until the workflow reaches a terminal state.

### 5. Workflow completion

The workflow engine or a dedicated workflow lifecycle handler determines that no further nodes can run and that all nodes have reached terminal states or otherwise satisfy the configured completion policy. It then records and publishes the appropriate workflow terminal event.

The exact meaning of workflow completion in the presence of skipped, blocked, cancelled, or failed nodes must be defined by the workflow failure policy.

## Interaction model

The intended communication pattern is:

- The workflow engine publishes initial events.
- The event bus dispatches events to subscribers.
- Handlers coordinate by publishing events, not by directly invoking other handlers.
- The node executor invokes node implementations.
- Node implementations publish events through their execution context.
- The dependency resolver reads the workflow definition and execution state, then reports eligibility.
- The execution state remains authoritative and is updated through controlled transitions.

This avoids coupling node implementations to the orchestration engine and prevents the event bus from becoming a workflow-specific controller.

## Concurrency and state management

### Non-blocking event dispatch

Event handlers should not synchronously execute long-running node work on the event-dispatching thread or task.

The event bus should enqueue events and dispatch them independently of node execution. A node that runs for an extended period must not prevent unrelated events from being processed.

### State transitions and duplicate scheduling

Node state transitions must be controlled and atomic from the perspective of concurrent handlers.

A conceptual state model is:

`PENDING → READY → RUNNING → SUCCEEDED`

Additional terminal or intermediate states may include:

- `FAILED`
- `SKIPPED`
- `CANCELLED`
- `BLOCKED`

A node must not be executed more than once merely because duplicate `NodeStart` events are received. The start handler or execution subsystem must claim a node through a guarded state transition before invoking it.

### Dependency evaluation

A downstream node may start only when its configured dependency conditions are satisfied.

For a simple all-dependencies-must-succeed policy, a node with dependencies B and C cannot start until both B and C have succeeded. Completion of only one dependency is insufficient.

More advanced policies (for example, run-on-failure, any-dependency, or explicit conditional dependencies) should be modeled explicitly rather than embedded as special cases in handlers.

## Error handling and failure policy

Failures must be represented as explicit execution outcomes and events.

The design must distinguish at least:

- A node implementation failing.
- A handler failing while processing an event.
- An event dispatch failure.
- A dependency-resolution failure.
- An infrastructure or worker failure.

The initial design should define how handler exceptions are surfaced and how failed event processing affects workflow state. It should not silently discard failures.

Retry behavior, retry limits, backoff, dead-letter handling, and workflow-wide failure policies are not fully specified by this ADR and require follow-up decisions.

## Consequences

### Benefits

- Node implementations are decoupled from workflow orchestration.
- Multiple independent nodes can execute concurrently when dependencies permit.
- Runtime callbacks and lifecycle events use the same event transport.
- New event handlers can be added without changing node implementations.
- DAG progression is driven by events rather than a monolithic execution loop.
- The event bus remains generic and reusable outside DAG orchestration.

### Costs and trade-offs

- Event-driven execution introduces more moving parts than a simple sequential DAG walker.
- Runtime state and event delivery must be coordinated carefully.
- Duplicate events and concurrent state transitions require explicit handling.
- Debugging requires correlation identifiers and visibility into event history.
- Asynchronous dispatch makes event ordering and handler failure semantics important design concerns.
- In-memory state alone does not provide restart recovery or durable execution.

## Alternatives considered

### Centralized DAG traversal loop

A single workflow executor walks the graph, waits for nodes, and starts newly eligible nodes.

**Advantages:** Simpler control flow, fewer event-delivery concerns, and straightforward debugging.

**Disadvantages:** Less naturally extensible for node-generated callbacks and independently subscribed event handlers. Event handling may become coupled to the central execution loop.

### Direct handler-to-handler invocation

A completion handler directly invokes the start handler for downstream nodes.

**Advantages:** Simple to implement and avoids an event queue for orchestration transitions.

**Disadvantages:** Couples handlers, can create nested call chains, and makes it harder to introduce independent subscribers or consistently manage asynchronous work.

### Event-driven orchestration with a generic event bus (selected)

Handlers publish events to a queue; subscribers process them independently. Workflow-specific decisions remain in orchestration handlers and the dependency resolver.

**Advantages:** Decoupled components, extensible event handling, and a consistent mechanism for both lifecycle and runtime events.

**Disadvantages:** Requires deliberate design for concurrency, state consistency, event failures, and observability.

## Implementation guidance

The first implementation should prioritize a small, understandable in-process architecture:

1. Define the workflow and node interfaces.
2. Define typed event models and common event metadata.
3. Implement an in-process queued event bus with explicit handler registration.
4. Implement execution state and guarded node state transitions.
5. Implement the dependency resolver.
6. Implement start, success, and failure handlers.
7. Implement a node executor that does not block event dispatch.
8. Provide nodes with a constrained event-publishing execution context.
9. Add logging and correlation identifiers across workflow, node, and event lifecycles.
10. Add tests for parallel branches, join dependencies, duplicate start events, node failures, and events published during node execution.

Keep the event bus interface independent of its initial in-process implementation so a different transport can be introduced later if necessary. Do not introduce a distributed broker, durable queue, or multi-process worker architecture until the requirements justify that complexity.

## Open questions

The following decisions remain open and should be addressed before or during implementation:

1. **Execution model:** Should node implementations run as asyncio tasks, threads, processes, or a configurable combination?
2. **Event delivery guarantees:** Is in-memory best-effort delivery sufficient, or are durable delivery and replay required?
3. **Ordering:** Which ordering guarantees are required for events from the same node or workflow?
4. **Handler concurrency:** Can multiple handlers process events concurrently, and can the same handler process multiple events concurrently?
5. **Failure policy:** What happens to downstream nodes when a dependency fails?
6. **Conditional edges:** Are dependencies strictly success-based, or can edges express conditions and alternate outcomes?
7. **Retries:** Which failures are retryable, and how are retries represented in state and events?
8. **Cancellation:** How does workflow cancellation propagate to running nodes?
9. **Results and artifacts:** How are node outputs stored and made available to dependent nodes?
10. **Persistence and recovery:** Must an execution survive process termination and resume after restart?
11. **Backpressure:** What happens if nodes publish events faster than handlers can process them?
12. **Extensibility and trust:** Can third-party node implementations publish arbitrary event types, or only registered/approved event types?

## Summary

Adopt an event-driven DAG execution engine in which a generic event bus transports typed events, independent handlers coordinate workflow progression, a dependency resolver determines which nodes are eligible, a node executor runs work independently of event dispatch, and a separate execution state model remains authoritative.

The central architectural boundary is that **the event bus transports events; orchestration handlers make workflow decisions; the executor runs nodes; and execution state records what has happened.**
