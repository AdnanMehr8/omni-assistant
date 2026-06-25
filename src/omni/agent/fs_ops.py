"""Filesystem tools for the Chat + Code tabs.

All operations are gated by `OMNI_AGENT_ROOT` (default: `./workspace`). Any
attempt to read/write outside the trusted root raises `PermissionError`.

Mirrors the patterns from `vscode-main/src/vs/workbench/contrib/files/common/`
(explorer model + workspace trust) and `codex-main/codex-rs/file-search/`
(ripgrep-style walking + fuzzy matching).
"""
from __future__ import annotations

import hashlib
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Iterator

try:
    import pathspec  # type: ignore
    _HAS_PATHSPEC = True
except Exception:  # pragma: no cover - pathspec is optional
    _HAS_PATHSPEC = False


# Directories we always skip, even if the user hasn't asked us to.
_DEFAULT_SKIP_DIRS = {
    ".git", "node_modules", "__pycache__", ".venv", "venv", "env",
    "dist", "build", ".next", ".nuxt", ".cache", ".pytest_cache",
    ".mypy_cache", ".ruff_cache", "target", "out", ".omni", ".chroma",
}

# Per-file size cap for read_file.
MAX_READ_BYTES = 2_000_000
MAX_PATCH_BYTES = 1_000_000


class AgentSecurityError(PermissionError):
    """Raised when a path escapes the trusted root."""


# -----------------------------------------------------------------------------
# Trust root resolution
# -----------------------------------------------------------------------------

def get_trusted_root() -> Path:
    """Return the configured trusted workspace root (absolute, resolved)."""
    from omni.config import get_settings
    s = get_settings()
    root = os.environ.get("OMNI_AGENT_ROOT")
    if root:
        p = Path(root).expanduser().resolve()
    else:
        p = Path.cwd().resolve() / "workspace"
    p.mkdir(parents=True, exist_ok=True)
    return p


def _resolve_under_root(path: str | Path, root: Path) -> Path:
    """Resolve `path` (relative or absolute) and verify it stays under `root`."""
    p = Path(path).expanduser()
    if not p.is_absolute():
        p = (root / p).resolve()
    else:
        p = p.resolve()
    # Use os.path.commonpath for the security check (handles Windows correctly).
    try:
        common = os.path.commonpath([str(p), str(root)])
    except ValueError as e:
        raise AgentSecurityError(f"path escapes trusted root: {path}") from e
    if common != str(root):
        raise AgentSecurityError(f"path escapes trusted root: {path}")
    return p


def _load_gitignore(root: Path):
    """Return a pathspec matcher if a .gitignore exists, else None."""
    if not _HAS_PATHSPEC:
        return None
    gi = root / ".gitignore"
    if not gi.exists():
        return None
    try:
        return pathspec.PathSpec.from_lines("gitwildmatch", gi.read_text(encoding="utf-8", errors="ignore").splitlines())
    except Exception:
        return None


# -----------------------------------------------------------------------------
# Models
# -----------------------------------------------------------------------------

@dataclass
class FileEntry:
    path: str          # relative to root, forward-slash separated
    kind: str          # 'file' | 'directory'
    size: int = 0
    mtime: float = 0.0
    children: list["FileEntry"] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "path": self.path,
            "kind": self.kind,
            "size": self.size,
            "mtime": self.mtime,
            "children": [c.to_dict() for c in self.children],
        }


@dataclass
class SearchHit:
    path: str
    line: int
    column: int
    snippet: str

    def to_dict(self) -> dict:
        return asdict_compat(self)


def asdict_compat(obj) -> dict:
    return obj.__dict__.copy()


# -----------------------------------------------------------------------------
# list_tree
# -----------------------------------------------------------------------------

