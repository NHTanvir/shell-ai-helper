"""One command out of whatever the model said: strip fences and prefixes, reject prose."""

from __future__ import annotations

import re

FENCE = re.compile(r"```[a-zA-Z0-9_-]*\n?(.*?)```", re.S)
PREFIX = re.compile(r"^\s*(?:\$|>|#|PS>|PS [^>]*>|command:|cmd:|bash:|zsh:|fish:|powershell:)\s*", re.I)
CONTINUE = ("\\", "`", "|", "&&", "||", "^")


def looks_like_prose(line: str) -> bool:
    words = line.split()
    return (
        len(words) >= 6
        and line[0].isupper()
        and line.rstrip().endswith((".", "?", "!", ":"))
        and not any(c in line for c in "|><=$")
    )


def extract_command(text: str) -> str | None:
    t = text.strip()
    if m := FENCE.search(t):
        t = m.group(1).strip()
    lines = [PREFIX.sub("", ln).rstrip() for ln in t.splitlines() if ln.strip()]
    if not lines:
        return None
    if len(lines) > 1:
        if not all(ln.endswith(CONTINUE) for ln in lines[:-1]):
            return None
        return " ".join(ln.rstrip("\\") if ln.endswith("\\") else ln for ln in lines)
    cmd = lines[0].strip().strip("`")
    return None if not cmd or looks_like_prose(cmd) else cmd
