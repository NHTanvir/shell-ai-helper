"""A private JSONL log of requests and commands in the state folder, never in /tmp."""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

CAP_BYTES = 512_000


def history_path() -> Path:
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    else:
        base = os.environ.get("XDG_STATE_HOME") or str(Path.home() / ".local" / "state")
    return Path(base) / "shell-ai-helper" / "history.jsonl"


def record(task: str, command: str, risk: str, action: str, path: Path | None = None) -> None:
    f = path or history_path()
    f.parent.mkdir(parents=True, exist_ok=True)
    line = (
        json.dumps(
            {"ts": int(time.time()), "task": task, "command": command, "risk": risk, "action": action},
            ensure_ascii=False,
        )
        + "\n"
    )
    fd = os.open(f, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    with os.fdopen(fd, "a", encoding="utf-8") as fh:
        fh.write(line)
    if sys.platform != "win32":
        os.chmod(f, 0o600)
    if f.stat().st_size > CAP_BYTES:
        lines = f.read_text(encoding="utf-8").splitlines(keepends=True)
        f.write_text("".join(lines[len(lines) // 2 :]), encoding="utf-8")