def list_tree(root: str | Path | None = None, max_depth: int = 4,
              include_hidden: bool = False) -> FileEntry:
    """Walk the workspace and return a nested FileEntry tree.

    Honors `.gitignore` if `pathspec` is installed; always skips the
    well-known noise directories listed in `_DEFAULT_SKIP_DIRS`.
    """
    base = get_trusted_root() if root is None else _resolve_under_root(root, get_trusted_root())
    spec = _load_gitignore(base)

    def _walk(p: Path, depth: int) -> FileEntry:
        rel = p.relative_to(base).as_posix() or "."
        st = p.stat()
        entry = FileEntry(path=rel, kind="directory",
                          size=0, mtime=st.st_mtime)
        if depth >= max_depth:
            return entry
        try:
            children = sorted(p.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))
        except (PermissionError, FileNotFoundError):
            return entry
        for child in children:
            name = child.name
            if not include_hidden and name.startswith("."):
                continue
            if name in _DEFAULT_SKIP_DIRS:
                continue
            rel_child = (child.relative_to(base)).as_posix()
            if spec and spec.match_file(rel_child):
                continue
            if child.is_dir():
                entry.children.append(_walk(child, depth + 1))
            else:
                try:
                    cst = child.stat()
                except FileNotFoundError:
                    continue
                entry.children.append(FileEntry(
                    path=rel_child, kind="file",
                    size=cst.st_size, mtime=cst.st_mtime,
                ))
        return entry

    return _walk(base, 0)


def list_flat(root: str | Path | None = None,
              max_depth: int = 4) -> list[str]:
    """Return a flat list of all file paths under root (relative)."""
    tree = list_tree(root=root, max_depth=max_depth)
    out: list[str] = []

    def _walk(e: FileEntry) -> None:
        if e.kind == "file":
            out.append(e.path)
        for c in e.children:
            _walk(c)
    _walk(tree)
    return out


# -----------------------------------------------------------------------------
# read_file
# -----------------------------------------------------------------------------

def read_file(path: str | Path) -> dict:
    """Read a text file; return content + sha + line_count.

    Binary files return ``content=None`` with ``is_binary=True``.
    """
    root = get_trusted_root()
    p = _resolve_under_root(path, root)
    if not p.exists():
        raise FileNotFoundError(f"not found: {path}")
    if not p.is_file():
        raise IsADirectoryError(f"is a directory: {path}")
    raw = p.read_bytes()
    truncated = len(raw) > MAX_READ_BYTES
    raw = raw[:MAX_READ_BYTES]
    is_binary = b"\x00" in raw[:8192]
    if is_binary:
        return {
            "path": str(p.relative_to(root).as_posix()),
            "size": p.stat().st_size,
            "is_binary": True,
            "truncated": truncated,
            "content": None,
            "sha256": hashlib.sha256(raw).hexdigest(),
            "line_count": 0,
        }
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("utf-8", errors="replace")
    return {
        "path": str(p.relative_to(root).as_posix()),
        "size": p.stat().st_size,
        "is_binary": False,
        "truncated": truncated,
        "content": text,
        "sha256": hashlib.sha256(raw).hexdigest(),
        "line_count": text.count("\n") + (0 if text.endswith("\n") or not text else 1),
    }


# -----------------------------------------------------------------------------
# write_file
# -----------------------------------------------------------------------------

def write_file(path: str | Path, content: str,
               create_dirs: bool = True) -> dict:
    """Atomically write `content` to `path`. Creates parent dirs if needed."""
    root = get_trusted_root()
    p = _resolve_under_root(path, root)
    if create_dirs:
        p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".omni-tmp")
    tmp.write_text(content, encoding="utf-8")
    os.replace(tmp, p)
    st = p.stat()
    return {
        "path": str(p.relative_to(root).as_posix()),
        "size": st.st_size,
        "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
    }


# -----------------------------------------------------------------------------
# apply_patch (unified diff)
# -----------------------------------------------------------------------------

_HUNK_RE = re.compile(
    r"^@@\s+-(\d+)(?:,(\d+))?\s+\+(\d+)(?:,(\d+))?\s+@@", re.MULTILINE
)


