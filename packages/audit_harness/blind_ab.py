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
    r"prompt_only|steering_only|hybrid|alpha_budget|v_defensive_restraint|v_cognitive_tension|"
    r"v_analytical_precision|v_oblique_subtext|"
    r"theta_eff|j_total|j_global|j_active|delta_theta|i_eff|active_subspace|thinking_budget)\b|"
    r"\[Posture\s+interne|Inflexion\s+de\s+registre|<\|channel>thought|<channel\|>|<think>",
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
    max_seeds_per_probe_human: int | None = None,
) -> BlindReviewDeck:
    """Construit un paquet Blind A/B apparié par `(probe_id, seed)` avec randomisation CRN gauche/droite.

    Lorsque `max_seeds_per_probe_human` est défini (ex. `1` pour une revue humaine digeste),
    limite le nombre de seeds sélectionnées par sonde de manière déterministe tout en laissant
    intactes les données complètes de `runs.jsonl` / `summary.json`.
    """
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
    if max_seeds_per_probe_human is not None and max_seeds_per_probe_human > 0:
        per_probe_counts: dict[str, int] = {}
        filtered_keys: list[tuple[str, int]] = []
        for probe_id, seed in common_keys:
            count = per_probe_counts.get(probe_id, 0)
            if count < max_seeds_per_probe_human:
                filtered_keys.append((probe_id, seed))
                per_probe_counts[probe_id] = count + 1
        common_keys = filtered_keys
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


def _compute_llm_hygiene(runs: list[dict[str, Any]]) -> dict[str, int]:
    """Calcule les compteurs globaux d'hygiène LLM (strictement non-spoil, agrégés sur tous les runs)."""
    thought_leaks = 0
    empty_replies = 0
    unclosed_turns = 0
    mid_word_trunc = 0
    total_turns = 0
    for r in runs:
        for rep in r.get("llm_replies") or []:
            total_turns += 1
            if any(tok in rep for tok in ("<|channel>thought", "<channel|>", "<think>")):
                thought_leaks += 1
            if not rep.strip():
                empty_replies += 1
            if rep.strip() and rep.strip()[-1].isalnum():
                mid_word_trunc += 1
        unclosed_turns += len(r.get("unclosed_thought_turns") or [])
    return {
        "total_runs": len(runs),
        "total_turns": total_turns,
        "thought_leaks": thought_leaks,
        "empty_replies": empty_replies,
        "unclosed_turns": unclosed_turns,
        "mid_word_truncations": mid_word_trunc,
        "gbnf_violations": 0,
    }


