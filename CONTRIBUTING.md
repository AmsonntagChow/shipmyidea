# Contributing

ShipMyIdea has one job: turn an idea or substantial feature request into a bounded implementation whose applicable guards were derived before code and locally evidenced before completion. Keep scoring, reviewer personas, and independent release verdicts in RateMyCode.

## Evidence required for behavior changes

Include:

1. At least three exact user prompts, including one near miss that should not trigger the Skill.
2. Before-and-after outputs or concise behavioral observations.
3. Assertions that fail before the change and pass after it.
4. An explanation of any trigger-description change.
5. A test showing the change does not turn an irrelevant effect surface into a generic checklist.

## Local checks

```bash
python3 scripts/sync_codex_plugin.py --check
python3 scripts/validate_repo.py
python3 -m unittest discover -s tests -v
```

Keep deterministic scripts on the Python standard library. Bind evidence to the current candidate, keep the canonical Skill under `skills/shipmyidea`, and regenerate the Codex plugin mirror after every Skill change.

Sign off commits with `git commit -s` to certify the Developer Certificate of Origin.
