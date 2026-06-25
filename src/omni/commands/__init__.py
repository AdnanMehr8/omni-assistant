"""OMNI command submodules (Typer sub-apps).

Each submodule defines a Typer `app` that is registered under its group name
in `omni.cli`. Heavy imports happen inside the callbacks so a missing optional
dep (e.g. mcp, chromadb) doesn't prevent the rest of the CLI from working.
"""
