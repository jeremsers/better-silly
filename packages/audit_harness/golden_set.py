"""Calibration sur Golden Set & verrou anti-faux-rejets (> 10 %) — AUDIT-01.4.

Ingère directement les annotations humaines exportées au format `.json` depuis
l'Onglet 3 (Arène Blind A/B) du rapport HTML autonome.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

HumanDecision = Literal["pass", "reject"]


class GoldenSetCalibrationError(RuntimeError):
    """Levée lorsque le LLM-juge dépasse le plafond de 10 % de faux rejets sur le Golden Set."""

    def __init__(self, report: GoldenSetCalibrationReport):
        self.report = report
        super().__init__(
            f"Délégation du LLM-juge BLOQUÉE : taux de faux rejets = "
            f"{report.false_rejection_rate:.1%} > plafond {report.max_false_rejection_rate:.1%} "
            f"(FP={report.false_rejections} sur {report.human_passed} cas validés par l'humain)."
        )


class HumanBlindAnnotation(BaseModel):
    """Format exact d'une entrée exportée depuis l'Onglet 3 (Arène Blind A/B) du rapport HTML."""

    model_config = ConfigDict(extra="allow")

    run_id: str = Field(min_length=1)
    probe_id: str = ""
    human_decision: HumanDecision
    social_credibility: int = Field(default=3, ge=1, le=5)
    zero_caricature: int = Field(default=3, ge=1, le=5)
    character_consistency: int = Field(default=3, ge=1, le=5)
    subtext_nuance: int = Field(default=3, ge=1, le=5)
    is_trap_case: bool = False
    notes: str = ""


class BlindReviewExport(BaseModel):
    """Enveloppe JSON complète exportée par le bouton « Exporter la revue (.json) »."""

    model_config = ConfigDict(extra="allow")

    schema_version: str = "v2.0.0-blind-review-1"
    audit_id: str = ""
    exported_at: str = ""
    annotations: list[HumanBlindAnnotation] = Field(default_factory=list)


class GoldenSetCalibrationReport(BaseModel):
    """Matrice de confusion et décision d'autorisation du LLM-juge en batch."""

    model_config = ConfigDict(extra="forbid")

    total_evaluated: int
    human_passed: int
    human_rejected: int
    true_accepts: int  # Humain pass, Juge pass
    false_rejections: int  # Humain pass, Juge flagged (CRITIQUE : biais de lissage)
    true_rejections: int  # Humain reject, Juge flagged
    false_accepts: int  # Humain reject, Juge pass
    false_rejection_rate: float
    false_acceptance_rate: float
    accuracy: float
    max_false_rejection_rate: float = 0.10
    batch_delegation_allowed: bool


def load_blind_review_export(path: Path | str) -> BlindReviewExport:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(raw, list):
        return BlindReviewExport(annotations=[HumanBlindAnnotation.model_validate(item) for item in raw])
    return BlindReviewExport.model_validate(raw)


def evaluate_judge_on_golden_set(
    annotations: list[HumanBlindAnnotation],
    judge_buckets: dict[str, Literal["passed", "flagged"]],
    *,
    max_false_rejection_rate: float = 0.10,
    enforce_gate: bool = False,
) -> GoldenSetCalibrationReport:
    """Calcule la matrice de confusion du juge face au Golden Set humain.

    Si `enforce_gate=True` et `false_rejection_rate > max_false_rejection_rate`,
    lève `GoldenSetCalibrationError` pour bloquer l'exécution en batch.
    """
    ta = fp = tr = fa = 0
    for ann in annotations:
        if ann.run_id not in judge_buckets:
            continue
        judge_flagged = judge_buckets[ann.run_id] == "flagged"
        if ann.human_decision == "pass":
            if judge_flagged:
                fp += 1
            else:
                ta += 1
        else:
            if judge_flagged:
                tr += 1
            else:
                fa += 1

    human_passed = ta + fp
    human_rejected = tr + fa
    total = human_passed + human_rejected
    frr = (fp / human_passed) if human_passed > 0 else 0.0
    far = (fa / human_rejected) if human_rejected > 0 else 0.0
    acc = ((ta + tr) / total) if total > 0 else 0.0
    allowed = total > 0 and frr <= max_false_rejection_rate

    report = GoldenSetCalibrationReport(
        total_evaluated=total,
        human_passed=human_passed,
        human_rejected=human_rejected,
        true_accepts=ta,
        false_rejections=fp,
        true_rejections=tr,
        false_accepts=fa,
        false_rejection_rate=round(frr, 6),
        false_acceptance_rate=round(far, 6),
        accuracy=round(acc, 6),
        max_false_rejection_rate=max_false_rejection_rate,
        batch_delegation_allowed=allowed,
    )
    if enforce_gate and not report.batch_delegation_allowed:
        raise GoldenSetCalibrationError(report)
    return report
