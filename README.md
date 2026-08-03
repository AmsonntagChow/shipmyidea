# ShipMyIdea

English | [简体中文](README.zh-CN.md)

You describe the product. ShipMyIdea writes the code, adds the guards you did not know to request, and proves the critical path locally before it says done.

It is a build-time coding harness for Codex, Claude Code, and compatible Agent Skill runners. It works on greenfield ideas and substantial features in existing repositories.

[![MIT License](https://img.shields.io/badge/license-MIT-2f855a.svg)](LICENSE)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-compatible-5b5bd6.svg)](https://agentskills.io/)
[![skills.sh](https://skills.sh/b/AmsonntagChow/shipmyidea)](https://skills.sh/amsonntagchow/shipmyidea/shipmyidea)

## What it changes

A normal coding agent often optimizes for visible completion: the page renders, the endpoint returns, or the happy-path test passes. ShipMyIdea first derives the invariants behind the requested outcome, maps the code's actual effect surfaces, and creates applicable guards before generating the governed code.

```text
idea → build contract → effect surfaces → guards → vertical implementation
     → fresh local evidence → frozen candidate → independent review when available
```

Examples include:

- async Hooks: cleanup, cancellation, stale-result arbitration, recovery;
- APIs and data: validation, ownership, idempotency, concurrency, migration;
- Agent tools: trusted authorization, typed outcomes, ambiguous timeout handling, retry identity, prompt-injection boundaries;
- forms and browser state: duplicate actions, reload/navigation behavior, accessible errors and recovery.

Only applicable guards are loaded. A static page is not forced through a database or distributed-systems checklist.

## Completion contract

ShipMyIdea records a small build contract before implementation and reconciles it after every coherent code batch. The builder may report only:

- `derived`
- `implemented`
- `locally-evidenced`
- `blocked`

It cannot declare its own work independently verified or production-ready. Evidence is tied to the exact frozen candidate, so a later code change makes affected proof stale.

## Installation

### Portable Agent Skills CLI

```bash
npx skills@latest add AmsonntagChow/shipmyidea
```

### Claude Code

Add the marketplace:

```text
/plugin marketplace add AmsonntagChow/shipmyidea
```

Then open `/plugins`, select `shipmyidea`, and install it. Reinstall from the same marketplace to pick up a new version.

### Codex

```bash
codex plugin marketplace add AmsonntagChow/shipmyidea
codex plugin add shipmyidea@shipmyidea
```

### Manual Skill install

Copy `skills/shipmyidea` into your Agent Skills directory.

## Use it

Ask naturally:

```text
Use ShipMyIdea to build a search page that calls my API.
```

```text
把这个订阅产品从想法做出来，标准的工程 guard 你自己补齐。
```

```text
Implement this feature end to end. Do not call it done until the critical journey and applicable failure paths run.
```

ShipMyIdea asks only for choices that materially change product behavior, permissions, data, cost, or irreversible effects. Routine engineering mechanics remain its responsibility.

## Relationship to RateMyCode

ShipMyIdea is the builder. [RateMyCode](https://github.com/AmsonntagChow/ratemycode) is the independent judge. ShipMyIdea can prepare and repair a frozen candidate; a separate RateMyCode pass can issue a release verdict without letting the builder grade itself.

## Development

```bash
python3 scripts/sync_codex_plugin.py --check
python3 scripts/validate_repo.py
python3 -m unittest discover -s tests -v
```

Behavioral evaluation cases live under `evals/`; the [forward-test record](evals/FORWARD_TESTS.md) documents fresh-context runs and the failures that changed the Skill. Repository validation proves structure only; it does not claim that an Agent Skill execution ran.

## License

MIT
