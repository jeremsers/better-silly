"""Dashboard Exocortex (couche vue Streamlit découplée et testable sans serveur, 0 Mo VRAM) — EXO-01.1."""

from __future__ import annotations

from typing import Any

from packages.schemas.exocortex import CompiledContextResult


def build_dashboard_state(result: CompiledContextResult) -> dict[str, Any]:
    """Construit le modèle de vue sérialisable pour l'UI Streamlit / inspection."""
    return {
        "query": result.query,
        "session_id": result.session_id,
        "cognitive_mode": result.cognitive_mode,
        "k_active": result.k_active,
        "active_axes": list(result.active_axes),
        "selected_note_ids": [n.note_id for n in result.selected_notes],
        "forced_counter_edges": [
            {
                "note_id": e.note_id,
                "via_source_id": e.via_source_id,
                "edge_type": e.edge_type,
                "hops": e.hops,
            }
            for e in result.forced_counter_edges
        ],
        "hot_dissonance": result.hot_dissonance,
        "delta_parallax": result.delta_parallax,
        "in_seam_zone": result.in_seam_zone,
        "seam_hold_active": bool(result.seam_hold and result.seam_hold.active),
        "latency_ms": result.latency_ms,
        "compiled_block": result.compiled_block,
    }


def render_compiled_context_markdown(result: CompiledContextResult) -> str:
    """Rendu Markdown lisible d'une compilation Exocortex."""
    lines = [
        f"### Contexte Topologique — `{result.session_id}` (`{result.cognitive_mode}`, K={result.k_active})",
        "",
        result.compiled_block,
        "",
        f"- **Notes retenues ({len(result.selected_notes)}) :** "
        + ", ".join(f"`{n.note_id}` ({n.source})" for n in result.selected_notes),
        f"- **Contre-arêtes forcées :** `{len(result.forced_counter_edges)}`",
        f"- **Dissonance à chaud :** `{result.hot_dissonance}` · **Parallaxe ΔP :** `{result.delta_parallax:.3f}`",
        f"- **Latence CPU :** `{result.latency_ms:.2f} ms`",
    ]
    if result.seam_hold and result.seam_hold.active:
        lines.append(f"- **Anti-fermeture active :** {'; '.join(result.seam_hold.flip_conditions)}")
    return "\n".join(lines)
