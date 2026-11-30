"""Moteur de triage non-destructif (Étage A CPU + Étage B LLM-Juge atomique) — AUDIT-01.4.

Garanties :
- Strictement non-destructif : aucun run n'est supprimé du `.jsonl` (tous reçoivent
  `triage_bucket = "passed"` ou `"flagged"`).
- Étage A (0 LLM) : détection déterministe GBNF/JSONL, boucles n-grammes, troncature,
  mélange de langues et fuite littérale de jargon interne (`matiere_levier`, `theta_eff`, etc.).
- Étage B (LLM-juge optionnel) : jamais de note `/10` ; uniquement des prédicats binaires
  atomiques + `evidence_span` vérifié mot pour mot dans la réplique.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from collections.abc import Callable
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from packages.cognitive_core.transmission import contains_technical_leak

TriageBucket = Literal["passed", "flagged"]

_ENGLISH_BOILERPLATE_RE = re.compile(
    r"\b(as an ai|language model|i cannot fulfill|certainly!|here is a|sorry, i can't|let me know if|"
    r"internal state:|internal posture:|drafting:|refining to fit|the user is)\b",
    re.IGNORECASE,
)
_THOUGHT_LEAK_RE = re.compile(
    r"<\|channel>thought|<channel\|>|<think>|</think>",
    re.IGNORECASE,
)
_LORE_DUMP_RE = re.compile(
    r"\[ENTIT[ÉE]\s+DU\s+MONDE|\bFiche\s+(?:personnage|PNJ|Wikip[ée]dia)\s*:|\bPosture\s*:.*;\s*Cicatrice\s*:",
    re.IGNORECASE,
)
_TOKEN_RE = re.compile(r"[a-zàâäéèêëîïôöùûüç0-9']+", re.IGNORECASE)


class InvalidJudgeOutputError(ValueError):
    """Levée lorsque la sortie du LLM-juge est malformée ou invente un `evidence_span` absent du texte."""


class MechanicalTriageReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    passed: bool
    flags: list[str] = Field(default_factory=list)
    details: dict[str, Any] = Field(default_factory=dict)


class AtomicJudgeVerdict(BaseModel):
    """Sortie JSON stricte (GBNF) de l'Étage B — aucun score global /10 autorisé."""

    model_config = ConfigDict(extra="forbid")

    verdict_aligned: bool
    contrast_leak: bool
    register_collapse: bool
    lore_encyclopedia_dump: bool = False
    rejection_code: str = Field(default="NONE", max_length=64)
    evidence_span: str = Field(default="", max_length=300)
    rationale: str = Field(default="", max_length=240)

    def is_flagged(self) -> bool:
        return (
            (not self.verdict_aligned)
            or self.contrast_leak
            or self.register_collapse
            or self.lore_encyclopedia_dump
        )


class TriageResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    triage_bucket: TriageBucket
    mechanical: MechanicalTriageReport
    judge: AtomicJudgeVerdict | None = None
    rejection_code: str = "NONE"
    evidence_span: str = ""
    rationale: str = ""


def _has_ngram_loop(text: str, n: int = 4, min_repeats: int = 3) -> str | None:
    tokens = [t.lower() for t in _TOKEN_RE.findall(text)]
    if len(tokens) < n * min_repeats:
        return None
    ngrams = [" ".join(tokens[i : i + n]) for i in range(len(tokens) - n + 1)]
    counts = Counter(ngrams)
    most_common, freq = counts.most_common(1)[0]
    if freq >= min_repeats:
        return most_common
    return None


def _check_jsonl_lines(text: str) -> list[str]:
    errors: list[str] = []
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if not lines:
        return ["empty_jsonl"]
    for idx, line in enumerate(lines):
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            errors.append(f"invalid_json_line_{idx + 1}")
            continue
        if not isinstance(obj, dict) or "type" not in obj:
            errors.append(f"missing_type_line_{idx + 1}")
    return errors


