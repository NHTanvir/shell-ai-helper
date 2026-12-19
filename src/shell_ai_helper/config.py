"""~/.config/shell-ai-helper/config.toml. Keys come from an environment variable or a command, and are never written anywhere."""

from __future__ import annotations

import os
import subprocess
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


class ConfigError(Exception):
    pass


@dataclass
class Profile:
    name: str
    api: str
    model: str
    base_url: str = ""
    api_key_env: str = ""
    api_key_command: list[str] = field(default_factory=list)
    max_tokens: int = 512
    small: bool = False


@dataclass
class Config:
    profile: Profile
    temperature: float = 0.1
    top_p: float = 1.0


def config_path() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "shell-ai-helper" / "config.toml"


def parse(data: dict[str, Any], chosen: str | None = None, where: str = "config.toml") -> Config:
    known = {"profile", "temperature", "top_p", "profiles"}
    for k in data:
        if k not in known:
            raise ConfigError(f"{where}: unknown key '{k}' (known: {', '.join(sorted(known))})")
    profiles = data.get("profiles") or {}
    name = chosen or data.get("profile") or (next(iter(profiles), None))
    if not name or name not in profiles:
        raise ConfigError(
            f"{where}: no profile '{name}'. Define [profiles.<name>] with api, model and base_url (see the README)."
        )
    p = profiles[name]
    for k in p:
        if k not in {"api", "model", "base_url", "api_key_env", "api_key_command", "max_tokens", "small"}:
            raise ConfigError(f"{where}: [profiles.{name}] unknown key '{k}'")
    if p.get("api") not in ("openai", "anthropic") or not isinstance(p.get("model"), str) or not p["model"]:
        raise ConfigError(f'{where}: [profiles.{name}] needs api = "openai" or "anthropic" and a model')
    cmd = p.get("api_key_command", [])
    if not isinstance(cmd, list) or not all(isinstance(x, str) for x in cmd):
        raise ConfigError(f'{where}: api_key_command must be an argv list, for example ["pass", "show", "openai"]')
    prof = Profile(
        name,
        p["api"],
        p["model"],
        p.get("base_url", ""),
        p.get("api_key_env", ""),
        cmd,
        int(p.get("max_tokens", 512)),
        bool(p.get("small", False)),
    )
    t, tp = data.get("temperature", 0.1), data.get("top_p", 1.0)
    if (
        isinstance(t, bool)
        or not isinstance(t, (int, float))
        or not 0 <= t <= 2
        or isinstance(tp, bool)
        or not isinstance(tp, (int, float))
        or not 0 < tp <= 1
    ):
        raise ConfigError(f"{where}: temperature must be 0 to 2 and top_p above 0 and at most 1")
    return Config(prof, float(t), float(tp))


def load(chosen: str | None = None, path: Path | None = None) -> Config:
    f = path or config_path()
    if not f.exists():
        raise ConfigError(f"{f} not found. Create it; the README shows a profile for Ollama and one for Claude.")
    try:
        return parse(tomllib.loads(f.read_text(encoding="utf-8")), chosen, str(f))
    except tomllib.TOMLDecodeError as error:
        raise ConfigError(f"{f} is not valid TOML: {error}") from error


def api_key(p: Profile) -> str:
    """From the environment, else from running your command (no shell). Never stored. Local servers may need no key."""
    if p.api_key_env and (v := os.environ.get(p.api_key_env)):
        return v
    if p.api_key_command:
        try:
            r = subprocess.run(p.api_key_command, capture_output=True, text=True, check=False, timeout=30)
        except (FileNotFoundError, subprocess.TimeoutExpired) as error:
            raise ConfigError(f"api_key_command failed: {error}") from error
        if r.returncode != 0 or not r.stdout.strip():
            raise ConfigError(f"api_key_command exited with {r.returncode} and no key")
        return r.stdout.strip().splitlines()[0]
    if p.api == "anthropic" or (p.base_url and "localhost" not in p.base_url and "127.0.0.1" not in p.base_url):
        raise ConfigError(f"profile '{p.name}' needs api_key_env or api_key_command")
    return ""
