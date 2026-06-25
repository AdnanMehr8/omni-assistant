"""OMNI-ASSISTANT Agent runtime.

Backend power layer for the Chat tab (Codex-style) and Code tab (VSCode-style):

  fs_ops     - filesystem read/write/patch/list/search/fuzzy
  exec_ops   - shell command execution with WS streaming + approval gate
  approvals  - SQLite-backed approval queue + persistent rules
  sessions   - threads + messages (Codex session/thread model)
  skills     - markdown skill files with frontmatter
  modes      - collaboration mode templates (Default/Plan/Execute/Pair)
  watcher    - watchdog Observer emitting fs/changed events
  store      - sqlite schema + helpers for the agent tables
"""
from __future__ import annotations
