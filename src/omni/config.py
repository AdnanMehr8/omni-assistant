"""Configuration loader for OMNI-ASSISTANT.

Resolves settings from (in order, later wins):
  1. defaults baked into this module
  2. config/*.yaml files
  3. .env file
  4. process env

The resolved settings are exposed as `Settings` (a pydantic model) and as a
`get_settings()` lru_cache singleton.
"""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, Field

# Project root is the directory containing `pyproject.toml`.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = PROJECT_ROOT / "config"
DATA_DIR = PROJECT_ROOT / "data"


# ----------------------------------------------------------------------------- 
# Pydantic settings model
# -----------------------------------------------------------------------------

class FeatureFlags(BaseModel):
    live: bool = False
    ros: bool = False
    rdt: bool = False
    openclaw: bool = False
    with_scheduler: bool = False


class StorageSettings(BaseModel):
    db_path: Path = DATA_DIR / "omni.db"
    chroma_path: Path = DATA_DIR / "chroma"
    data_dir: Path = DATA_DIR


class DaemonSettings(BaseModel):
    host: str = "127.0.0.1"
    port: int = 8000
    log_level: str = "INFO"
    frontend_origin: str = "http://localhost:5173"
    static_dir: Path | None = None


class RedisSettings(BaseModel):
    url: str = "redis://127.0.0.1:6379/0"
    broker_url: str = "redis://127.0.0.1:6379/0"
    result_backend: str = "redis://127.0.0.1:6379/1"


class RoboticsSettings(BaseModel):
    default_arm: str = "two_link"
    default_base: str = "differential_drive"
    grid_resolution_m: float = 0.05
    dt_s: float = 0.1
    rdt_checkpoint_path: str | None = None
    rdt_device: str = "cuda"
    ros_domain_id: int = 0


class Settings(BaseModel):
    flags: FeatureFlags = Field(default_factory=FeatureFlags)
    storage: StorageSettings = Field(default_factory=StorageSettings)
    daemon: DaemonSettings = Field(default_factory=DaemonSettings)
    redis: RedisSettings = Field(default_factory=RedisSettings)
    robotics: RoboticsSettings = Field(default_factory=RoboticsSettings)
    provider_keys: dict[str, str | None] = Field(default_factory=dict)
    providers_raw: list[dict[str, Any]] = Field(default_factory=list)
    routing_matrix: dict[str, dict[str, Any]] = Field(default_factory=dict)
    jobs_schedule: dict[str, Any] = Field(default_factory=dict)


# -----------------------------------------------------------------------------
# Loaders
# -----------------------------------------------------------------------------

def _yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _bool(s: str | None) -> bool:
    return str(s or "0").lower() in ("1", "true", "yes", "on")


def _resolve() -> Settings:
    # Load .env from project root (no-op if absent)
    load_dotenv(PROJECT_ROOT / ".env", override=False)

    providers_doc = _yaml(CONFIG_DIR / "providers.yaml")
    matrix_doc = _yaml(CONFIG_DIR / "routing_matrix.yaml")
    jobs_doc = _yaml(CONFIG_DIR / "jobs.yaml")
    robotics_doc = _yaml(CONFIG_DIR / "robotics.yaml")

    # Provider API keys (env_var → value)
    keys: dict[str, str | None] = {}
    for prov in providers_doc.get("providers", []):
        env_name = prov.get("env_key")
        keys[prov["key"]] = os.environ.get(env_name) if env_name else "<mock>"

    s = Settings(
        flags=FeatureFlags(
            live=_bool(os.environ.get("OMNI_LIVE")),
            ros=_bool(os.environ.get("OMNI_ROS")),
            rdt=_bool(os.environ.get("OMNI_RDT")),
            openclaw=_bool(os.environ.get("OMNI_OPENCLAW")),
            with_scheduler=_bool(os.environ.get("OMNI_WITH_SCHEDULER")),
        ),
        storage=StorageSettings(
            db_path=Path(os.environ.get("OMNI_DB_PATH", str(DATA_DIR / "omni.db"))),
            chroma_path=Path(os.environ.get("OMNI_CHROMA_PATH", str(DATA_DIR / "chroma"))),
            data_dir=Path(os.environ.get("OMNI_DATA_DIR", str(DATA_DIR))),
        ),
        daemon=DaemonSettings(
            host=os.environ.get("OMNI_HOST", "127.0.0.1"),
            port=int(os.environ.get("OMNI_PORT", "8000")),
            log_level=os.environ.get("OMNI_LOG_LEVEL", "INFO"),
            frontend_origin=os.environ.get("OMNI_FRONTEND_ORIGIN", "http://localhost:5173"),
            static_dir=Path(os.environ.get("OMNI_STATIC_DIR", "")) if os.environ.get("OMNI_STATIC_DIR") else None,
        ),
        redis=RedisSettings(
            url=os.environ.get("OMNI_REDIS_URL", "redis://127.0.0.1:6379/0"),
            broker_url=os.environ.get("OMNI_CELERY_BROKER_URL", "redis://127.0.0.1:6379/0"),
            result_backend=os.environ.get("OMNI_CELERY_RESULT_BACKEND", "redis://127.0.0.1:6379/1"),
        ),
        robotics=RoboticsSettings(
            default_arm=robotics_doc.get("defaults", {}).get("arm", "two_link"),
            default_base=robotics_doc.get("defaults", {}).get("base", "differential_drive"),
            grid_resolution_m=float(robotics_doc.get("defaults", {}).get("grid_resolution_m", 0.05)),
            dt_s=float(robotics_doc.get("defaults", {}).get("dt_s", 0.1)),
            rdt_checkpoint_path=os.environ.get("RDT_CHECKPOINT_PATH"),
            rdt_device=robotics_doc.get("defaults", {}).get("rdt", {}).get("device", "cuda"),
            ros_domain_id=int(os.environ.get("ROS_DOMAIN_ID", "0")),
        ),
        provider_keys=keys,
        providers_raw=providers_doc.get("providers", []),
        routing_matrix=matrix_doc.get("matrix", {}),
        jobs_schedule=jobs_doc.get("beat_schedule", {}),
    )
    return s


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Cached singleton Settings."""
    return _resolve()


def reload_settings() -> Settings:
    """Force a re-resolve (used by tests)."""
    get_settings.cache_clear()
    return get_settings()


# -----------------------------------------------------------------------------
# Pretty-print helper for `omni --config`
# -----------------------------------------------------------------------------

def print_config_summary(console) -> None:
    s = get_settings()
    from rich.table import Table
    t = Table(title=f"OMNI-ASSISTANT config (resolved)", show_lines=False)
    t.add_column("Key"); t.add_column("Value", overflow="fold")
    rows: list[tuple[str, str]] = [
        ("flags.live", str(s.flags.live)),
        ("flags.ros", str(s.flags.ros)),
        ("flags.rdt", str(s.flags.rdt)),
        ("flags.openclaw", str(s.flags.openclaw)),
        ("storage.db_path", str(s.storage.db_path)),
        ("storage.chroma_path", str(s.storage.chroma_path)),
        ("daemon.host:port", f"{s.daemon.host}:{s.daemon.port}"),
        ("redis.url", s.redis.url),
        ("robotics.default_arm", s.robotics.default_arm),
    ]
    for k, v in rows:
        t.add_row(k, v)
    console.print(t)
