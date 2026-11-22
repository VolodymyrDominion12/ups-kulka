#!/usr/bin/env python3
"""Validate the spec-driven workflow files in ``specs/``.

Errors (exit code 1):
  * a spec folder is not named ``NNN-kebab-name`` or reuses a number;
  * ``spec.md``, ``plan.md`` or ``tasks.md`` is missing;
  * ``spec.md`` has no ``Статус:`` line or the status is unknown;
  * status is "реалізовано" while ``tasks.md`` still has open tasks;
  * status is "затверджено"/"в роботі"/"реалізовано" with open questions
    (``ПОТРЕБУЄ УТОЧНЕННЯ``) left in ``spec.md``;
  * the folder is not listed in ``specs/README.md``.

Warnings (errors with ``--strict``):
  * every task is done but the status is not "реалізовано".

Usage: python3 scripts/check_specs.py [--strict]
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPECS = ROOT / "specs"

STATUSES = (
    "чернетка",
    "затверджено",
    "в роботі",
    "реалізовано",
    "відкладено",
    "замінено",
)
NEEDS_CLARITY_FORBIDDEN = {"затверджено", "в роботі", "реалізовано"}
DIR_RE = re.compile(r"^(\d{3})-[a-z0-9]+(?:-[a-z0-9]+)*$")
STATUS_RE = re.compile(r"^Статус:\s*(.+)$", re.MULTILINE)
TASK_RE = re.compile(r"^\s*[-*]\s+\[( |x|X)\]", re.MULTILINE)
OPEN_QUESTION = "ПОТРЕБУЄ УТОЧНЕННЯ"


def parse_status(text: str) -> str | None:
    match = STATUS_RE.search(text)
    if not match:
        return None
    value = match.group(1).strip().lower()
    for status in STATUSES:
        if value.startswith(status):
            return status
    return value


def main(argv: list[str]) -> int:
    strict = "--strict" in argv
    errors: list[str] = []
    warnings: list[str] = []

    index_path = SPECS / "README.md"
    index = index_path.read_text(encoding="utf-8") if index_path.exists() else ""
    if not index:
        errors.append("specs/README.md is missing (spec index)")

    seen: dict[str, str] = {}
    for folder in sorted(p for p in SPECS.iterdir() if p.is_dir()):
        name = folder.name
        match = DIR_RE.match(name)
        if not match:
            errors.append(f"{name}: folder must be named NNN-kebab-name")
            continue
        number = match.group(1)
        if number in seen:
            errors.append(f"{name}: number {number} already used by {seen[number]}")
        seen[number] = name

        missing = [f for f in ("spec.md", "plan.md", "tasks.md") if not (folder / f).exists()]
        if missing:
            errors.append(f"{name}: missing {', '.join(missing)}")
        if index and f"{name}/" not in index:
            errors.append(f"{name}: not listed in specs/README.md")
        if "spec.md" in missing:
            continue

        spec = (folder / "spec.md").read_text(encoding="utf-8")
        status = parse_status(spec)
        if status is None:
            errors.append(f"{name}: spec.md has no 'Статус:' line")
            continue
        if status not in STATUSES:
            errors.append(f"{name}: unknown status '{status}' (allowed: {', '.join(STATUSES)})")
            continue
        if status in NEEDS_CLARITY_FORBIDDEN and OPEN_QUESTION in spec:
            errors.append(f"{name}: status '{status}' but spec.md still has {OPEN_QUESTION}")

        if "tasks.md" in missing:
            continue
        marks = TASK_RE.findall((folder / "tasks.md").read_text(encoding="utf-8"))
        done = sum(1 for m in marks if m.lower() == "x")
        total = len(marks)
        if status == "реалізовано" and done < total:
            errors.append(f"{name}: status 'реалізовано' but tasks {done}/{total} done")
        if total and done == total and status not in {"реалізовано", "замінено"}:
            warnings.append(f"{name}: all {total} tasks done but status is '{status}'")

    for w in warnings:
        print(f"warning: {w}")
    for e in errors:
        print(f"error: {e}")
    failed = bool(errors) or (strict and bool(warnings))
    if not failed:
        print(f"specs OK ({len(seen)} specs)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