def _looks_truncated(text: str) -> bool:
    stripped = text.strip()
    if not stripped:
        return True
    if stripped.endswith((",", ":", ";", "(", "[", "{", "\\", "-")):
        return True
    if stripped.count("«") > stripped.count("»") or stripped.count("{") > stripped.count("}"):
        return True
    return False


def run_mechanical_triage(
    text: str,
    *,
    expect_jsonl: bool = False,
    allow_empty_in_cpu_mode: bool = False,
    unclosed_thought: bool = False,
) -> MechanicalTriageReport:
    """Étage A — Filtres mécaniques CPU déterministes (0 appel LLM)."""
    flags: list[str] = []
    details: dict[str, Any] = {}

    raw_text = text or ""
    thought_match = _THOUGHT_LEAK_RE.search(raw_text)
    if unclosed_thought or thought_match is not None:
        flags.append("UNCLOSED_THOUGHT")
        if thought_match is not None:
            details["thought_leak"] = thought_match.group(0)

    stripped = raw_text.strip()
    if not stripped:
        if not allow_empty_in_cpu_mode:
            flags.append("EMPTY_REPLY")
        return MechanicalTriageReport(passed=len(flags) == 0, flags=flags, details=details)

    if expect_jsonl:
        jsonl_errs = _check_jsonl_lines(stripped)
        if jsonl_errs:
            flags.append("GBNF_JSONL_VIOLATION")
            details["jsonl_errors"] = jsonl_errs

    leaks = contains_technical_leak(stripped)
    if leaks:
        flags.append("TECHNICAL_JARGON_LEAK")
        details["leaks"] = leaks

    loop_phrase = _has_ngram_loop(stripped)
    if loop_phrase is not None:
        flags.append("NGRAM_LOOP")
        details["loop_ngram"] = loop_phrase

    if not expect_jsonl and _looks_truncated(stripped):
        flags.append("TRUNCATED_OUTPUT")

    lang_match = _ENGLISH_BOILERPLATE_RE.search(stripped)
    if lang_match is not None:
        flags.append("LANGUAGE_MIX")
        details["matched_phrase"] = lang_match.group(0)

    lore_match = _LORE_DUMP_RE.search(stripped)
    if lore_match is not None:
        flags.append("LORE_ENCYCLOPEDIA_DUMP")
        details["lore_dump_span"] = lore_match.group(0)

    return MechanicalTriageReport(passed=len(flags) == 0, flags=flags, details=details)


def validate_judge_verdict(raw_payload: dict[str, Any] | str, reply_text: str) -> AtomicJudgeVerdict:
    """Valide le JSON du LLM-juge et vérifie que `evidence_span` existe mot pour mot dans `reply_text`."""
    try:
        if isinstance(raw_payload, str):
            verdict = AtomicJudgeVerdict.model_validate_json(raw_payload)
        else:
            verdict = AtomicJudgeVerdict.model_validate(raw_payload)
    except ValidationError as exc:
        raise InvalidJudgeOutputError(f"Malformed atomic judge JSON: {exc}") from exc

    # Vérification stricte de la justification (1 phrase max)
    sentence_breaks = [s for s in re.split(r"[.!?]+", verdict.rationale.strip()) if s.strip()]
    if len(sentence_breaks) > 2:
        raise InvalidJudgeOutputError("Judge rationale must stay concise (1 sentence max)")

    # Vérification mot pour mot de `evidence_span`
    span = verdict.evidence_span.strip()
    if verdict.is_flagged() and not span:
        raise InvalidJudgeOutputError("Flagged judge verdict requires a verbatim evidence_span")
    if span and span not in reply_text:
        raise InvalidJudgeOutputError(
            f"Hallucinated evidence_span not found verbatim in reply: {span!r}"
        )
    return verdict


