"""Filesystem watcher (watchdog-based).

Subscribes a per-thread directory tree and emits `fs/changed` WS events so
the Code tab's explorer + Monaco decorations refresh in near-real-time.
"""
from __future__ import annotations

import asyncio
import threading
import time
from pathlib import Path
from typing import Callable

try:
    from watchdog.events import FileSystemEvent, FileSystemEventHandler
    from watchdog.observers import Observer
    _HAS_WATCHDOG = True
except Exception:  # pragma: no cover - watchdog is optional
    _HAS_WATCHDOG = False


from omni.agent.fs_ops import _DEFAULT_SKIP_DIRS, get_trusted_root


_DEBOUNCE_S = 0.25
_active_observer = None
_active_thread_id = None
_broadcaster: Callable[[str, dict], None] | None = None


def set_broadcaster(fn: Callable[[str, dict], None] | None) -> None:
    global _broadcaster
    _broadcaster = fn


def start(thread_id: str) -> bool:
    """Start watching the trusted root for `thread_id`. No-op without watchdog."""
    global _active_observer, _active_thread_id
    if not _HAS_WATCHDOG:
        return False
    stop()
    root = get_trusted_root()

    pending: dict[str, tuple[float, str]] = {}
    pending_lock = threading.Lock()

    def _emit(path: str, kind: str) -> None:
        if _broadcaster is None:
            return
        try:
            _broadcaster("fs/changed", {"thread_id": thread_id, "path": path, "kind": kind})
        except Exception:
            pass

    def _flush() -> None:
        while True:
            time.sleep(_DEBOUNCE_S)
            now = time.time()
            with pending_lock:
                ready = [(p, k) for p, (t, k) in pending.items() if now - t >= _DEBOUNCE_S]
                for p, k in ready:
                    pending.pop(p, None)
            for p, k in ready:
                _emit(p, k)

    flusher = threading.Thread(target=_flush, daemon=True, name="omni-fs-flush")
    flusher.start()

    class _Handler(FileSystemEventHandler):
        def _record(self, event: FileSystemEvent) -> None:
            if event.is_directory:
                return
            name = Path(event.src_path).name
            if name.startswith(".") or name in _DEFAULT_SKIP_DIRS:
                return
            kind = {1: "created", 2: "modified", 3: "deleted",
                    4: "moved"}.get(getattr(event, "event_type", None)
                                    and {"created": 1, "modified": 2,
                                         "deleted": 3, "moved": 4}.get(event.event_type, 2),
                                    2)
            try:
                rel = str(Path(event.src_path).resolve().relative_to(root)).replace("\\", "/")
            except Exception:
                return
            with pending_lock:
                pending[rel] = (time.time(), kind)

        on_created = _record
        on_modified = _record
        on_deleted = _record
        on_moved = _record

    observer = Observer()
    observer.schedule(_Handler(), str(root), recursive=True)
    observer.daemon = True
    observer.start()
    _active_observer = observer
    _active_thread_id = thread_id
    return True


def stop() -> None:
    global _active_observer, _active_thread_id
    if _active_observer is not None:
        try:
            _active_observer.stop()
            _active_observer.join(timeout=2)
        except Exception:
            pass
    _active_observer = None
    _active_thread_id = None


def status() -> dict:
    return {
        "watchdog_available": _HAS_WATCHDOG,
        "active": _active_thread_id,
    }
