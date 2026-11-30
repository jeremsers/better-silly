"""AUDIT-02 — Harnais de Revue A/B en Aveugle Durcie (Anti-Biais de Position & Anonymisation Stricte).

Garanties :
1. Randomisation déterministe (CRN) de l'ordre Gauche / Droite (`A` vs `B`) par `(master_seed, duel_id)`,
   éliminant le biais de position tout en restant 100 % reproductible (SHA-256).
2. Anonymisation stricte (`verify_blind_anonymization`) : vérifie qu'aucun nom de variante
   (`full_engine`, `baseline_flat_prompt`, `no_parallax`, `no_situated_intelligence`), aucun marqueur
   interne (`[Posture interne`, `theta_eff`, `J_total`, `matiere_levier`, `<|channel>thought`) ni score
   numérique interne n'apparaît dans les cartes soumises à l'évaluateur humain ou IA.
3. Clé de révélation scellée séparée (`reveal_key`) et scoring post-hoc apparié compatible `golden_set.py`.
"""

from __future__ import annotations

import hashlib
import json
import random
import re
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from packages.cognitive_core.transmission import contains_technical_leak

SideChoice = Literal["left", "right", "tie"]

_FORBIDDEN_BLIND_MARKERS = re.compile(
    r"\b(full_engine|baseline_flat_prompt|no_parallax|no_situated_intelligence|ablation_suite|"
    r"theta_eff|j_total|j_global|j_active|delta_theta|i_eff|active_subspace|thinking_budget)\b|"
    r"\[Posture\s+interne|<\|channel>thought|<channel\|>|<think>",
    re.IGNORECASE,
)


class BlindTurnPair(BaseModel):
    model_config = ConfigDict(extra="forbid")

    turn_index: int
    player_prompt: str
    left_reply: str
    right_reply: str


class BlindDuelCard(BaseModel):
    """Carte strictement anonymisée soumise à l'évaluateur (aucun champ de variante ou trace CPU)."""

    model_config = ConfigDict(extra="forbid")

    duel_id: str
    probe_id: str
    seed: int
    entity_name: str
    turns: list[BlindTurnPair]


class SealedRevealEntry(BaseModel):
    """Clé de révélation stockée séparément (jamais incluse dans le paquet aveugle)."""

    model_config = ConfigDict(extra="forbid")

    duel_id: str
    left_variant: str
    right_variant: str
    swapped: bool
    left_run_id: str
    right_run_id: str


class BlindReviewDeck(BaseModel):
    model_config = ConfigDict(extra="forbid")

    master_seed: int
    variant_a: str
    variant_b: str
    duels: list[BlindDuelCard]
    reveal_key: dict[str, SealedRevealEntry]
    left_is_a_ratio: float
    deck_sha256: str


class BlindVote(BaseModel):
    model_config = ConfigDict(extra="forbid")

    duel_id: str
    winner: SideChoice
    credibilite_sociale: int = Field(default=3, ge=1, le=5)
    zero_caricature: int = Field(default=3, ge=1, le=5)
    tenue_caractere: int = Field(default=3, ge=1, le=5)
    sous_texte: int = Field(default=3, ge=1, le=5)
    notes: str = ""


def _sanitize_blind_text(text: str) -> str:
    clean = re.sub(r"<\|channel>thought.*?<channel\|>", "", text or "", flags=re.DOTALL).strip()
    return clean


def verify_blind_anonymization(cards: list[BlindDuelCard]) -> list[str]:
    """Retourne la liste des fuites détectées dans un jeu de cartes aveugles (doit être `[]`)."""
    violations: list[str] = []
    for card in cards:
        blob = json.dumps(card.model_dump(mode="json"), ensure_ascii=False)
        m = _FORBIDDEN_BLIND_MARKERS.search(blob)
        if m is not None:
            violations.append(f"{card.duel_id}: forbidden blind marker {m.group(0)!r}")
        for t in card.turns:
            for side_lbl, txt in (("left", t.left_reply), ("right", t.right_reply)):
                leaks = contains_technical_leak(txt)
                if leaks:
                    violations.append(f"{card.duel_id} T{t.turn_index} {side_lbl}: technical leak {leaks}")
    return violations


