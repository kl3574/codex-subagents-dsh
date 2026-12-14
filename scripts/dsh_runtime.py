"""Resolve the selected npm package and validate the Node ranges shipped by dsh."""
from __future__ import annotations

import json
from pathlib import Path
import re


def package_root(entry: Path) -> Path | None:
    for parent in entry.resolve().parents[:4]:
        manifest = parent / "package.json"
        if not manifest.is_file():
            continue
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(data, dict) and data.get("name") == "@deepseek-ai/dsh":
            return parent
    return None


def node_range(root: Path | None) -> str | None:
    """Old packages and explicit non-npm launchers may not declare engines.node."""
    if root is None or not (root / "package.json").is_file():
        return None
    try:
        manifest = json.loads((root / "package.json").read_text(encoding="utf-8"))
        engines = manifest.get("engines", {})
        if isinstance(engines, dict) and "node" not in engines:
            return None
        value = engines.get("node")
        if isinstance(value, str) and 0 < len(value) <= 128:
            return value.strip()
    except (AttributeError, OSError, ValueError):
        pass
    return ""  # A malformed declaration must never look like an absent one.


def engine_error(version: str, required: str) -> str | None:
    """Accept stable Node matching >=x.y.z or ^x.y.z alternatives, x >= 1.

    Deliberately reject unrecognized future npm syntax rather than guessing a floor.
    Do not copy package metadata into a diagnostic.
    """
    match = re.fullmatch(r"v?(\d{1,9})\.(\d{1,9})\.(\d{1,9})(?:\+[\w.-]+)?", version)
    if not match:
        return "NODE_ENGINE_MISMATCH"
    actual = tuple(map(int, match.groups()))
    accepted = False
    for part in required.split("||"):
        branch = re.fullmatch(r"(>=|\^)\s*([1-9]\d{0,8})\.(\d{1,9})\.(\d{1,9})", part.strip())
        if not branch:
            return "NODE_ENGINE_UNSUPPORTED"
        lower = tuple(map(int, branch.groups()[1:]))
        if actual >= lower and (branch[1] == ">=" or actual[0] == lower[0]):
            accepted = True
    return None if accepted else "NODE_ENGINE_MISMATCH"