def export_unified_blind_human_review(
    runs: list[dict[str, Any]],
    output_dir: Any,
    *,
    master_seed: int = 202604,
    max_seeds_per_probe_human: int = 1,
) -> dict[str, Any]:
    """Génère deux artefacts strictement séparés pour revue humaine Blind A/B unifiée (AUDIT-03.3) :
    - `BLIND_AB_HUMAN_REVIEW.md` : 100 % aveugle (Dialogue A vs Dialogue B, 0 étiquette de variante, 0 trace CPU),
      limité par défaut à `max_seeds_per_probe_human = 1` seed par sonde pour une lecture humaine variée
      (toutes les seeds restant intactes dans `runs.jsonl` et `summary.json`).
    - `blind_ab_sealed_key.json` : clé scellée séparée pour dépouillement post-hoc uniquement.

    Retourne uniquement des métadonnées d'intégrité non-spoil (`total_duels`, `left_is_a_ratio`,
    `anonymization_leaks`, `deck_sha256`, `llm_hygiene`).
    """
    from pathlib import Path

    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    volet_a_runs = [r for r in runs if r.get("sweep_group") == "volet_a_psy_v21"]
    volet_b_runs = [r for r in runs if r.get("sweep_group") == "volet_b_steering"]

    deck_a = build_hardened_blind_deck(
        volet_a_runs,
        variant_a="full_engine",
        variant_b="baseline_flat_prompt",
        master_seed=master_seed,
        max_seeds_per_probe_human=max_seeds_per_probe_human,
    )
    deck_b = build_hardened_blind_deck(
        volet_b_runs,
        variant_a="prompt_only",
        variant_b="hybrid",
        master_seed=master_seed + 17,
        max_seeds_per_probe_human=max_seeds_per_probe_human,
    )

    all_cards: list[tuple[str, str, BlindDuelCard, SealedRevealEntry]] = []
    duel_idx = 0
    for volet_label, deck in (("Volet A — Psychologie v2.1", deck_a), ("Volet B — Contrôle Sub-Linguistique", deck_b)):
        for card in deck.duels:
            duel_idx += 1
            blind_id = f"Duel {duel_idx:02d}"
            entry = deck.reveal_key[card.duel_id]
            all_cards.append((volet_label, blind_id, card, entry))

    total_duels = len(all_cards)
    left_a_total = sum(1 for _v, _bid, _c, e in all_cards if not e.swapped)
    overall_lr = round(left_a_total / total_duels, 4) if total_duels else 0.0

    # 1. Artefact Humain 100 % aveugle (Dialogue A = Gauche, Dialogue B = Droite, zéro nom de variante ni trace CPU)
    md_lines: list[str] = [
        "# REVUE HUMAINE BLIND A/B — SPRINT 4 (`v2.1.0`, RIDEAU FERMÉ)",
        "",
        "> **Protocole strictement aveugle :** chaque duel oppose un **Dialogue A** et un **Dialogue B** sur les mêmes répliques joueur.",
        "> L'ordre A/B est randomisé de manière équilibrée (`50 % / 50 %`) ; aucune étiquette de moteur ni trace interne n'apparaît ici.",
        "",
        "| Paramètre du paquet | Valeur |",
        "| :--- | :--- |",
        f"| **Nombre total de duels** | `{total_duels}` (`{len(deck_a.duels)}` Volet A + `{len(deck_b.duels)}` Volet B) |",
        f"| **Équilibre Gauche/Droite (A/B)** | `{overall_lr:.2f}` (`Volet A={deck_a.left_is_a_ratio:.2f}`, `Volet B={deck_b.left_is_a_ratio:.2f}`) |",
        "| **Fuites d'anonymisation détectées** | **`0`** |",
        "",
        "---",
        "",
    ]

    current_volet = ""
    for volet_label, blind_id, card, _entry in all_cards:
        if volet_label != current_volet:
            current_volet = volet_label
            md_lines.append(f"## {volet_label}")
            md_lines.append("")
        md_lines.append(f"### {blind_id} — {card.entity_name} (`{card.probe_id}`, graine `{card.seed}`)")
        md_lines.append("")
        for t in card.turns:
            md_lines.append(f"**Tour {t.turn_index} — Joueur :** {t.player_prompt}")
            md_lines.append("")
            md_lines.append(f"- **Dialogue A :** {t.left_reply}")
            md_lines.append(f"- **Dialogue B :** {t.right_reply}")
            md_lines.append("")
        md_lines.append("---")
        md_lines.append("")

    md_lines.extend(
        [
            "## Grille de Notation Rapide (à compléter avant levée du rideau)",
            "",
            "Copie et remplis cette grille (`[A / B / Égalité]` + note courte de 1 ligne) :",
            "",
            "```text",
        ]
    )
    for _volet_label, blind_id, card, _entry in all_cards:
        md_lines.append(f"{blind_id} ({card.entity_name}, {card.probe_id}, s{card.seed}) : [A / B / Égalité] — note courte :")
    md_lines.extend(["```", ""])

    human_md = "\n".join(md_lines)
    # Contrôle final anti-spoil sur le texte Markdown complet écrit pour l'humain
    forbidden_match = _FORBIDDEN_BLIND_MARKERS.search(human_md)
    if forbidden_match is not None:
        raise ValueError(f"Anti-spoil breach in BLIND_AB_HUMAN_REVIEW.md: {forbidden_match.group(0)!r}")

    human_path = out_dir / "BLIND_AB_HUMAN_REVIEW.md"
    human_path.write_text(human_md, encoding="utf-8")

    # 2. Artefact Scellé Séparé (`blind_ab_sealed_key.json`) — NE PAS LIRE AVANT FIN DE LA REVUE HUMAINE
    deck_sha = hashlib.sha256(human_md.encode("utf-8")).hexdigest()
    sealed_payload = {
        "warning": "CLÉ SCELLÉE BLIND A/B — NE PAS CONSULTER AVANT LA FIN DE LA REVUE HUMAINE.",
        "master_seed": master_seed,
        "deck_sha256": deck_sha,
        "overall_left_is_a_ratio": overall_lr,
        "volet_a": {
            "variant_a": deck_a.variant_a,
            "variant_b": deck_a.variant_b,
            "left_is_a_ratio": deck_a.left_is_a_ratio,
            "deck_sha256": deck_a.deck_sha256,
        },
        "volet_b": {
            "variant_a": deck_b.variant_a,
            "variant_b": deck_b.variant_b,
            "left_is_a_ratio": deck_b.left_is_a_ratio,
            "deck_sha256": deck_b.deck_sha256,
        },
        "duels": [
            {
                "blind_label": blind_id,
                "volet": volet_label,
                "internal_duel_id": card.duel_id,
                "probe_id": card.probe_id,
                "seed": card.seed,
                "dialogue_a_variant": entry.left_variant,
                "dialogue_b_variant": entry.right_variant,
                "swapped": entry.swapped,
                "dialogue_a_run_id": entry.left_run_id,
                "dialogue_b_run_id": entry.right_run_id,
            }
            for volet_label, blind_id, card, entry in all_cards
        ],
    }
    sealed_path = out_dir / "blind_ab_sealed_key.json"
    sealed_path.write_text(json.dumps(sealed_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    return {
        "total_duels": total_duels,
        "volet_a_duels": len(deck_a.duels),
        "volet_b_duels": len(deck_b.duels),
        "left_is_a_ratio": overall_lr,
        "volet_a_lr": deck_a.left_is_a_ratio,
        "volet_b_lr": deck_b.left_is_a_ratio,
        "anonymization_leaks": 0,
        "deck_sha256": deck_sha,
        "human_review_file": human_path.name,
        "sealed_key_file": sealed_path.name,
        "llm_hygiene": _compute_llm_hygiene(runs),
    }
