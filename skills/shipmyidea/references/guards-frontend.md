# Frontend Guard Pack

Load this pack only when the planned or generated product has a real browser interaction, lifecycle, or user-state surface. Trigger from behavior and effects, not from framework names alone. Apply each obligation independently.

## Trigger signals

- Async work can outlive the render, route, component, or user intent that started it.
- A hook or component owns a request, timer, observer, subscription, event listener, worker, or other disposable resource.
- Requests or validations can overlap, resolve out of order, or update the same visible state.
- A form validates, submits, retries, uploads, autosaves, or causes a consequential effect.
- State crosses a browser boundary through the URL, history, storage, cookies, tabs, reloads, or navigation.
- A user must operate, understand, or recover from an interactive control using keyboard, focus, semantics, or assistive technology.

## Invariants to protect

- Work has an explicit owner and lifetime; disposal stops the work or makes late results harmless.
- Cleanup releases exactly the resources acquired and remains safe under repeat mount, rerender, and disposal.
- The product defines which overlapping result wins; stale results cannot overwrite newer intent.
- Loading, error, empty, success, disabled, and retry states reflect the real operation rather than optimistic text alone.
- Forms prevent unintended duplicate effects, preserve recoverable input, and expose validation and submission failures accessibly.
- Browser-persisted state is validated, scoped, versioned when needed, and reconciled with the authoritative source.
- Interactive controls use correct semantics, names, keyboard behavior, focus movement, and status/error announcements; meaning is not conveyed by color alone.

## Reasonable enforcement points

- Put cancellation, stale-result arbitration, and cleanup at the boundary that starts and owns the effect.
- Put submission exclusion, operation identity, and error normalization at the form/action boundary.
- Put parsing, versioning, and scope checks in one adapter for URL or browser-persisted state.
- Put repeated interaction and accessibility rules in shared primitives or component contracts.
- Prefer native browser semantics. Do not rely on a particular state library, hook helper, or component framework.

## Failure checks before generation

- Name every effect owner, lifetime, cancellation path, cleanup action, and late-result policy.
- Identify overlapping operations and decide their ordering, deduplication, or supersession rule.
- Identify the authoritative source for each form and browser-persisted value, including invalid or stale stored data.
- Specify double-submit, retry, navigation-away, reload, back/forward, and multi-tab behavior where applicable.
- Specify keyboard order, focus destination, accessible name, error association, and async status announcement for each interaction.
- If any consequential behavior is undecided, leave the surface unresolved or mark its guard `blocked` with the missing decision; do not silently choose a convenient behavior.

## Runnable evidence after generation

- Prefer the host's browser-control capability or the repository's existing browser harness. If it reports no binding, check for an already installed browser executable and use a temporary profile outside candidate scope before declaring browser evidence unavailable. Do not download a browser or add a test dependency merely to turn the check green.
- Resolve overlapping async work out of order and show that only the intended result becomes visible.
- Dispose or navigate away during work, advance timers, and prove no late update or leaked resource remains.
- Repeat mount/render/disposal and verify listeners, subscriptions, timers, and network work do not accumulate.
- Exercise invalid input, double submit, business failure, retry, and recovery while asserting both UI and durable effect state.
- Exercise reload, back/forward, invalid stored data, and relevant cross-tab changes.
- Run keyboard-only interaction, focus assertions, semantic-name checks, and automated accessibility checks; add a manual assistive-technology check when the critical journey requires it.
- Bind evidence to the current candidate. Lint, types, or a snapshot alone do not prove lifecycle, race, or user-journey behavior.

## When this pack is not applicable

- There is no user-facing browser surface.
- The output is static, non-interactive content with no async lifecycle or browser state; accessibility obligations for the rendered content may still apply.
- A specific obligation has no corresponding effect surface. Mark that obligation not applicable with a concrete reason rather than disabling the entire pack by default.
