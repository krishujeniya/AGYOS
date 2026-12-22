# AGYOS Plugin Evals

Contains trigger accuracy and negative-control test cases for all 14 core `agyos-*` skills in `cases/agyos-core-triggers.json`.

- **Positive cases**: confirm the right `agyos-*` skill activates for matching developer intent.
- **Negative cases**: confirm out-of-scope or unrelated tasks do not falsely trigger specialized skills.
- Validated in CI via `scripts/validate_plugins.py`.
