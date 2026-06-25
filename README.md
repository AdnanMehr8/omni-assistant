"""OMNI-ASSISTANT v0.1

A zero-capital multi-modal multi-provider AI assistant framework.

Key features:
  • Capability-based LLM router over 9 free-tier providers (mock-by-default)
  • Token-bucket rate limiter + circuit breaker + health monitor
  • Continuous-learning memory (SQLite+FTS5 + ChromaDB dual-write)
  • Crypto & Security Wizard (DeFi analytics, exploit DB, contract analyzer,
    token safety, crypto primitives catalog)
  • Robotics Control Center (PythonRobotics nav + ModernRobotics math +
    optional ROS2 bridge + optional RDT-1B manipulation policy)
  • Continuous work scheduler (Celery + Redis; cron/interval/ETA; multi-day)
  • Unified daemon exposing JSON-RPC (for OpenClaw/Electron) + REST/WS (web)
  • React/Vite web frontend with 6 panes (Chat/Design/Code/Jobs/Robotics/Crypto)
  • Electron desktop shell wrapping the web UI with native tray/menus/notifications
  • OpenClaw peer-runtime via MCP server (Python mcp SDK)

Setup:
    pip install -e .
    cp .env.example .env          # all flags default off; safe to ignore
    omni --help
    omni chat "explain reentrancy"

Daemon (web + Electron + OpenClaw):
    omni daemon
    # or:  omni daemon --with-scheduler   # also runs Celery worker + beat

Robotics (no ROS, no GPU needed for the simulator):
    omni robot parse "go to the kitchen and find the red cup"
    omni robot run "..." --sim

Crypto:
    omni crypto exploits --root-cause reentrancy
    omni scan --sol path/to/Contract.sol
    omni defi iloss 0.3

OpenClaw peer-runtime:
    python -m omni mcp serve
    # In OpenClaw's config:
    #   mcp_servers: { omni: { command: "python", args: ["-m","omni","mcp","serve"] } }

Heavy / optional subsystems (gated by env flags):
  OMNI_LIVE=1   real LLM provider calls (set provider API keys first)
  OMNI_ROS=1    enable ROS2 robotics bridge (requires ROS2 install)
  OMNI_RDT=1    enable RDT-1B manipulation policy (requires GPU + checkpoint)

See MASTER_TEST_PLAN.md for the full spec, acceptance criteria, and architecture
map (~95 files, ~190 checks).
"""
__version__ = "0.1.0"
