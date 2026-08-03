# Plugin directory submission draft

## Listing

- **Plugin name:** ShipMyIdea
- **Short description:** Turn ideas into locally proven software
- **Category:** Developer Tools
- **Developer:** AmsonntagChow
- **Website:** https://github.com/AmsonntagChow/shipmyidea
- **Support:** https://github.com/AmsonntagChow/shipmyidea/issues
- **Privacy:** https://github.com/AmsonntagChow/shipmyidea/blob/main/PRIVACY.md
- **Terms:** https://github.com/AmsonntagChow/shipmyidea/blob/main/TERMS.md
- **License:** MIT

**Long description**

ShipMyIdea turns a product or feature idea into a bounded working implementation. Before writing each effectful surface, it derives the engineering guards that surface needs, maps them to concrete enforcement points and failure checks, and builds one complete vertical journey. After every coherent code batch, it re-inventories the actual Hook, route, write, and Agent-tool surfaces so newly introduced effects cannot disappear outside the plan. It binds local evidence to the exact frozen candidate and refuses to call stale or missing proof complete. Users are asked only for material product, authority, data, cost, or irreversible-effect decisions; routine cleanup, validation, ownership, idempotency, retry, and recovery mechanics remain the builder's responsibility. ShipMyIdea reports local evidence honestly and leaves independent release judgment to a separate reviewer.

## Example use cases

1. Turn this shared-list idea into the smallest working app two people can use; infer the engineering guards I forgot to request.
2. Add live search end to end, including stale-request handling, cleanup, failure recovery, and current local evidence.
3. Build a support Agent that drafts refunds but cannot issue one without trusted approval; test timeout, retry, and prompt-injection boundaries with inert fixtures.

## Supported platforms

- Claude Code
- Codex

## Release notes

Initial submission at version 1.0.0. Initial release: adds pre-code Build Contracts, effect-surface guard selection, frontend/backend/Agent guard packs, candidate-bound local evidence, and documented fresh-context forward tests.

## Package boundary

**Upload archive:** `dist/shipmyidea-plugin-1.0.0.zip`

The release archive contains the Codex plugin manifest plus the canonical `shipmyidea` Skill, its UI metadata, references, and deterministic validator. It contains no MCP server, app, hook, telemetry, credential, or network service.

## Before submission

- Synchronize the canonical Skill and Codex plugin mirror.
- Run repository validation, unit tests, Skill validation, and Codex plugin validation.
- Forward-test at least the async-Hook, tenant-write, Agent-tool, and static-page cases against the final candidate.
- Verify the archive member list, SHA-256, version surfaces, install commands, privacy link, and terms link.
- Upload the prepared archive, submit it for review, then publish it separately after approval.
