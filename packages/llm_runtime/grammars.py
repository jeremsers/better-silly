"""Utilitaires GBNF partagés (`packages/llm_runtime`)."""

from __future__ import annotations

import re
from pathlib import Path

_ROOT_RULE_RE = re.compile(r"^\s*root\s*::=", re.MULTILINE)


def load_grammar_text(grammars_dir: Path | str, filename: str) -> str:
    """Charge et vérifie la présence d'une règle `root ::=` dans une grammaire GBNF."""
    path = Path(grammars_dir) / filename
    text = path.read_text(encoding="utf-8")
    if not _ROOT_RULE_RE.search(text):
        raise ValueError(f"Grammaire GBNF invalide (règle root ::= absente) : {path}")
    return text
