"""Tests for omni.agent.fs_ops — filesystem primitives."""
from __future__ import annotations

import pytest

from omni.agent import fs_ops


def test_list_tree_returns_nested_structure(tmp_workspace):
    (tmp_workspace / "src").mkdir()
    (tmp_workspace / "src" / "main.py").write_text("print('hi')")
    (tmp_workspace / "README.md").write_text("# hi")

    tree = fs_ops.list_tree(max_depth=3)
    assert tree.kind == "directory"
    children = {c.path.rsplit("/", 1)[-1]: c for c in tree.children}
    assert "src" in children and "README.md" in children
    src = children["src"]
    assert src.kind == "directory"
    grand = {c.path.rsplit("/", 1)[-1]: c for c in src.children}
    assert "main.py" in grand


def test_list_tree_skips_node_modules(tmp_workspace):
    (tmp_workspace / "node_modules").mkdir()
    (tmp_workspace / "node_modules" / "x.js").write_text("x")
    (tmp_workspace / "app.js").write_text("a")
    tree = fs_ops.list_tree(max_depth=3)
    names = {c.path.rsplit("/", 1)[-1] for c in tree.children}
    assert "app.js" in names
    assert "node_modules" not in names


def test_read_file_text(tmp_workspace):
    p = tmp_workspace / "hello.txt"
    p.write_text("hello\nworld\n")
    out = fs_ops.read_file("hello.txt")
    assert out["is_binary"] is False
    # Normalise Windows \r\n -> \n for the assertion.
    content = (out["content"] or "").replace("\r\n", "\n")
    assert content == "hello\nworld\n"
    assert out["line_count"] >= 1


def test_write_file_atomic(tmp_workspace):
    fs_ops.write_file("foo/bar.txt", "abc", create_dirs=True)
    assert (tmp_workspace / "foo" / "bar.txt").read_text() == "abc"


def test_apply_patch_simple_hunk(tmp_workspace):
    p = tmp_workspace / "x.txt"
    p.write_bytes(b"a\nb\nc\n")
    patch = (
        "--- a/x.txt\n+++ b/x.txt\n@@ -1,1 +1,1 @@\n-a\n+A\n"
    )
    out = fs_ops.apply_patch("x.txt", patch)
    assert out["applied"] == 1
    assert p.read_bytes().replace(b"\r\n", b"\n") == b"A\nb\nc\n"


def test_search_text_substring(tmp_workspace):
    (tmp_workspace / "a.py").write_text("def hello():\n    return 42\n")
    (tmp_workspace / "b.py").write_text("def world():\n    return 'hi'\n")
    hits = fs_ops.search_text("hello")
    assert any(h["path"] == "a.py" and h["line"] == 1 for h in hits)


def test_search_text_regex(tmp_workspace):
    (tmp_workspace / "a.py").write_text("foo123\nbar\nbaz456\n")
    hits = fs_ops.search_text(r"\d+", regex=True)
    assert len(hits) == 2


def test_fuzzy_match_subsequence(tmp_workspace):
    (tmp_workspace / "very_long_path").mkdir()
    (tmp_workspace / "very_long_path" / "calculator.ts").write_text("x")
    (tmp_workspace / "calc.py").write_text("x")
    matches = fs_ops.fuzzy_match("calc", [m["path"] for m in fs_ops.list_tree().to_dict()["children"]])
    # Both are subsequence matches; calc.py should rank higher (shorter).
    paths = [m["path"] for m in matches]
    assert "calc.py" in paths or any("calc" in p for p in paths)


def test_fuzzy_match_substring_scores_higher(tmp_workspace):
    matches = fs_ops.fuzzy_match("README", ["src/README.md", "src/notes.txt"])
    assert matches
    assert matches[0]["path"] == "src/README.md"


def test_path_security_blocks_escape(tmp_workspace):
    import os
    # Path that resolves outside the workspace must raise.
    outside = tmp_workspace.parent / "secret.txt"
    outside.write_text("top secret")
    with pytest.raises(fs_ops.AgentSecurityError):
        fs_ops.read_file(str(outside))
