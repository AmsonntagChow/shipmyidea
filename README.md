# ShipMyIdea

English | [简体中文](README.zh-CN.md)

You describe what you want built. ShipMyIdea writes it — including the parts you would not have thought to ask for: what happens when a request fails, when someone clicks submit twice, when they reload halfway through, when one user's data could reach another's. Then it runs the main path on your own machine and shows you the result before it says it is done.

It runs inside Codex, Claude Code, and other Agent Skills clients. Use it to start something from nothing, or to add a real feature to code you already have.

[![MIT License](https://img.shields.io/badge/license-MIT-2f855a.svg)](LICENSE)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-compatible-5b5bd6.svg)](https://agentskills.io/)
[![skills.sh](https://skills.sh/b/AmsonntagChow/shipmyidea)](https://skills.sh/amsonntagchow/shipmyidea/shipmyidea)

## What it changes

A normal coding agent aims at the part you can see: the page renders, the endpoint returns, the test for the case where nothing goes wrong passes. ShipMyIdea starts from what has to stay true for the feature to be worth anything, works out where the code actually touches data, money, permissions or the outside world, and writes the handling for those before it writes the feature.

```text
idea → build contract → effect surfaces → guards → vertical implementation
     → fresh local evidence → frozen candidate → independent review when available
```

Examples include:

- async Hooks: cleanup, cancellation, stale-result arbitration, recovery;
- APIs and data: validation, ownership, idempotency, concurrency, migration;
- Agent tools: trusted authorization, typed outcomes, ambiguous timeout handling, retry identity, prompt-injection boundaries;
- forms and browser state: duplicate actions, reload/navigation behavior, accessible errors and recovery.

It only brings in what applies. A static page is not put through a database or distributed-systems checklist.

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
把这个订阅产品从想法做出来，出错、重复提交、权限这些该防的你自己补上。
```

```text
Build this feature end to end. Do not tell me it is done until you have run the main path and the ways it can fail.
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
