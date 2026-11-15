"""Gardes applicatives partagées par les endpoints qui bifurquent depuis un nœud."""

from __future__ import annotations

from fastapi import HTTPException, Request

from backend.database import Database
from backend.models.dag import Node, NodeState, SidecarStatus


def require_unlocked(db: Database, node_id: str) -> tuple[Node, NodeState]:
    """Nœud source d'un tour, Fork ou Multi-Roll : son état doit être écrit (sidecar non `pending`).

    404 si le nœud n'existe pas ; 409 `SIDECAR_PENDING` tant que le Sidecar n'a pas commité son état.
    """
    node = db.get_node(node_id)
    state = db.get_node_state(node_id)
    if node.sidecar_status is SidecarStatus.PENDING or state is None:
        raise HTTPException(409, detail={
            "code": "SIDECAR_PENDING",
            "message": "node state is still being written by the sidecar: fork, multi-roll and new turns are locked",
            "node_id": node_id,
        })
    return node, state


def forge_guard(request: Request) -> None:
    """409 `FORGE_RUNNING` : llama-server est arrêté le temps d'un « Pause & Forge » (MM-04)."""
    forge = getattr(request.app.state, "forge", None)
    if forge is not None and forge.running:
        raise HTTPException(409, detail={
            "code": "FORGE_RUNNING", "message": "LLM paused: asset generation (Pause & Forge) in progress",
            "job_id": forge.current.id if forge.current else None,
        })