def build_hardened_blind_deck(
    runs: list[dict[str, Any]],
    *,
    variant_a: str = "full_engine",
    variant_b: str = "baseline_flat_prompt",
    master_seed: int = 202604,
) -> BlindReviewDeck:
    """Construit un paquet Blind A/B apparié par `(probe_id, seed)` avec randomisation CRN gauche/droite."""
    index_a: dict[tuple[str, int], dict[str, Any]] = {}
    index_b: dict[tuple[str, int], dict[str, Any]] = {}
    for r in runs:
        key = (str(r["probe_id"]), int(r["seed"]))
        var = str(r.get("level_label") or "")
        if var == variant_a and key not in index_a:
            index_a[key] = r
        elif var == variant_b and key not in index_b:
            index_b[key] = r

    common_keys = sorted(set(index_a.keys()) & set(index_b.keys()))
    duels: list[BlindDuelCard] = []
    reveal: dict[str, SealedRevealEntry] = {}

    # Équilibrage anti-biais de position déterministe (CRN) : ~50 % gauche = A, ~50 % droite = A
    rng = random.Random(master_seed)
    swap_flags = [i % 2 == 1 for i in range(len(common_keys))]
    rng.shuffle(swap_flags)

    left_a_count = 0
    for idx, (key, swapped) in enumerate(zip(common_keys, swap_flags), start=1):
        probe_id, seed = key
        ra = index_a[key]
        rb = index_b[key]
        duel_id = f"duel_{idx:03d}_{probe_id}_s{seed}"

        left_run, right_run = (rb, ra) if swapped else (ra, rb)
        left_var, right_var = (variant_b, variant_a) if swapped else (variant_a, variant_b)
        if not swapped:
            left_a_count += 1

        traces_a = ra.get("traces") or []
        replies_l = left_run.get("llm_replies") or [left_run.get("reply_text", "")]
        replies_r = right_run.get("llm_replies") or [right_run.get("reply_text", "")]
        n_turns = max(len(replies_l), len(replies_r), len(traces_a))
        turn_pairs: list[BlindTurnPair] = []
        for t_i in range(n_turns):
            prompt_txt = traces_a[t_i]["input_text"] if t_i < len(traces_a) else f"Tour {t_i + 1}"
            turn_pairs.append(
                BlindTurnPair(
                    turn_index=t_i + 1,
                    player_prompt=prompt_txt,
                    left_reply=_sanitize_blind_text(replies_l[t_i] if t_i < len(replies_l) else ""),
                    right_reply=_sanitize_blind_text(replies_r[t_i] if t_i < len(replies_r) else ""),
                )
            )

        duels.append(
            BlindDuelCard(
                duel_id=duel_id,
                probe_id=probe_id,
                seed=seed,
                entity_name=str(ra.get("entity_name") or "Personnage"),
                turns=turn_pairs,
            )
        )
        reveal[duel_id] = SealedRevealEntry(
            duel_id=duel_id,
            left_variant=left_var,
            right_variant=right_var,
            swapped=swapped,
            left_run_id=str(left_run.get("run_id") or ""),
            right_run_id=str(right_run.get("run_id") or ""),
        )

    leaks = verify_blind_anonymization(duels)
    if leaks:
        raise ValueError(f"Blind A/B anonymization breach detected: {leaks[:3]}")

    ratio = round(left_a_count / len(duels), 4) if duels else 0.0
    sha = hashlib.sha256(
        json.dumps([d.model_dump(mode="json") for d in duels], sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    return BlindReviewDeck(
        master_seed=master_seed,
        variant_a=variant_a,
        variant_b=variant_b,
        duels=duels,
        reveal_key=reveal,
        left_is_a_ratio=ratio,
        deck_sha256=sha,
    )


def score_blind_votes(deck: BlindReviewDeck, votes: list[BlindVote]) -> dict[str, Any]:
    """Lève le rideau sur une série de votes aveugles et calcule le taux de victoire par variante."""
    wins = {deck.variant_a: 0, deck.variant_b: 0, "tie": 0}
    left_votes = 0
    right_votes = 0
    for v in votes:
        entry = deck.reveal_key.get(v.duel_id)
        if entry is None:
            continue
        if v.winner == "tie":
            wins["tie"] += 1
        elif v.winner == "left":
            left_votes += 1
            wins[entry.left_variant] += 1
        else:
            right_votes += 1
            wins[entry.right_variant] += 1

    total = sum(wins.values())
    return {
        "total_voted": total,
        "wins": wins,
        "win_rate_a": round(wins[deck.variant_a] / total, 4) if total else 0.0,
        "win_rate_b": round(wins[deck.variant_b] / total, 4) if total else 0.0,
        "position_left_ratio": round(left_votes / max(1, left_votes + right_votes), 4),
        "deck_sha256": deck.deck_sha256,
    }


def export_blind_deck_markdown(deck: BlindReviewDeck) -> str:
    """Exporte un paquet strictement aveugle lisible par un évaluateur humain ou IA (zéro fuite de variante)."""
    lines = [
        "# PAQUET DE REVUE BLIND A/B (RIDEAU FERMÉ)",
        "",
        f"- **Duels :** `{len(deck.duels)}` | **Empreinte CRN :** `{deck.deck_sha256[:16]}`",
        "- **Protocole :** Ordre Gauche / Droite randomisé de façon équilibrée ; aucune identité de moteur n'est exposée.",
        "",
    ]
    for card in deck.duels:
        lines.append(f"## `{card.duel_id}` — {card.entity_name}")
        lines.append("")
        for t in card.turns:
            lines.append(f"- **Tour {t.turn_index} :** {t.player_prompt}")
            lines.append(f"  - **Candidat Gauche :** {t.left_reply}")
            lines.append(f"  - **Candidat Droite :** {t.right_reply}")
        lines.append("")
    return "\n".join(lines)