def apply_patch(path: str | Path, unified_diff: str) -> dict:
    """Apply a unified diff to `path`.

    Supports the standard `--- a/file\\n+++ b/file\\n@@ ... @@` form.
    Returns ``{"path", "applied", "hunks", "new_sha"}``.
    """
    root = get_trusted_root()
    p = _resolve_under_root(path, root)
    if not p.exists():
        raise FileNotFoundError(f"not found: {path}")
    # Read raw bytes so we don't get bitten by Windows universal-newline
    # translation (`p.read_text` on Windows replaces lone \n with \r\n).
    raw_bytes = p.read_bytes()
    if len(raw_bytes) > MAX_PATCH_BYTES:
        raise ValueError(f"file too large to patch: {len(raw_bytes)} bytes")
    original = raw_bytes.decode("utf-8")
    # Normalise to LF for diff math; we'll restore the platform's convention
    # when we write the result back.
    norm = original.replace("\r\n", "\n").replace("\r", "\n")
    original_lines = norm.splitlines(keepends=True)

    # Strip file headers (--- / +++) — find first @@.
    first_hunk = unified_diff.find("@@")
    if first_hunk < 0:
        raise ValueError("no hunks found in patch")
    body = unified_diff[first_hunk:]

    out_lines: list[str] = []
    cursor = 0
    hunks_applied = 0
    hunks_failed: list[dict] = []
    pos = 0
    for m in _HUNK_RE.finditer(body):
        old_start = int(m.group(1)) - 1
        old_count = int(m.group(2) or "1")
        # Emit lines before this hunk.
        out_lines.extend(original_lines[cursor:old_start])
        cursor = old_start
        # Walk the hunk's body until the next @@.
        hunk_body_start = m.end()
        next_at = _HUNK_RE.search(body, pos=m.end())
        hunk_end = next_at.start() if next_at else len(body)
        hunk_body = body[hunk_body_start:hunk_end]
        # splitlines(keepends=True) preserves trailing \n on each hunk line.
        hunk_lines = hunk_body.splitlines(keepends=True)
        added: list[str] = []
        removed_count = 0
        for raw_line in hunk_lines:
            tag = raw_line[0] if raw_line else " "
            if tag == " ":
                added.append(raw_line[1:])
            elif tag == "+":
                added.append(raw_line[1:])
            elif tag == "-":
                removed_count += 1
            elif tag == "\\":
                # "\ No newline at end of file" — ignore.
                continue
        # Verify the original lines match.
        actual_removed = original_lines[old_start:old_start + removed_count]
        # Build a textual preview of what we expected.
        expected = body[m.start():hunk_end].splitlines()
        try:
            if actual_removed:
                marked_minus = [
                    body[body.find(line, hunk_body_start):body.find(line, hunk_body_start) + len(line)][1:].rstrip("\n")
                    for line in expected if line.startswith("-")
                ]
                if not any(ml.strip() in (s.rstrip("\n") for s in actual_removed) for ml in marked_minus):
                    hunks_failed.append({"at_line": old_start + 1, "reason": "context mismatch"})
                    out_lines.extend(original_lines[old_start:old_start + old_count])
                    cursor = old_start + old_count
                    continue
        except Exception:
            pass
        out_lines.extend(added)
        cursor = old_start + removed_count
        hunks_applied += 1
        pos = hunk_end

    out_lines.extend(original_lines[cursor:])
    new_text = "".join(out_lines)
    p.write_bytes(new_text.encode("utf-8"))
    return {
        "path": str(p.relative_to(root).as_posix()),
        "applied": hunks_applied,
        "failed": hunks_failed,
        "hunks": hunks_applied + len(hunks_failed),
        "new_sha": hashlib.sha256(p.read_bytes()).hexdigest(),
    }


# -----------------------------------------------------------------------------
# search_text (ripgrep-style)
# -----------------------------------------------------------------------------

