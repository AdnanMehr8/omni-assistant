"""Tests for omni.agent.sessions + omni.agent.store — threads + messages."""
from __future__ import annotations

import pytest

from omni.agent import sessions, store


def test_default_seeded_threads_present(isolated_db):
    rows = sessions.list_all()
    names = {r.name for r in rows}
    assert {"Crypto research", "Robotics sim", "Code review"}.issubset(names)


def test_create_and_get_thread(isolated_db):
    t = sessions.create("My new chat", cwd=".", mode="plan")
    fetched = sessions.get(t.id)
    assert fetched is not None
    assert fetched.name == "My new chat"
    assert fetched.mode == "plan"


def test_rename_and_archive(isolated_db):
    t = sessions.create("temp")
    assert sessions.rename(t.id, "renamed")
    assert sessions.get(t.id).name == "renamed"
    assert sessions.archive(t.id, True)
    assert sessions.get(t.id).archived is True
    # Default list excludes archived; include_archived brings it back.
    assert all(r.id != t.id for r in sessions.list_all())
    assert any(r.id == t.id for r in sessions.list_all(include_archived=True))


def test_set_mode(isolated_db):
    t = sessions.create("chat", mode="default")
    assert sessions.set_mode(t.id, "execute")
    assert sessions.get(t.id).mode == "execute"


def test_fork_thread(isolated_db):
    parent = sessions.create("parent", mode="plan")
    child = sessions.fork(parent.id, "child")
    assert child is not None
    assert child.parent_id == parent.id
    assert child.name == "child"
    assert child.mode == "plan"


def test_append_and_list_messages(isolated_db):
    t = sessions.create("with msgs")
    sessions.append(t.id, "user", "hi")
    sessions.append(t.id, "assistant", "hello!")
    msgs = sessions.list_messages(t.id)
    assert [m.role for m in msgs] == ["user", "assistant"]


def test_delete_thread_cascades_messages(isolated_db):
    t = sessions.create("deleteme")
    sessions.append(t.id, "user", "x")
    assert sessions.delete(t.id)
    assert sessions.get(t.id) is None
    assert sessions.list_messages(t.id) == []


def test_touch_updates_timestamp(isolated_db):
    t = sessions.create("touchme")
    before = sessions.get(t.id).updated_at
    sessions.touch(t.id)
    after = sessions.get(t.id).updated_at
    assert after >= before


def test_stats(isolated_db):
    sessions.create("a"); sessions.create("b")
    s = sessions.stats()
    assert s["threads"] >= 2
