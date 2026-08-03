# Build Contract

Use this contract while turning an idea into a candidate artifact. Keep it small, generation-time, and tied to the current work. It is not an audit ledger, role model, scorecard, or release verdict.

## Contents

- [Operating boundary](#operating-boundary)
- [Ask once, infer the rest](#ask-once-infer-the-rest)
- [Minimal record](#minimal-record)
- [Generation loop](#generation-loop)
- [Candidate identity and evidence freshness](#candidate-identity-and-evidence-freshness)
- [Independent handoff](#independent-handoff)

## Operating boundary

- Derive a guard before writing the code whose effect it controls.
- Let the builder advance a guard only through `derived`, `implemented`, and `locally-evidenced`. It may record `blocked` as a non-success state with a concrete reason; `blocked` is not progress beyond the builder's ceiling.
- Treat `locally-evidenced` as a builder claim backed by fresh raw evidence, never as `PASS`, `fixed`, `safe`, or `ready to ship`.
- Seal an immutable candidate and hand it to an independent auditor for release judgment. RateMyCode remains the auditor; do not reproduce its ledger, roles, scores, gates, or verdict logic here.
- Treat implementation and safe local checks as the builder's authority boundary. The contract does not authorize deployment or a live charge, message, deletion, publication, credential change, or other consequential external effect; use a fake, sandbox, or inert adapter unless the user gives distinct execution authorization naming the exact action, target, and environment. Never infer that authorization from the idea, acceptance criteria, product-policy answers, or the clarification round.
- Keep the contract and evidence free of credentials, tokens, raw private content, and unnecessary personal data. Record redacted structural facts and locators sufficient to reproduce a check without turning the ledger into a secret store.
- Record uncertainty rather than turning an assumption into a safety claim.

## Ask once, infer the rest

Use one consolidated clarification round before implementation. Ask only about product choices that cannot be inferred safely and would materially change the promise, scope, acceptance behavior, authority, privacy, money movement, irreversible effects, or public exposure. Group those choices into one short request and offer concrete options where useful.

Infer ordinary technical choices. Record consequential inferences under `assumptions`; record exclusions under `non_goals`. Do not reopen clarification because implementation is inconvenient. If an unanswered choice would authorize a high-impact or irreversible behavior, describe it on the affected surface, attach a `blocked` guard with the unanswered choice as its reason, and omit or disable that behavior. For a reversible low-impact choice, proceed with the safest narrow assumption and disclose it.

Do not ask whether routine protection should exist. Derive input validation, cleanup, authorization enforcement, ownership checks, idempotency, bounded retries, and similar guards when their effect surface requires them. Ask for the product policy the guard must enforce—for example, who may approve a charge—not for permission to implement the guard.

## Minimal record

Maintain one compact Build Contract alongside the work:

```json
{
  "schema_version": 1,
  "contract_id": "shipmyidea/example-001",
  "intent": "observable product promise",
  "critical_journeys": ["critical user outcome"],
  "assumptions": ["narrow, testable inference"],
  "non_goals": ["explicitly excluded behavior"],
  "effect_surfaces": [
    {
      "id": "S-001",
      "description": "Operation: ...; subject: ...; trust boundary: ...; durability: ...; reversibility: ...; concurrency/retry: ...; structural source: ...",
      "guard_ids": ["G-001"],
      "not_applicable_reason": null
    }
  ],
  "guards": [
    {
      "id": "G-001",
      "source": "promise, assumption, threat, or selected guard-pack rule",
      "invariant": "condition that must remain true",
      "enforcement_point": "single preferred control point",
      "failure_check": "how to make a violation observable",
      "status": "derived",
      "evidence_ids": [],
      "blocked_reason": null
    }
  ],
  "candidate_ref": null,
  "candidate_scope": {
    "root": ".",
    "included": ["src/**", "tests/**", "package-lock.json"],
    "excluded": [".shipmyidea/**", "evidence/**", "build-output/**"]
  },
  "evidence": []
}
```

Keep this exact machine contract compatible with `scripts/build_contract.py`; it rejects unknown fields. Put every surface's operation, subject, trust boundary, durability, reversibility, concurrency/retry behavior, and structural source in its `description`. Use `not_applicable_reason` only when the surface maps to no guard, and make the reason structural and falsifiable. During generation, an empty `guard_ids` with a null reason is an unresolved mapping; it must remain visible and prevents local completion. Reference every guard from at least one effect surface; do not add orphaned checklist items.

For a greenfield contract created before any selected artifact file exists, set `candidate_ref` to `null`; this is an explicit unfrozen state, not the SHA-256 of an empty or imagined candidate. If selected starting files already exist, compute their initial ref. After the first behavior-bearing batch, replace `null` with a digest from the bundled command, and replace that ref after every later batch. Use `blocked_reason` only with status `blocked`. Store pack-selection working rows outside this JSON and reference the final row set as `document` evidence; see [Guard Selection](guard-selection.md). Do not expand the contract into a second audit system.

## Generation loop

1. State the intent, critical acceptance outcomes, assumptions, non-goals, and unanswered product choices.
2. Run the first guard-selection pass before planning code. Derive guards for the selected effect surfaces.
3. Name one narrow vertical milestone, its journey boundary, and its observable end state. Reduce its scope when its critical guards cannot be handled coherently; do not silently drop guards.
4. Implement in a bounded batch, preserving each declared enforcement point.
5. Run the second guard-selection pass after the batch. Derive any newly triggered guard before writing further code for that surface.
6. Freeze the current candidate scope, compute its `candidate_ref`, execute each guard's failure check against that exact snapshot, and store reproducible raw output outside the candidate scope. Confirm the scope still has the same ref, then advance only supported guards to `locally-evidenced`.
7. Allow at most two materially different repair attempts for the same guard. Every repair creates a new ref and requires fresh affected checks. If both attempts fail, mark the guard `blocked`, name the concrete blocker, and stop repairing it. Do not repeat the same check, rename the guard, split the milestone, or create recursive checks to justify another attempt.
8. Seal the unchanged, locally checked artifact as the candidate and request an independent audit. If sealing changes behavior-bearing content, compute a new hash and re-run affected checks first.

Do not expand the named milestone or begin another one automatically. A newly discovered surface required by that milestone enters the same bounded loop; defer unrelated scope. Stop when every in-scope guard is locally evidenced or blocked, then seal and hand off the current candidate with unresolved items. Stop without a candidate when no safe runnable slice exists. Only a new explicit user instruction may open another milestone or retry a named blocker.

## Candidate identity and evidence freshness

Define `candidate_scope.included` as the complete artifact set the user could receive or run: source, lockfiles, generated migrations, configuration, prompts, and other behavior-bearing assets. Use explicit relative POSIX glob patterns; do not use absolute paths or `..` segments. Keep the Build Contract, selection worksheet, logs, screenshots, traces, caches, and generated evidence outside that scope or list them under `candidate_scope.excluded`. Evidence collection must not mutate the candidate it identifies.

Before the first artifact exists, `candidate_ref` may be null and `candidate_frozen` is false. Once files exist, set `candidate_ref` to `sha256:<64 lowercase hex>` for a content-addressed snapshot or `git:<40 lowercase hex>` for an immutable commit. Hash the frozen scope before checks and verify the same ref after checks. If a test or tool mutates an included file, discard that run as stale, create a new ref, and re-run affected checks.

Prefer the bundled digest command when the candidate is a working tree. Repeat explicit include and exclude patterns as needed, then copy both returned fields into the contract:

```bash
python3 <skill-directory>/scripts/build_contract.py digest <project-root> \
  --include 'src/**' --include 'tests/**' --include 'package-lock.json' \
  --exclude '.shipmyidea/**' --exclude 'evidence/**'
```

The digest command reports the portable contract root as `.` rather than exposing the local absolute path. It rejects a symlinked filesystem root, any symlink encountered in scope, unsafe path patterns, and an include set that matches no regular files. Treat those failures as scope errors; do not replace them with an ad hoc partial hash.

Every evidence item must identify:

```yaml
id: E-001
kind: "command | test | runtime | code | log | metric | document"
result: "pass | fail | mixed | inconclusive"
candidate_ref: "exact artifact identity"
summary: "what was observed, without a release claim"
locator: "reproducible command or external evidence path"
```

Reference evidence from a guard's `evidence_ids`. Put material procedure, environment, time, and raw output at `locator` when they do not fit the summary. Evidence is fresh only when it was produced against the exact `candidate_ref` and relevant environment. Any behavior-bearing change creates a new ref and makes earlier evidence stale for the new candidate. Re-run the check; do not relabel old output. A command name, expected result, generated test, or builder summary is not evidence without its observed result.

Set `locally-evidenced` only when the guard cites at least one current-candidate passing `command`, `test`, `runtime`, `log`, or `metric` item and cites no current-candidate `fail`, `mixed`, or `inconclusive` item. `code` and `document` evidence may support traceability but cannot prove a guard by themselves.

Run `scripts/build_contract.py validate` after every update. Its summary is factual bookkeeping, not a verdict: `valid: true` means the JSON is well formed. It reports `candidate_frozen: false` while `candidate_ref` is null. Do not attach current evidence or use `locally-evidenced` in that state. Do not call the milestone locally complete unless `candidate_frozen` is true and `unmapped_surfaces`, `open_guards`, `unproven_guards`, and `stale_evidence` are all empty.

## Independent handoff

Give RateMyCode the original idea, consolidated answers, assumptions, non-goals, unanswered choices, selected guard packs, guard records, immutable `candidate_ref` and `candidate_scope`, changed-artifact summary, and raw local evidence. Preserve failures and inconclusive results.

Run the audit in a different agent, task, or otherwise fresh context after the candidate is fixed. Pass the original request and unedited evidence directly; do not give the builder control of the verdict. The auditor must derive its own probes, must be free to disagree, and must not edit the candidate in the same audit pass. The builder cannot invoke itself under a new label, translate a local result into an audit verdict, or write the auditor's conclusion. Only that independent audit may issue a release decision. Until then, describe the artifact as a sealed candidate with local evidence and explicit unresolved items.
