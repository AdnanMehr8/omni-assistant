"""python -m omni entry point.

Wires up Typer and runs the CLI. See `omni.cli` for the command tree.
"""
from __future__ import annotations

import typer

from omni.cli import app


def main() -> None:
    """Console entry: `python -m omni`."""
    try:
        app()
    except SystemExit:
        raise


if __name__ == "__main__":
    main()
