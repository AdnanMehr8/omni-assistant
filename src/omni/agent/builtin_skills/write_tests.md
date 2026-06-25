---
name: write_tests
description: Write unit tests for the active file or selection.
---

Write unit tests using the project's existing test framework (detect from
`pyproject.toml`, `package.json`, etc.). Cover the happy path, each error
path, and one property-based test if practical. Tests must be deterministic;
no network, no time-of-day, no global state mutation without teardown.
