# Guard Selection

Select guards from observable effect surfaces, not from a giant technology checklist. A framework name, dependency, or keyword is only a clue; authority, state, side effects, timing, and autonomy determine which guards apply.

Use this reference with the [Build Contract](build-contract.md). Keep selection generation-time and lightweight. Do not import RateMyCode's ledger, roles, scoring, or release-decision machinery.

## Describe effect surfaces

For each promised journey, enumerate where the artifact can:

- act with or across a user's authority;
- read, disclose, transform, or retain private data;
- create or mutate durable or shared state;
- trigger an external, costly, public, or irreversible effect;
- retry, race, schedule, queue, subscribe, or outlive a request or UI lifetime;
- let a model retrieve content, use memory, choose an action, or invoke a tool; or
- coordinate reactive UI state where stale work or cleanup changes behavior.

Record each surface's operation, subject/resource, trust boundary, durability, reversibility, concurrency or retry behavior, and structural source. Split surfaces when their authority or lifecycle differs. Do not derive controls yet from an imagined implementation detail that is absent from the idea.

## Run two selection passes

### Pass 1: before planning code

1. Trace each critical journey through its expected effect surfaces.
2. Record any non-inferable product choice on the affected surface and a `blocked` guard; use the single consolidated clarification round from the Build Contract.
3. Route every surface to all applicable guard packs.
4. Derive the minimum guards needed to preserve the product promise. For each guard, define its invariant, enforcement point, failure check, and evidence locator before writing affected code.
5. Prefer a shared chokepoint over repeated call-site checks, but keep the invariant independent of the chosen implementation.

### Pass 2: after every generated batch

1. Inspect the batch and re-enumerate surfaces from structure: exported routes and handlers, schemas and migrations, query/write entry points, component and hook ASTs, effect registries, jobs, webhooks, tool registries, prompts, manifests, and configuration as applicable.
2. Reconcile the observed population with Pass 1. Do not limit the scan to changed lines or keyword matches.
3. Add pack bindings and derive guards for newly exposed surfaces before the next code that touches them.
4. Re-run affected local checks. Leave a surface unmapped, or its derived guard blocked, when applicability, population, or behavior evidence is missing; never turn missing information into success.
5. Before sealing, confirm that every current structural instance is covered, explicitly not applicable, removed from scope, or reported unresolved.

The second pass does not certify the candidate. It catches generation drift and updates the builder's local contract.

## Route packs on demand

Load only packs whose surfaces are present. A feature may require multiple packs.

| Effect surface | Load | Typical structural population |
| --- | --- | --- |
| Reactive UI lifecycles, async rendering, effects, subscriptions, timers, or stale client work | [Frontend guards](guards-frontend.md) | Component/hook AST, subscription and timer creation sites, client data-flow entry points |
| Server/API authority, durable/shared data, migrations, transactions, queues, webhooks, retries, or external mutations | [Backend and data guards](guards-backend-data.md) | Router/handler registry, schema and migration graph, repository/write entry points, job/webhook registry |
| Model/RAG behavior, agent loops, memory, tool selection or execution, delegated authority, or ambiguous tool outcomes | [Agent and tool guards](guards-agent-tools.md) | Tool/dispatcher registry, model invocation sites, memory/retrieval entry points, approval and effect adapters |

Do not load a pack merely because its framework is installed. Do not skip a pack because its framework name is absent. Route by behavior. When no pack covers a high-impact surface, leave it unmapped and block that surface or remove it from scope; do not invent a passing default.

## Prove population coverage

For every pack, keep one short generation-time selection row:

```yaml
pack: "guards-frontend | guards-backend-data | guards-agent-tools"
state: "applicable | not-applicable | unknown"
surface_ids: [S-001]
structural_sources: ["enumerable registry, schema, manifest, graph, or AST boundary"]
population_query: "how all relevant instances are enumerated"
population_count: 0
covered_instances:
  - instance: "stable structural locator"
    guard_ids: [G-001]
unresolved_instances: []
not_applicable_reason: null
```

Keep these three rows as a small sidecar, not as extra fields in the strict Build Contract JSON. After the post-batch pass, store the row set outside `candidate_scope` and reference it from one current-candidate `document` evidence item. That document preserves selection traceability but cannot by itself make a guard `locally-evidenced`. Fold each concrete result into the contract's `effect_surfaces`: use `guard_ids` for mapped surfaces and `not_applicable_reason` only for a proven exclusion. An empty mapping with a null reason is an unresolved surface, not an exemption.

Use a structural denominator whenever the application exposes one. Examples include all exported mutation handlers, all persistent write entry points, all effectful registered tools, or all hooks creating subscriptions. Text search may help discover a population but cannot define completeness when aliases, wrappers, generated code, or dynamic registration can hide instances.

For `applicable`, list the surface IDs and require `population_count` to equal the distinct `covered_instances` plus `unresolved_instances`; every covered instance must map to at least one guard. For `not-applicable`, require an empty relevant population and a falsifiable reason tied to inspected structure, such as "the route and tool registries contain no model invocation or tool dispatcher." Empty reasons, "not used," and zero keyword hits are insufficient. Use `unknown` when the population cannot be enumerated or the evidence is missing, and carry its instances into the contract as unresolved surfaces.

Recompute the row after every batch. A previous `not-applicable` decision expires when the artifact structure changes.

## Keep selection bounded

- Keep only the guards required by the named vertical milestone active; shrink the milestone when they cannot be handled coherently.
- Merge guards only when one invariant, chokepoint, and failure check genuinely cover the same population.
- Do not add a guard for every library, file, hypothetical future feature, or low-impact style preference.
- Do not weaken, defer, or mark a required guard not applicable merely to fit the budget. Report it unresolved or de-scope its effect.
- Stop selection after the required post-batch reconciliation; independent audit, release scoring, and ship/no-ship judgment belong to RateMyCode.
