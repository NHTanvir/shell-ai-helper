"""[E]xecute, [D]escribe, [A]bort. High risk needs the word `yes`. Nothing runs without a person at a terminal."""

from __future__ import annotations

import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass

from .context import detect_shell
from .risk import HIGH, MEDIUM, Risk

RED, YELLOW, RESET = "\033[31m", "\033[33m", "\033[0m"


@dataclass
class Choice:
    action: str  # execute | describe | abort | dry-run


def banner(cmd: str, risk: Risk, color: bool) -> str:
    c = RED if risk.level == HIGH else YELLOW if risk.level == MEDIUM else ""
    r = RESET if c and color else ""
    c = c if color else ""
    head = f"{c}{cmd}{r}"
    if risk.level != "low":
        head += f"\n{c}{risk.level.upper()} RISK: {'; '.join(risk.reasons)}{r}"
    return head


def ask(
    cmd: str, risk: Risk, read: Callable[[str], str] = input, out: Callable[[str], None] = print, color: bool = False
) -> Choice:
    out(banner(cmd, risk, color))
    options = "[E]xecute, [D]escribe, [A]bort" + (", dry-[R]un" if risk.dry_run else "")
    while True:
        a = read(f"{options}: ").strip().lower()
        if a in ("a", "abort", "n", "q", ""):
            return Choice("abort")
        if a in ("d", "describe"):
            return Choice("describe")
        if a in ("r", "dry-run") and risk.dry_run:
            return Choice("dry-run")
        if a in ("e", "execute"):
            if risk.level != HIGH:
                return Choice("execute")
            if read("This is high risk. Type 'yes' to run it: ").strip() == "yes":
                return Choice("execute")
            out("not confirmed")
            return Choice("abort")


def run_command(cmd: str, shell: str | None = None) -> int:
    """Through the user's own shell, as an argv list (the command text is the only shell input)."""
    sh = shell or detect_shell()
    if sh == "powershell":
        argv = ["powershell", "-NoProfile", "-Command", cmd]
    elif sh == "cmd":
        argv = ["cmd", "/c", cmd]
    else:
        argv = [sh if sh in ("bash", "zsh", "fish", "ksh", "dash") else "sh", "-c", cmd]
    try:
        return subprocess.run(argv, check=False).returncode
    except FileNotFoundError:
        print(f"error: the shell '{argv[0]}' was not found", file=sys.stderr)
        return 127
