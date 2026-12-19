"""What the model needs to get the command right: OS, shell, folder, and optionally what is in it."""

from __future__ import annotations

import os
import platform
from pathlib import Path


def detect_shell(env: dict[str, str] | None = None, system: str | None = None) -> str:
    e = env if env is not None else dict(os.environ)
    sysname = system or platform.system()
    name = Path(e.get("SHELL", "")).name.lower().removesuffix(".exe")
    if name in ("bash", "zsh", "fish", "sh", "dash", "ksh"):
        return name
    if name in ("pwsh", "powershell"):
        return "powershell"
    if sysname == "Windows":
        return "powershell" if e.get("PSModulePath") and not e.get("PROMPT") else "cmd"
    return "bash"


def os_name(system: str | None = None) -> str:
    s = system or platform.system()
    return {"Darwin": "macOS", "Windows": "Windows", "Linux": "Linux"}.get(s, s)


def describe(
    cwd: Path | None = None, with_ls: bool = False, env: dict[str, str] | None = None, system: str | None = None
) -> str:
    here = cwd or Path.cwd()
    out = f"OS: {os_name(system)}\nShell: {detect_shell(env, system)}\nFolder: {here}"
    if with_ls:
        try:
            names = sorted(p.name + ("/" if p.is_dir() else "") for p in here.iterdir())[:30]
            out += "\nFolder contents: " + ", ".join(names)
        except OSError:
            pass
    return out
