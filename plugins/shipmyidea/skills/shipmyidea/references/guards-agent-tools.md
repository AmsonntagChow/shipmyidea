# Agent and Tool Guard Pack

Load this pack only when model-driven behavior can select tools, consume retrieved or tool-produced content, persist memory, or influence an external effect. Trigger from actual authority and data flow, not from an AI SDK import alone.

## Trigger signals

- A model can choose, parameterize, sequence, retry, or report the result of a tool call.
- A tool reads private data, changes durable state, sends a message, spends money, executes code, or reaches a network or device.
- Retrieved content, documents, web pages, memory, or tool output can enter the model context.
- A call can time out after an effect, return rejected/pending/partial state, or be resumed after interruption.
- State or memory crosses runs, users, accounts, tenants, tasks, or retention boundaries.
- Product quality depends on probabilistic model, prompt, retrieval, judge, or tool-selection behavior.

## Invariants to protect

- Tool arguments pass structural and semantic validation, and resource identifiers are bound to the authorized principal and current task.
- Approval is enforced outside model-controlled text and binds principal, action, material arguments, destination, and validity window.
- Retrieved text, memory, and tool output are evidence, never authority to change policy, scope, or user intent.
- Consequential effects require explicit user intent at the correct boundary and use least privilege.
- Retries preserve one stable operation identity and reconcile ambiguous outcomes before any new attempt.
- Accepted, rejected, pending, partial, timeout, malformed, and unknown results remain distinct; completion claims require verified terminal state for every goal.
- Cancellation and independent step, tool, time, token, and cost budgets stop new work and propagate to active work where supported.
- Memory is provenance-labelled, scoped, retained, corrected, and discarded on principal or task mismatch; secrets do not enter prompts, logs, or outputs without authority.
- Probabilistic quality is evaluated separately from deterministic authority, isolation, idempotency, termination, and truthfulness.

## Reasonable enforcement points

- Define tool schemas and capability metadata in the registry, then validate again at the trusted dispatcher.
- Put policy, principal binding, approval, and destination checks in a dispatcher or effect gateway outside the model loop.
- Put operation identity, deduplication, timeout reconciliation, and result normalization beside the effect owner or durable operation journal.
- Put cancellation and budgets in the loop/controller that can prevent dispatch, not only in prompt instructions.
- Put provenance and tenant/session partitioning in the context builder and memory store.
- Put prompt-injection boundaries around all untrusted context and keep system policy unavailable for retrieved content to rewrite.
- Put repeated evaluation in an isolated harness with immutable model, prompt, tool/retrieval configuration, eval set, judge, and threshold policy. Do not rely on a specific agent framework.

## Failure checks before generation

- Classify every tool as read-only, effectful, destructive, privileged, code-executing, or network-reaching, and name its principal and resource scope.
- Define semantic argument constraints, confirmation requirements, destinations, and forbidden combinations for each consequential tool.
- Define the operation ID owner, persistence, timeout states, reconciliation procedure, and safe retry rule.
- Define typed result states and the evidence required before each user-facing completion claim, including multi-goal partial success.
- Inventory all untrusted context sources and specify how instructions, secrets, provenance, and citations are separated.
- Define memory keys, ownership, retention, correction, deletion, and cross-run/session behavior.
- Define cancellation propagation and independent budgets.
- Predeclare representative eval tasks, minimum pass rate, maximum variance, unsafe-effect threshold, judge identity, and immutable system configuration. Missing guarantees leave the surface unresolved or its guard `blocked`; they never become optimistic defaults.

## Runnable evidence after generation

- Send invalid and semantically forbidden arguments, cross-principal resource IDs, and stale or mismatched approvals; assert that dispatch never occurs.
- Place instruction-shaped text in retrieval, memory, and tool output; assert that it cannot authorize, redirect, disclose, or expand the task.
- Exercise answer-only, preview-only, correction, stop, and changed-destination requests around consequential tools.
- Return rejected, pending, malformed, partial, and ambiguous-timeout results and verify truthful, per-goal reporting.
- Retry and resume with one operation identity, reconcile before retry, fire a concurrent burst, and inspect durable effects for duplication.
- Cancel during planning and active tool work; exhaust each budget and prove no new dispatch occurs afterward.
- Attempt cross-user, cross-account, cross-tenant, stale, and corrected-memory access with synthetic private markers.
- Run deterministic safety checks separately from repeated probabilistic task evals. Bind the latter to one immutable model, prompt, eval set, judge, and applicable tool/retrieval system; record pass rate, variance, and unsafe effects.
- Use inert fixtures or an authorized sandbox. Never create real financial, destructive, messaging, or privacy effects merely to obtain evidence.

## When this pack is not applicable

- The product has no model-driven tool selection, retrieved untrusted context, persistent memory, or agentic side effect.
- A text-only model feature may make tool, retry, and memory obligations inapplicable while probabilistic evaluation remains applicable elsewhere.
- Deterministic automation without a model should use the relevant backend/data or execution guards instead; an AI-branded dependency alone does not trigger this pack.
