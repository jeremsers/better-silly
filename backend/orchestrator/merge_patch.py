"""JSON Merge Patch (RFC 7396) et invariant « collections mutables = dictionnaires »."""

from __future__ import annotations

import copy
from typing import Any

from backend.models.dag import find_list_paths


def apply_merge_patch(target: Any, patch: Any) -> Any:
    """Applique `patch` à `target` selon RFC 7396 (sans muter les arguments)."""
    if not isinstance(patch, dict):
        return copy.deepcopy(patch)
    result = copy.deepcopy(target) if isinstance(target, dict) else {}
    for key, value in patch.items():
        if value is None:
            result.pop(key, None)
        else:
            result[key] = apply_merge_patch(result.get(key), value)
    return result


def assert_list_free(value: Any, root: str = "$") -> None:
    paths = find_list_paths(value, root)
    if paths:
        raise ValueError(f"mutable collections must be key-value dicts, never arrays (RFC 7396): {', '.join(paths)}")


def effective_world_state(world_state: dict[str, Any]) -> dict[str, Any]:
    """Vue effective : `entities` surchargées par `entities_overrides` (X-Ray), sans la clé d'overrides."""
    effective = {k: v for k, v in world_state.items() if k != "entities_overrides"}
    effective["entities"] = apply_merge_patch(world_state.get("entities", {}), world_state.get("entities_overrides", {}))
    return effective
