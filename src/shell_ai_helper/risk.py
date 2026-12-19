"""Deterministic risk rules. Nothing here asks a model: the same command always gets the same colour."""

from __future__ import annotations

import re
from dataclasses import dataclass

LOW, MEDIUM, HIGH = "low", "medium", "high"


@dataclass
class Risk:
    level: str
    reasons: list[str]
    dry_run: str | None = None


RULES: list[tuple[str, str, re.Pattern[str]]] = [
    (
        HIGH,
        "deletes recursively from the root, your home folder or everything here",
        re.compile(
            r"\brm\s+(?:-[a-zA-Z]*\s+)*-[a-zA-Z]*[rR][a-zA-Z]*[fF]?\s+(?:--no-preserve-root\s+)?(?:/|~|\$HOME|\*|\.)(?:\s|$|/\*)|\brm\s+(?:-[a-zA-Z]*\s+)*-[a-zA-Z]*[fF][a-zA-Z]*[rR][a-zA-Z]*\s+(?:/|~|\$HOME|\*)(?:\s|$)|--no-preserve-root"
        ),
    ),
    (HIGH, "writes straight to a disk device", re.compile(r"\bdd\b[^|;&]*\bof=/dev/|>\s*/dev/(?:sd|nvme|hd|disk)")),
    (
        HIGH,
        "creates a filesystem (erases the device)",
        re.compile(r"\bmkfs(?:\.\w+)?\b|\bwipefs\b|\bformat\s+[a-zA-Z]:", re.I),
    ),
    (
        HIGH,
        "runs a download straight in a shell",
        re.compile(
            r"\b(?:curl|wget)\b[^|;&]*\|\s*(?:sudo\s+)?(?:ba|z|da|k)?sh\b|\biex\s*\(?\s*(?:iwr|irm|invoke-webrequest|invoke-restmethod)",
            re.I,
        ),
    ),
    (
        HIGH,
        "makes everything world-writable",
        re.compile(r"\bchmod\s+(?:-[a-zA-Z]+\s+)*-?R?\s*0?777\b|\bchmod\s+-R\s+[0-7]*7\s+/"),
    ),
    (
        HIGH,
        "force-pushes over remote history",
        re.compile(r"\bgit\s+push\b[^|;&]*(?:--force\b|--force-with-lease\b|\s-f\b|\s\+\w)"),
    ),
    (
        HIGH,
        "writes under /etc or another system folder",
        re.compile(
            r"(?:>>?|\btee\b(?:\s+-a)?)\s*/(?:etc|boot|usr|bin|sbin|lib)/|\b(?:mv|cp|rm|sed\s+-i)\b[^|;&]*\s/(?:etc|boot|usr|bin|sbin)/"
        ),
    ),
    (HIGH, "is a fork bomb", re.compile(r":\(\)\s*\{\s*:\s*\|\s*:&\s*\}\s*;\s*:")),
    (
        HIGH,
        "deletes a whole drive or folder tree on Windows",
        re.compile(
            r"\bRemove-Item\b[^|;&]*-Recurse[^|;&]*(?:[A-Za-z]:\\\s|[A-Za-z]:\\\*|\\\*)|\bdel\s+/[sq][^|;&]*[A-Za-z]:\\|\brmdir\s+/s\s+/q\s+[A-Za-z]:\\",
            re.I,
        ),
    ),
    (MEDIUM, "runs with administrator rights", re.compile(r"(?:^|[|;&]\s*)(?:sudo|doas|runas)\b")),
    (
        MEDIUM,
        "deletes recursively",
        re.compile(r"\brm\s+(?:-[a-zA-Z]*\s+)*-[a-zA-Z]*[rR]\b|\bRemove-Item\b[^|;&]*-Recurse", re.I),
    ),
    (
        MEDIUM,
        "discards uncommitted work",
        re.compile(r"\bgit\s+(?:reset\s+--hard|clean\s+-[a-zA-Z]*f|checkout\s+--\s+\.|restore\s+\.)"),
    ),
    (
        MEDIUM,
        "changes ownership or permissions recursively",
        re.compile(r"\b(?:chmod|chown|chgrp)\s+(?:-[a-zA-Z]+\s+)*-[a-zA-Z]*R"),
    ),
    (MEDIUM, "kills processes hard", re.compile(r"\bkill\s+-9\b|\bkillall\b|\bpkill\b|\bTaskkill\b[^|;&]*/F", re.I)),
    (
        MEDIUM,
        "removes containers, images or volumes",
        re.compile(r"\bdocker\s+(?:system\s+prune|volume\s+rm|rm\s+-f|rmi\s+-f)|\bkubectl\s+delete\b"),
    ),
    (
        MEDIUM,
        "drops data in a database",
        re.compile(r"\b(?:DROP\s+(?:TABLE|DATABASE)|TRUNCATE\s+TABLE|DELETE\s+FROM)\b", re.I),
    ),
]


def dry_run_variant(cmd: str) -> str | None:
    """A harmless preview of the same command, when one exists."""
    if re.match(r"\s*rsync\b", cmd) and not re.search(r"\s(?:-\w*n\w*|--dry-run)\b", cmd):
        return re.sub(r"^\s*rsync\b", "rsync -n", cmd, count=1)
    if m := re.match(r"\s*git\s+clean\s+(-\w*f\w*)", cmd):
        return cmd.replace(m.group(1), m.group(1).replace("f", "n"), 1)
    if re.search(r"\bRemove-Item\b", cmd, re.I) and "-WhatIf" not in cmd:
        return cmd + " -WhatIf"
    if re.match(r"\s*(?:rm|mv|cp)\s", cmd) and not re.search(r"[|;&]", cmd):
        return "echo would run: " + cmd
    return None


def assess(cmd: str) -> Risk:
    reasons: list[str] = []
    level = LOW
    for lv, why, rx in RULES:
        if rx.search(cmd):
            reasons.append(why)
            if lv == HIGH or (lv == MEDIUM and level == LOW):
                level = lv
    return Risk(level, list(dict.fromkeys(reasons)), dry_run_variant(cmd) if level != LOW else None)
