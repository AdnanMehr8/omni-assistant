"""Skill registry.

Skills are markdown files with YAML frontmatter, mirroring Codex's skill
layout in `codex-main/codex-rs/skills/`. Built-in skills ship in
`omni/agent/builtin_skills/`. User-installed skills live in `~/.omni/skills/`.

Skill frontmatter format:
    ---
    name: code_review
    description: Perform a thorough review of the active diff.
    ---

    Body of the skill (system prompt fragment).
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import yaml


@dataclass
class Skill:
    name: str
    description: str
    body: str
    source: str  # 'builtin' | 'user'

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
            "source": self.source,
            "body": self.body,
        }


_FRONTMATTER_RE = re.compile(r"^---\n(.*?)\n---\n(.*)$", re.DOTALL)


def _builtin_dir() -> Path:
    return Path(__file__).resolve().parent / "builtin_skills"


def _user_dir() -> Path:
    base = Path(os.environ.get("OMNI_USER_DATA_DIR") or
                (Path.home() / ".omni"))
    d = base / "skills"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _parse_one(path: Path, source: str) -> Skill | None:
    try:
        text = path.read_text(encoding="utf-8")
    except Exception:
        return None
    m = _FRONTMATTER_RE.match(text)
    if not m:
        # Plain markdown with no frontmatter — treat the filename as the name.
        return Skill(name=path.stem, description="(no description)",
                     body=text, source=source)
    try:
        meta = yaml.safe_load(m.group(1)) or {}
    except Exception:
        meta = {}
    return Skill(
        name=str(meta.get("name", path.stem)),
        description=str(meta.get("description", "")),
        body=m.group(2).strip(),
        source=source,
    )


def list_skills() -> list[Skill]:
    out: list[Skill] = []
    for p in sorted(_builtin_dir().glob("*.md")):
        s = _parse_one(p, "builtin")
        if s:
            out.append(s)
    if _user_dir().exists():
        for p in sorted(_user_dir().glob("*.md")):
            s = _parse_one(p, "user")
            if s:
                out.append(s)
    return out


def get(name: str) -> Skill | None:
    for s in list_skills():
        if s.name == name:
            return s
    return None


def invoke(name: str) -> Skill | None:
    """Return the skill body so the chat router can prepend it as a system
    message when the user runs `/<skill-name>`.
    """
    return get(name)


def register_user_skill(path: str | Path) -> Skill | None:
    """Copy a user-provided file into the user-skills dir and return it."""
    src = Path(path)
    if not src.exists():
        return None
    target = _user_dir() / src.name
    target.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
    return _parse_one(target, "user")
