# Backend and Data Guard Pack

Load this pack only when the planned or generated product accepts server-side requests, reads or mutates durable data, or coordinates an external effect. Trigger from the reachable effect surface, not from the presence of an API or database library.

## Trigger signals

- A request accepts untrusted input or acts for an authenticated principal, role, tenant, or resource owner.
- A handler reads, creates, changes, deletes, exports, restores, or transfers durable records.
- A mutation may be retried, duplicated, resumed, or submitted concurrently.
- One business transition spans multiple records, stores, queues, or external systems.
- A schema or migration changes existing data, constraints, compatibility, or recovery behavior.
- A timeout, partial failure, or restart can leave the caller uncertain about the committed state.

## Invariants to protect

- Authentication establishes the principal; authorization and ownership are checked for the exact action and object on every protected path.
- Client-supplied account, tenant, role, price, status, or ownership fields never expand authority.
- Non-idempotent effects have a stable operation identity, durable deduplication state, and reconciliation before retry.
- Concurrent requests preserve uniqueness, balances, ordering, quotas, and other domain invariants through an enforceable guard.
- A transaction covers the complete consistency boundary, or partial outcomes are explicit, observable, and recoverable.
- Migrations preserve data and compatibility across the supported rollout window, with a tested backfill and recovery path.
- Responses and logs distinguish accepted, rejected, pending, rolled-back, and unknown outcomes; transport success is not business success.

## Reasonable enforcement points

- Parse and validate untrusted input at the request boundary; derive identity from the trusted session or credential boundary.
- Enforce authorization and ownership in a shared domain/service boundary that every entrypoint must traverse.
- Enforce uniqueness and concurrency invariants in the durable store, transaction, lock, compare-and-swap, or equivalent effect owner.
- Keep idempotency and reconciliation in a durable operation journal or effect gateway, not only in a process-local cache.
- Place transactions around domain transitions, not arbitrarily around individual queries.
- Put migration compatibility, backfill, rollback, restore, and observability in the deployment/recovery workflow. No specific framework or database is required.

## Failure checks before generation

- Inventory principals, roles, tenants, protected objects, actions, and ownership rules for every entrypoint.
- Inventory all durable and external effects, their operation identity, retry source, timeout semantics, and reconciliation API.
- Name each consistency group and the invariant that concurrent work must preserve.
- Decide what commits or compensates when a multi-step transition fails at every boundary.
- Define the migration sequence for old data and mixed old/new application versions, including rollback or forward recovery.
- Define backup, restore, replay, and operator-visible unknown-outcome handling where loss matters.
- Record missing provider guarantees or undecided business rules as unresolved surfaces or `blocked` guards; do not generate assumed guarantees.

## Runnable evidence after generation

- Exercise unauthenticated, wrong-role, cross-owner, and cross-tenant requests against the real authorization path.
- Send malformed, boundary, and adversarial input and assert both the response contract and unchanged durable state.
- Repeat the same mutation, retry after an ambiguous timeout with the same operation identity, and prove at most one effect.
- Fire a simultaneous burst at the same invariant and inspect durable state for duplicates, lost updates, and split state.
- Inject failure at each transaction or external-effect boundary and verify rollback, compensation, reconciliation, and truthful reporting.
- Apply the migration to representative old data, exercise mixed-version compatibility, then test rollback or documented forward recovery and restore.
- Bind evidence to the current candidate and inspect the durable before/after state. Unit mocks or schema validation alone do not prove authorization, concurrency, transaction, migration, or recovery behavior.

## When this pack is not applicable

- The product has no server-side request handling, durable data, queue, or external effect.
- A specific read-only public path has no identity, ownership, mutation, transaction, or migration obligation; validate that scope before marking it not applicable.
- Provider-managed behavior may move the enforcement point, but it does not make the obligation inapplicable unless the effect surface truly does not exist.
