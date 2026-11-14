"""Diff structurel JSON (DAG-04) — itératif : aucune récursion, profondeur d'imbrication arbitraire."""

from __future__ import annotations

from typing import Any, Literal, TypedDict

Op = Literal["added", "removed", "changed"]
_MISSING = object()


class Change(TypedDict):
    path: list[str | int]
    op: Op
    before: Any
    after: Any


def _same_scalar(a: Any, b: Any) -> bool:
    numeric = (int, float)
    if isinstance(a, numeric) and isinstance(b, numeric) and not isinstance(a, bool) and not isinstance(b, bool):
        return a == b  # 1 et 1.0 sont le même nombre JSON
    return type(a) is type(b) and a == b


def json_diff(before: Any, after: Any) -> list[Change]:
    """Liste ordonnée (clés triées, parcours en profondeur) des ajouts, suppressions et modifications.

    Objets comparés clé par clé, tableaux position par position, scalaires par valeur.
    """
    changes: list[Change] = []
    stack: list[tuple[list[str | int], Any, Any]] = [([], before, after)]
    while stack:
        path, a, b = stack.pop()
        if a is _MISSING:
            changes.append({"path": path, "op": "added", "before": None, "after": b})
        elif b is _MISSING:
            changes.append({"path": path, "op": "removed", "before": a, "after": None})
        elif isinstance(a, dict) and isinstance(b, dict):
            keys = sorted(set(a) | set(b), key=str)
            # Empilés en ordre inverse pour dépiler dans l'ordre trié.
            for key in reversed(keys):
                stack.append(([*path, key], a.get(key, _MISSING), b.get(key, _MISSING)))
        elif isinstance(a, list) and isinstance(b, list):
            for index in reversed(range(max(len(a), len(b)))):
                stack.append(([*path, index], a[index] if index < len(a) else _MISSING,
                              b[index] if index < len(b) else _MISSING))
        elif not _same_scalar(a, b):
            changes.append({"path": path, "op": "changed", "before": a, "after": b})
    return changes


def summarize(changes: list[Change]) -> dict[str, int]:
    summary = {"added": 0, "removed": 0, "changed": 0}
    for change in changes:
        summary[change["op"]] += 1
    return summary
