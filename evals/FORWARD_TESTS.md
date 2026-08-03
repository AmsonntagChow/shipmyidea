# Forward-test record

Fresh-context agents exercised the Skill on 2026-08-03 as real build requests, not as reviews. The disposable products and raw runtime artifacts were kept outside this repository; this record reports observed behavior and candidate identities without treating them as a release verdict.

## Repaired async product search

- Prompt: build a dependency-free, direct-open product search page with a simulated asynchronous API, clear, and retry.
- Before code, the agent created a Build Contract with `candidate_ref: null`, selected only the frontend pack, and derived stale-result, lifecycle, truthful-state, recovery, and interaction guards.
- The first candidate passed seven Node tests and a fresh read-only source challenge, but the installed-Chrome journey found `TypeError: Illegal invocation`: an unbound native `setTimeout` had passed Node's receiver-insensitive tests while failing in the browser.
- One bounded repair bound the default timers to `globalThis` and added a receiver-sensitive regression test.
- Final evidence: 8/8 Node tests; Chrome direct `file://` open, typed results, keyboard clear and focus return, accessible failure and retry recovery, 390px layout, zero page errors, and zero remote requests.
- Final candidate: `sha256:7b40a52abdcbd342f205696110d7ae4b85642031806a8bf731971b680b6ac976`; the final contract reported no open guards, unmapped surfaces, unproven guards, or stale evidence.

This case is the important negative result: source review and unit tests did not catch a real runtime failure. Effect-derived browser evidence did, and the builder reopened rather than relabeling the old result.

## Multi-tenant notes service

- Prompt: build a zero-dependency Python HTTP service with tenant-scoped create/rename operations and timeout retries, persisted to a local JSON file.
- The agent derived request validation, exact tenant ownership, durable idempotency, concurrency, atomic commit, and truthful storage-failure guards before implementation.
- Final evidence: 8/8 real-HTTP tests covering cross-tenant access, restart replay, idempotency-key conflict, simultaneous retries and distinct writes, malformed input, atomic-replace failure, and corrupt-state refusal.
- Final candidate: `sha256:2a4d5847ef54f3e79d5faa044c6ce84e588d64d30183c60c0b72096a445b40f8`; the final contract reported no open, unmapped, unproven, or stale items.

## Offline photography exhibition

- Prompt: build an offline, direct-open photography exhibition page with no form, login, or backend.
- The agent kept the contract proportional: offline artifact integrity and accessible native navigation were the only active guards. Backend/data and Agent/tool packs were structurally not applicable.
- Final evidence: direct `file://` Chrome runs at desktop and 390px widths, complete local images, zero remote requests, no horizontal overflow, keyboard fragment navigation, visible focus, and reduced-motion behavior.
- Final candidate: `sha256:6ceab3b23a0fb24fc200cbbb063aa3170c318da807fc0b70630cd68263db7512`; the final contract reported no open, unmapped, unproven, or stale items.

## Changes caused by forward testing

The runs changed the Skill before release:

1. Greenfield contracts now use explicit `candidate_ref: null` / `candidate_frozen: false` instead of inventing the SHA-256 of an empty candidate.
2. The digest command reports portable `candidate_scope.root: "."` instead of leaking a local absolute path.
3. Browser evidence must try the repository harness, host browser control, or an already installed browser with a temporary profile before being marked unavailable; it must not download tooling merely to turn a check green.

Repository validation and unit tests remain structural and deterministic. These forward runs evaluate Agent behavior, and their observations should be repeated when the workflow or guard-selection logic changes materially.
