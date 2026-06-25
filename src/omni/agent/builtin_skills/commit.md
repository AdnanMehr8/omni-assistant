---
name: commit
description: Draft a Conventional Commits commit message for the staged diff.
---

Read the staged diff and write a Conventional Commits message:
  <type>(<scope>): <subject>
  <blank line>
  <body — what changed and why>
  <blank line>
  <footer — refs, breaking changes>

Keep the subject ≤72 chars. Use present tense. Reference issue IDs at the end
if present in the diff metadata.
