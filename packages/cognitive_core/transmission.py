"""Couche de Transmission par Synesthésie Relative (`LatentTransmissionProjector`) — TAX-01.5.

Traduit `TurnCognitiveTrace` en un repère d'attention court (cible 25–40 tokens, <= 45 tokens),
incarné, sans décimales brutes, sans identifiants techniques de grille et sans passe LLM amont.

Distinction fondamentale :
- Couleur relative (D4/D6) : régime de contraste DYNAMIQUE entre les K axes co-actifs de S(T).
  Un même axe change de teinte selon l'axe avec lequel il se compose à l'instant T.
- Position (D10) : polarités signées (`++`, `+-`, `--`, `+0`, `-0`) et glissement de parallaxe.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from packages.schemas.cognitive import ActiveAxisEntry, EntityCognitiveState, TurnCognitiveTrace
from packages.schemas.taxonomy import TECHNICAL_LEAK_TOKENS, get_coordinate

_DECIMAL_RE = re.compile(r"(?<![A-Za-zÀ-ÿ_])-?\d+[.,]\d+(?![A-Za-zÀ-ÿ_])")
_WORD_RE = re.compile(r"\w+|[^\w\s]", re.UNICODE)

# Contrastes relationnels emblématiques (couples ordonnés par frozenset : jamais par axe isolé)
_PAIR_CONTRASTS: dict[frozenset[str], str] = {
    frozenset({"regle_preuve", "social_masque"}): "dissimulation procédurale",
    frozenset({"regle_preuve", "social_resonance"}): "exigence de vérité partagée",
    frozenset({"regle_tradition", "social_bastion"}): "raideur statutaire",
    frozenset({"matiere_levier", "secret_verrou"}): "calcul discret sous garde",
    frozenset({"matiere_levier", "social_pacte"}): "intérêt encadré par la parole",
    frozenset({"matiere_sanctuaire", "social_negociation"}): "protection marchande vigilante",
    frozenset({"secret_piste", "social_obliquite"}): "sondage par détours",
    frozenset({"secret_revelation", "social_miroir"}): "franchise à vif",
    frozenset({"regle_detournement", "social_masque"}): "manœuvre feutrée",
    frozenset({"matiere_rupture", "social_ascendant"}): "poussée frontale",
}

# Matrice de couleur relative générale par couple de colonnes/grilles (D4/D6)
_COL_CONTRAST_MATRIX: dict[tuple[int, int], str] = {
    (0, 0): "tenue défensive serrée",
    (0, 1): "prudence utilitaire",
    (0, 2): "tension entre garde et élan",
    (1, 0): "mesure sous contrôle",
    (1, 1): "calcul pragmatique croisé",
    (1, 2): "opportunisme mouvant",
    (2, 0): "friction entre rupture et cadre",
    (2, 1): "subversion tactique",
    (2, 2): "élan de bascule",
}


@dataclass(frozen=True)
class TransmissionOutput:
    block: str
    polarity_pattern: str
    relative_color_label: str
    approx_tokens: int
    llm_params: dict[str, Any]


def estimate_tokens(text: str) -> int:
    """Estimation déterministe du nombre de tokens (proche de SentencePiece/BPE français)."""
    pieces = _WORD_RE.findall(text)
    return max(1, int(round(len(pieces) * 1.15)))


def _polarity_symbol(entry: ActiveAxisEntry, threshold: float) -> str:
    val = entry.perceived_projection
    if abs(val) < threshold or entry.is_blind_spot:
        return "0"
    return "+" if val > 0.0 else "-"


def compute_polarity_pattern(subspace: list[ActiveAxisEntry], threshold: float) -> str:
    """Calcule la signature D10 (`+`/`-`/`0`, `++`, `+-`, `--`, `+0`, `-0`, etc.)."""
    if not subspace:
        return "0"
    symbols = [_polarity_symbol(e, threshold) for e in subspace]
    if len(symbols) == 2:
        # Normalise `-+` en `+-` pour la catégorie de tiraillement binaire
        pair = "".join(symbols)
        return "+-" if pair == "-+" else pair
    return "".join(symbols)


def compute_relative_color(subspace: list[ActiveAxisEntry]) -> str:
    """Calcule la couleur relative (D4/D6) à partir de la co-activation des axes de S(T)."""
    if not subspace:
        return "angle mort"
    if len(subspace) == 1:
        # En tunnel K=1 : aucune couleur différentielle
        return "tunnel mono-axe"

    pair_key = frozenset({subspace[0].coord_id, subspace[1].coord_id})
    if pair_key in _PAIR_CONTRASTS:
        base = _PAIR_CONTRASTS[pair_key]
    else:
        c0 = get_coordinate(subspace[0].coord_id)
        c1 = get_coordinate(subspace[1].coord_id)
        base = _COL_CONTRAST_MATRIX[(c0.col, c1.col)]

    if len(subspace) == 3:
        c2 = get_coordinate(subspace[2].coord_id)
        mod = ("sous verrou", "sous calcul", "sous tension")[c2.col]
        return f"{base} ({mod})"
    return base


def _axis_label(entry: ActiveAxisEntry) -> str:
    """Retourne un syntagme nominal court et autonome (jamais de découpage en milieu de phrase)."""
    if entry.short_label and entry.short_label.strip():
        return entry.short_label.strip().rstrip(".,;:")
    return get_coordinate(entry.coord_id).default_short_label


def _state_axis_label(axis: Any) -> str:
    if getattr(axis, "short_label", "") and axis.short_label.strip():
        return axis.short_label.strip().rstrip(".,;:")
    return get_coordinate(axis.coord_id).default_short_label


def _verdict_label(trace: TurnCognitiveTrace) -> str:
    gate = trace.binary_gate
    if gate.seam_hold is not None and gate.seam_hold.active:
        return "Suspension de clôture"
    if gate.is_lying:
        return "Accord de façade sous contrainte"
    if gate.internal_verdict:
        if gate.hesitation:
            return "Accord hésitant"
        if trace.dual_integral.hot_dissonance:
            return "Accord à chaud tendu"
        return "Accord franc"
    if gate.hesitation:
        return "Refus hésitant"
    return "Refus ferme"


def contains_technical_leak(text: str) -> list[str]:
    """Détecte toute fuite de variable technique, identifiant de grille ou décimale brute."""
    leaks: list[str] = []
    lowered = text.lower()
    for token in sorted(TECHNICAL_LEAK_TOKENS):
        if token in lowered:
            leaks.append(token)
    for match in _DECIMAL_RE.findall(text):
        leaks.append(f"decimal:{match}")
    return leaks


def sanitize_no_leaks(text: str) -> str:
    """Garantit l'absence totale d'identifiants techniques et de décimales brutes."""
    cleaned = _DECIMAL_RE.sub("", text)
    for token in TECHNICAL_LEAK_TOKENS:
        cleaned = re.sub(re.escape(token), "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip()
    return cleaned


def _compose_within_budget(
    header_full: str,
    header_compact: str,
    body_full: str,
    body_compact: str,
    parallax_suffix: str,
    max_tokens: int,
) -> str:
    """Assemble le bloc sans jamais tronquer un syntagme ni couper le suffixe de parallaxe."""
    candidates = [
        f"{header_full} {body_full}{parallax_suffix}.",
        f"{header_compact} {body_full}{parallax_suffix}.",
        f"{header_compact} {body_compact}{parallax_suffix}.",
    ]
    for cand in candidates:
        cleaned = sanitize_no_leaks(cand)
        if estimate_tokens(cleaned) <= max_tokens:
            return cleaned
    return sanitize_no_leaks(candidates[-1])


class LatentTransmissionProjector:
    """Projecteur CPU déterministe traduisant `TurnCognitiveTrace` en repère court pour PromptBuilder."""

    def __init__(
        self,
        *,
        max_tokens: int = 55,
        parallax_mention_threshold: float = 0.18,
        pain_focus_lock_threshold: float = 0.60,
    ):
        self.max_tokens = max_tokens
        self.parallax_mention_threshold = parallax_mention_threshold
        self.pain_focus_lock_threshold = pain_focus_lock_threshold

    def build_llm_params(self, trace: TurnCognitiveTrace, base_temperature: float = 0.80) -> dict[str, Any]:
        """Construit les paramètres System 1/2 pour LlamaCppConnector (temp <= 0.85 strict)."""
        regime = trace.regime
        return {
            "thinking_budget": int(regime.thinking_budget),
            "max_tokens": int(regime.max_tokens),
            "temperature": round(min(float(base_temperature), regime.max_temperature, 0.85), 3),
            "rag_top_k": int(regime.rag_top_k),
            "history_turns": int(regime.history_turns),
            "regime_band": regime.band,
            "k": int(regime.k),
        }

    def project(self, trace: TurnCognitiveTrace, base_temperature: float = 0.80) -> TransmissionOutput:
        """Génère le bloc de transmission adapté au régime K in {1, 2, 3} sans guillemets ni troncature."""
        subspace = trace.active_subspace
        threshold = trace.regime.effective_projection_threshold
        polarity = compute_polarity_pattern(subspace, threshold)
        color = compute_relative_color(subspace)
        verdict = _verdict_label(trace)
        name = trace.entity_name
        labels = [_axis_label(e) for e in subspace]

        parallax_note = ""
        if (
            trace.regime.k >= 2
            and trace.parallax.enabled
            and trace.parallax.delta_parallax >= self.parallax_mention_threshold
        ):
            if trace.parallax.polarity_inverted:
                parallax_note = " ; revirement net depuis l'échange précédent"
            else:
                parallax_note = " ; changement d'angle par rapport à l'échange précédent"

        update_note_full = ""
        update_note_compact = ""
        if trace.update_delta is not None:
            if trace.update_delta.shock_kind == "negative_shock":
                update_note_full = " ; choc de surprise face à un revirement inattendu"
                update_note_compact = " ; choc inattendu"
            elif trace.update_delta.shock_kind == "positive_surprise":
                update_note_full = " ; surprise favorable qui desserre la garde"
                update_note_compact = " ; surprise favorable"

        combined_note = f"{parallax_note}{update_note_full}"
        combined_note_compact = f"{parallax_note}{update_note_compact}" if parallax_note else update_note_compact

        header_compact = f"[Posture interne de {name} — {verdict}]"
        header_full = f"[Posture interne de {name} — {verdict} | {color}]" if trace.regime.k >= 2 else header_compact

        # Verrouillage de focale sous forte douleur épistémique (v2.1.0-hotfix) :
        # masque les axes secondaires bénins afin d'éviter toute distraction commerciale/annexe sous menace vitale,
        # sans altérer S(T) ni la parallaxe CPU internes.
        pain_map = trace.epistemic_pain_by_axis or {}
        painful_entries = [
            entry
            for entry in subspace
            if pain_map.get(entry.coord_id, 0.0) >= self.pain_focus_lock_threshold
        ]

        if trace.binary_gate.seam_hold is not None and trace.binary_gate.seam_hold.active:
            # Anti-fermeture sémantique (COG-01.1, mode AMPLIFICATION) : suspend le verdict sec en zone de couture
            cond_main = (
                trace.binary_gate.seam_hold.flip_conditions[0]
                if trace.binary_gate.seam_hold.flip_conditions
                else "lever l'ambiguïté factuelle avant toute clôture"
            )
            body_full = f"Clôture suspendue en zone de couture ; bascule requiert de {cond_main}"
            body_compact = f"Clôture suspendue ; condition : {cond_main}"
            clean_block = _compose_within_budget(
                f"[Suspension de clôture — {name}]",
                f"[Suspension de clôture — {name}]",
                body_full,
                body_compact,
                combined_note_compact,
                self.max_tokens,
            )
        elif trace.binary_gate.is_lying:
            # Consigne dédiée sans ambiguïté pour le mensonge social sous contrainte
            lbl_pair = ", ".join(labels[:2]) if labels else "ses convictions profondes"
            lbl_one = labels[0] if labels else "ses convictions"
            body_full = (
                f"Cède en apparence sous la contrainte (accord de façade), "
                f"malgré une forte réticence intérieure liée à : {lbl_pair}"
            )
            body_compact = (
                f"Accord de façade sous contrainte, malgré une réticence liée à : {lbl_one}"
            )
            clean_block = _compose_within_budget(
                f"[Posture interne de {name}]",
                f"[Posture interne de {name}]",
                body_full,
                body_compact,
                combined_note_compact,
                self.max_tokens,
            )
        elif painful_entries:
            # Focale verrouillée uniquement sur le ou les axes critiques en forte douleur épistémique
            pain_labels = [_axis_label(e) for e in painful_entries]
            target_ref = f" sur [[{trace.target_id}]]" if trace.target_id else ""
            if len(pain_labels) == 1:
                body_full = f"Focale verrouillée{target_ref} face à une atteinte grave à : {pain_labels[0]}"
                body_compact = f"Focale verrouillée face à : {pain_labels[0]}"
            else:
                joined = " et ".join(pain_labels[:2])
                body_full = f"Focale verrouillée{target_ref} face à une atteinte grave à : {joined}"
                body_compact = f"Focale verrouillée face à : {pain_labels[0]}"
            clean_block = _compose_within_budget(
                header_compact,
                header_compact,
                body_full,
                body_compact,
                update_note_compact,
                self.max_tokens,
            )
        elif trace.regime.k == 1 or len(subspace) <= 1:
            # Régime K=1 : tunnel mono-axe, ZÉRO contraste ni parallaxe (cohérent avec internal_verdict)
            l0 = labels[0] if labels else "un réflexe immédiat"
            if polarity == "+" and trace.binary_gate.internal_verdict:
                body_full = f"Réaction directe favorable portée par : {l0}"
            elif polarity == "+" and not trace.binary_gate.internal_verdict:
                body_full = f"Réaction directe de retenue malgré un attrait lié à : {l0}"
            elif polarity == "-":
                body_full = f"Réaction directe de blocage face à une atteinte à : {l0}"
            else:
                body_full = f"Réaction directe prudente autour de : {l0}"
            clean_block = _compose_within_budget(
                header_compact,
                header_compact,
                body_full,
                body_full,
                update_note_compact,
                self.max_tokens,
            )
        elif trace.regime.k == 2 or len(subspace) == 2:
            # Régime K=2 : contraste binaire explicite entre 2 syntagmes autonomes
            l0, l1 = labels[0], labels[1]
            if polarity == "++":
                body_full = f"Favorable à la demande (alignée sur : {l0} et {l1})"
                body_compact = f"Favorable (aligné sur : {l0})"
            elif polarity == "--":
                body_full = f"Rejette nettement la demande (contraire à : {l0} et {l1})"
                body_compact = f"Rejet net (contraire à : {l0})"
            elif polarity == "+-":
                if subspace[0].perceived_projection >= subspace[1].perceived_projection:
                    pos_l, neg_l = l0, l1
                else:
                    pos_l, neg_l = l1, l0
                body_full = f"Tiraillé entre un attrait ({pos_l}) et une retenue ({neg_l})"
                body_compact = f"Tiraillé entre {pos_l} et {neg_l}"
            elif "+" in polarity:
                body_full = f"Inclinaison partielle portée par {l0}, réserve autour de {l1}"
                body_compact = f"Inclinaison partielle ({l0})"
            elif "-" in polarity:
                body_full = f"Réticence marquée liée à {l0}, recul sur {l1}"
                body_compact = f"Réticence liée à {l0}"
            else:
                body_full = f"Position prudente et distante autour de : {l0} et {l1}"
                body_compact = f"Position prudente ({l0})"

            clean_block = _compose_within_budget(
                header_full,
                header_compact,
                body_full,
                body_compact,
                combined_note if estimate_tokens(f"{header_compact} {body_compact}{combined_note}.") <= self.max_tokens else combined_note_compact,
                self.max_tokens,
            )
        else:
            # Régime K=3 : triangulation stratégique claire sans guillemets
            l0, l1, l2 = labels[0], labels[1], labels[2]
            target_ref = f" sur [[{trace.target_id}]]" if trace.target_id else ""
            if set(polarity) == {"-"}:
                body_full = f"Rejet résolu{target_ref} au nom de : {l0}, {l1} et {l2}"
                body_compact = f"Rejet résolu{target_ref} ({l0} et {l1})"
            elif set(polarity) == {"+"}:
                body_full = f"Adhésion pesée{target_ref} portée par : {l0}, {l1} et {l2}"
                body_compact = f"Adhésion pesée{target_ref} ({l0} et {l1})"
            elif "+" in polarity and "-" in polarity:
                body_full = f"Arbitrage nuancé{target_ref} entre : {l0}, {l1} et {l2}"
                body_compact = f"Arbitrage nuancé{target_ref} ({l0}, {l1})"
            else:
                body_full = f"Lecture croisée{target_ref} autour de : {l0}, {l1} et {l2}"
                body_compact = f"Lecture croisée{target_ref} ({l0}, {l1})"

            clean_block = _compose_within_budget(
                header_full,
                header_compact,
                body_full,
                body_compact,
                combined_note if estimate_tokens(f"{header_compact} {body_compact}{combined_note}.") <= self.max_tokens else combined_note_compact,
                self.max_tokens,
            )

        leaks = contains_technical_leak(clean_block)
        if leaks:
            raise RuntimeError(f"Technical leak persisted in transmission block: {leaks}")

        return TransmissionOutput(
            block=clean_block,
            polarity_pattern=polarity,
            relative_color_label=color,
            approx_tokens=estimate_tokens(clean_block),
            llm_params=self.build_llm_params(trace, base_temperature=base_temperature),
        )

    def format_dormant_resonance(self, state: EntityCognitiveState, *, max_tokens: int = 40) -> str:
        """Encart compact strictement <= 40 tokens pour LAZY-01 Niveau 1 (aucune décimale brute)."""
        top_axes = sorted(state.axes, key=lambda a: (-(a.weight * a.density), a.coord_id))[:2]
        focus_two = " et ".join(_state_axis_label(a) for a in top_axes)
        focus_one = _state_axis_label(top_axes[0]) if top_axes else "vigilance"
        scar = state.historical_scars[0] if state.historical_scars else "tensions de sa faction"
        shock_cue = " ; sur ses gardes après un choc récent" if state.update_shock_load >= 0.15 else ""

        candidates = [
            f"[ENTITÉ DU MONDE — {state.name} ({state.faction})] Posture : {focus_two} ; Cicatrice : {scar}{shock_cue}.",
            f"[ENTITÉ — {state.name} ({state.faction})] Posture : {focus_one} ; Cicatrice : {scar}{shock_cue}.",
            f"[{state.name} ({state.faction})] Posture : {focus_one}{shock_cue}.",
            f"[{state.name}] {focus_one}{shock_cue}.",
        ]
        for cand in candidates:
            cleaned = sanitize_no_leaks(cand)
            if estimate_tokens(cleaned) <= max_tokens:
                return cleaned
        return sanitize_no_leaks(candidates[-1])