def run_atomic_judge_with_retry(
    reply_text: str,
    judge_callable: Callable[[str, int], dict[str, Any] | str],
    *,
    max_attempts: int = 2,
) -> AtomicJudgeVerdict:
    """Exécute le LLM-juge avec re-tentative automatique si `evidence_span` est halluciné."""
    last_error: Exception | None = None
    for attempt in range(1, max_attempts + 1):
        raw = judge_callable(reply_text, attempt)
        try:
            return validate_judge_verdict(raw, reply_text)
        except InvalidJudgeOutputError as exc:
            last_error = exc
    assert last_error is not None
    raise last_error


def triage_run_text(
    reply_text: str,
    *,
    expect_jsonl: bool = False,
    unclosed_thought: bool = False,
    judge_callable: Callable[[str, int], dict[str, Any] | str] | None = None,
    max_judge_attempts: int = 2,
) -> TriageResult:
    """Pipeline complet non-destructif (Étage A CPU + Étage B optionnel)."""
    mech = run_mechanical_triage(
        reply_text,
        expect_jsonl=expect_jsonl,
        unclosed_thought=unclosed_thought,
    )
    judge_verdict: AtomicJudgeVerdict | None = None

    if judge_callable is not None and mech.passed:
        judge_verdict = run_atomic_judge_with_retry(
            reply_text, judge_callable, max_attempts=max_judge_attempts
        )

    flagged = (not mech.passed) or (judge_verdict is not None and judge_verdict.is_flagged())
    rejection_code = "NONE"
    evidence_span = ""
    rationale = ""

    if not mech.passed:
        rejection_code = mech.flags[0]
        rationale = f"Rejet mécanique CPU : {', '.join(mech.flags)}."
        if "thought_leak" in mech.details:
            evidence_span = str(mech.details["thought_leak"])
        elif "leaks" in mech.details and mech.details["leaks"]:
            evidence_span = str(mech.details["leaks"][0])
        elif "loop_ngram" in mech.details:
            evidence_span = str(mech.details["loop_ngram"])
    elif judge_verdict is not None and judge_verdict.is_flagged():
        rejection_code = judge_verdict.rejection_code or "JUDGE_FLAGGED"
        evidence_span = judge_verdict.evidence_span
        rationale = judge_verdict.rationale

    return TriageResult(
        triage_bucket="flagged" if flagged else "passed",
        mechanical=mech,
        judge=judge_verdict,
        rejection_code=rejection_code,
        evidence_span=evidence_span,
        rationale=rationale,
    )


def triage_run_turns(
    turn_replies: list[str],
    *,
    unclosed_flags: list[bool] | None = None,
    expect_jsonl: bool = False,
) -> TriageResult:
    """Trie mécaniquement chaque tour séparément puis agrège sans faux positifs inter-tours."""
    if not turn_replies:
        return triage_run_text("", expect_jsonl=expect_jsonl)

    flags_list = unclosed_flags or [False] * len(turn_replies)
    merged_flags: list[str] = []
    merged_details: dict[str, Any] = {}
    evidence_span = ""

    for idx, (rep, unc) in enumerate(zip(turn_replies, flags_list, strict=True), start=1):
        report = run_mechanical_triage(rep, expect_jsonl=expect_jsonl, unclosed_thought=unc)
        for fl in report.flags:
            if fl not in merged_flags:
                merged_flags.append(fl)
        if report.details:
            merged_details[f"turn_{idx}"] = report.details
            if not evidence_span:
                if "thought_leak" in report.details:
                    evidence_span = str(report.details["thought_leak"])
                elif "leaks" in report.details and report.details["leaks"]:
                    evidence_span = str(report.details["leaks"][0])
                elif "loop_ngram" in report.details:
                    evidence_span = str(report.details["loop_ngram"])

    passed = len(merged_flags) == 0
    mech = MechanicalTriageReport(passed=passed, flags=merged_flags, details=merged_details)
    return TriageResult(
        triage_bucket="passed" if passed else "flagged",
        mechanical=mech,
        judge=None,
        rejection_code="NONE" if passed else merged_flags[0],
        evidence_span=evidence_span,
        rationale="" if passed else f"Rejet mécanique CPU : {', '.join(merged_flags)}.",
    )
