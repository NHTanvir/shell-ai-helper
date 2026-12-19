"""Install the key binding for a shell as one marked block in its rc file. Running it twice changes nothing."""

from __future__ import annotations

import os
import sys
from importlib import resources
from pathlib import Path

START, END = "# >>> shell-ai-helper >>>", "# <<< shell-ai-helper <<<"
FILES = {"bash": "bash.sh", "zsh": "zsh.zsh", "fish": "fish.fish", "powershell": "powershell.ps1"}


def rc_path(shell: str, home: Path | None = None) -> Path:
    h = home or Path.home()
    if shell == "bash":
        return h / ".bashrc"
    if shell == "zsh":
        return Path(os.environ.get("ZDOTDIR") or h) / ".zshrc"
    if shell == "fish":
        return h / ".config" / "fish" / "conf.d" / "shell-ai-helper.fish"
    if shell == "powershell":
        sub = Path("Documents") / "PowerShell" if sys.platform == "win32" else Path(".config") / "powershell"
        return h / sub / "Microsoft.PowerShell_profile.ps1"
    raise ValueError(f"unknown shell '{shell}' (bash, zsh, fish, powershell)")


def block(shell: str) -> str:
    body = (resources.files("shell_ai_helper") / "integrations" / FILES[shell]).read_text(encoding="utf-8").rstrip("\n")
    return f"{START}\n{body}\n{END}\n"


def strip(text: str) -> str:
    if START not in text:
        return text
    a = text.index(START)
    b = text.index(END, a) + len(END)
    return (
        (text[:a].rstrip("\n") + "\n" + text[b:].lstrip("\n")).lstrip("\n")
        if text[:a].strip() or text[b:].strip()
        else ""
    )


def install(shell: str, home: Path | None = None) -> tuple[Path, bool]:
    """(file, changed). An old block is replaced, never duplicated."""
    f = rc_path(shell, home)
    old = f.read_text(encoding="utf-8") if f.exists() else ""
    new = strip(old)
    new = (new.rstrip("\n") + "\n\n" if new.strip() else "") + block(shell)
    if new == old:
        return f, False
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(new, encoding="utf-8")
    return f, True


def uninstall(shell: str, home: Path | None = None) -> tuple[Path, bool]:
    f = rc_path(shell, home)
    if not f.exists():
        return f, False
    old = f.read_text(encoding="utf-8")
    new = strip(old)
    if new == old:
        return f, False
    f.write_text(new, encoding="utf-8")
    return f, True