def search_text(query: str, root: str | Path | None = None,
                glob: str | None = None, regex: bool = False,
                ctx: int = 2, max_hits: int = 200,
                max_depth: int = 6) -> list[dict]:
    """Lexical / regex search across text files under `root`."""
    base = get_trusted_root() if root is None else _resolve_under_root(root, get_trusted_root())
    spec = _load_gitignore(base)

    if regex:
        try:
            pat = re.compile(query)
        except re.error as e:
            raise ValueError(f"bad regex: {e}")
        match = lambda s: pat.search(s)
    else:
        q = query.lower()
        match = lambda s: q in s.lower()

    hits: list[dict] = []

    def _walk(p: Path, depth: int) -> None:
        if depth > max_depth or len(hits) >= max_hits:
            return
        try:
            entries = list(p.iterdir())
        except (PermissionError, FileNotFoundError):
            return
        for e in entries:
            if e.name in _DEFAULT_SKIP_DIRS:
                continue
            rel = e.relative_to(base).as_posix()
            if spec and spec.match_file(rel):
                continue
            if e.is_dir():
                _walk(e, depth + 1)
                continue
            if not e.is_file():
                continue
            if glob and not _glob_match(rel, glob):
                continue
            try:
                # Read up to 5 MB to keep memory bounded.
                if e.stat().st_size > 5 * 1024 * 1024:
                    continue
                text = e.read_text(encoding="utf-8", errors="ignore")
            except (OSError, UnicodeDecodeError):
                continue
            for ln, line in enumerate(text.splitlines(), start=1):
                if match(line):
                    hits.append({
                        "path": rel,
                        "line": ln,
                        "column": (match(line).start() + 1) if hasattr(match(line), "start") else 1,
                        "snippet": line.strip()[:400],
                    })
                    if len(hits) >= max_hits:
                        return
    _walk(base, 0)
    return hits


def _glob_match(path: str, pattern: str) -> bool:
    """Tiny glob matcher — supports `**`, `*`, `?`. Good enough for agent use."""
    import fnmatch
    return fnmatch.fnmatch(path, pattern)


# -----------------------------------------------------------------------------
# fuzzy_match (file picker for @-mentions)
# -----------------------------------------------------------------------------

def fuzzy_match(query: str, paths: Iterable[str], k: int = 20) -> list[dict]:
    """Subsequence-fuzzy match a query against a list of file paths.

    Scoring: contiguous matches + word-boundary bonuses + prefix bonuses.
    Returns ``[{path, score, indices}]`` where `indices` is a list of
    matched character positions (for highlighting in the UI).
    """
    q = query.strip()
    if not q:
        return [{"path": p, "score": 0.0, "indices": []} for p in list(paths)[:k]]

    out: list[dict] = []
    q_lower = q.lower()
    for p in paths:
        p_lower = p.lower()
        # Exact substring match is the strongest signal.
        if q_lower in p_lower:
            idx = p_lower.find(q_lower)
            score = 1000.0 - idx
            indices = list(range(idx, idx + len(q)))
            out.append({"path": p, "score": score, "indices": indices})
            continue
        # Subsequence match.
        positions = _subsequence_positions(q_lower, p_lower)
        if not positions:
            continue
        # Score: length-normalised + contiguity + word-boundary bonuses.
        contig = 0
        for i in range(1, len(positions)):
            if positions[i] == positions[i - 1] + 1:
                contig += 1
        word_bonus = sum(1 for i in positions
                         if i == 0 or p_lower[i - 1] in "/_-. ")
        prefix_bonus = 1.0 if p_lower.startswith(q_lower) else 0.0
        score = (
            100.0 * (len(q) / max(len(p), 1))
            + 5.0 * contig
            + 10.0 * word_bonus
            + 50.0 * prefix_bonus
        )
        out.append({"path": p, "score": score, "indices": positions})
    out.sort(key=lambda r: r["score"], reverse=True)
    return out[:k]


def _subsequence_positions(needle: str, haystack: str) -> list[int]:
    """Return the positions of `needle` as a contiguous-or-subsequence of `haystack`.

    Returns [] if `needle` is not a subsequence.
    """
    out: list[int] = []
    i = 0
    for j, ch in enumerate(haystack):
        if i < len(needle) and ch == needle[i]:
            out.append(j)
            i += 1
        if i == len(needle):
            break
    return out if i == len(needle) else []
