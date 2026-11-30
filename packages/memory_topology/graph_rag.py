"""GraphRAG léger « Exocortex-Lite » (M8) — 100 % CPU, pur Python, 0 Mo de VRAM.

- `extract_wikilinks` : cibles `[[Cible]]`, `[[Cible|Alias]]`, `[[Cible#Section]]` dédupliquées (COG-01) ;
- `tokenize_significant` / `compute_lexical_overlap` : recouvrement lexical hors stopwords (COG-02),
  `S_lex = min(1, (|Tq ∩ Td| + 2·|Tq ∩ Wd|) / sqrt(max(1,|Tq|)·max(1,|Td|)))` ;
- `hybrid_score` : `S_hybride = 0,70·S_cos + 0,30·S_lex + 0,10·importance` ;
- `admitted` : garde-fou anti-bruit — rejet si `S_cos < 0,62` sans token significatif partagé, ou `S_hybride < 0,52`.
"""

from __future__ import annotations

import math
import re
from collections.abc import Iterable

from packages.memory_topology.witnesses import normalize_name

_WIKILINK = re.compile(r"\[\[([^\[\]]+?)\]\]")
_WORD = re.compile(r"[a-z0-9]+")

COSINE_NOISE_FLOOR = 0.62   # en dessous : zone de bruit de bge-m3 (0,45–0,58 sur des textes hors sujet)
MIN_HYBRID_SCORE = 0.52
COOLDOWN_PENALTY = 0.25     # période réfractaire P38
W_COSINE, W_LEXICAL, W_IMPORTANCE = 0.70, 0.30, 0.10
NEIGHBOR_K = 1              # voisins Hop 1 par souvenir primaire

_FR = """
le la les un une des du de d l et ou mais donc car ni que qui quoi dont ou ce cet cette ces son sa ses leur leurs
mon ma mes ton ta tes notre votre nos vos il elle ils elles on nous vous je tu me te se lui eux en y au aux dans sur
sous avec sans pour par vers chez entre contre apres avant pendant depuis jusque est sont etait etaient sera seront
etre avoir ont avait avaient aura fait faire font plus moins tres trop peu tout tous toute toutes pas ne rien
quelque quelle quel quels quelles comme aussi alors puis encore deja ici cela ceci celui celle ceux celles quand
comment pourquoi oui non bien meme autre autres chaque peut doit dois veut sans ainsi enfin toujours jamais
""".split()
_EN = """
the and for with that this these those from into onto was were are is have has had not but you your his her
hers they them their she him its our ours who whom what when where which will would could should there then
than about over under after before while also just very can been being
""".split()
# Mots narratifs ubiquitaires : présents dans presque tous les tours, ils ne discriminent aucun souvenir.
_NARRATIVE = """
joueur joueuse tour tours scene scenes dit dis dire disent repond repondre regarde regarder demande demander
parle parler voix semble sembler personnage narrateur narration moment instant action reponse geste
""".split()
STOPWORDS_SIGNIFICANT: frozenset[str] = frozenset(_FR + _EN + _NARRATIVE)


def extract_wikilinks(text: str) -> list[str]:
    """Cibles des `[[wikilinks]]` dans l'ordre d'apparition, sans alias ni section, dédupliquées (casse et accents)."""
    targets: list[str] = []
    seen: set[str] = set()
    for raw in _WIKILINK.findall(text or ""):
        target = raw.split("|", 1)[0].split("#", 1)[0].strip()
        key = normalize_name(target)
        if key and key not in seen:
            seen.add(key)
            targets.append(target)
    return targets


def strip_wikilinks(text: str) -> str:
    """Texte lisible pour le prompt : `[[Cible|Alias]]` -> Alias, `[[Cible#Section]]` -> Cible."""
    def plain(match: re.Match) -> str:
        target, _, alias = match.group(1).partition("|")
        return (alias or target.split("#", 1)[0]).strip()
    return _WIKILINK.sub(plain, text or "")


def _stem(token: str) -> str:
    """Racinisation minimale (pluriels) : « fioles » et « fiole » partagent le même token."""
    return token[:-1] if len(token) > 4 and token.endswith(("s", "x")) else token


def tokenize_significant(text: str) -> set[str]:
    """Tokens significatifs : ≥ 3 caractères, sans accents, hors `STOPWORDS_SIGNIFICANT`."""
    words = _WORD.findall(normalize_name(strip_wikilinks(text)))
    return {_stem(w) for w in words if len(w) >= 3 and w not in STOPWORDS_SIGNIFICANT}


def link_tokens(doc_text: str, doc_wikilinks: Iterable[str], entity_names: Iterable[str] = ()) -> set[str]:
    """`W_d` : tokens des wikilinks du souvenir et des noms d'entités actives qu'il mentionne."""
    links = set().union(*(tokenize_significant(link) for link in doc_wikilinks)) if doc_wikilinks else set()
    named = set().union(*(tokenize_significant(name) for name in entity_names)) if entity_names else set()
    return links | (named & tokenize_significant(doc_text))


def compute_lexical_overlap(query_tokens: set[str], doc_text: str, doc_wikilinks: Iterable[str],
                            entity_names: Iterable[str] = ()) -> float:
    doc_tokens = tokenize_significant(doc_text)
    links = link_tokens(doc_text, list(doc_wikilinks), list(entity_names))
    numerator = len(query_tokens & doc_tokens) + 2 * len(query_tokens & links)
    if numerator == 0:
        return 0.0
    return min(1.0, numerator / math.sqrt(max(1, len(query_tokens)) * max(1, len(doc_tokens))))


def hybrid_score(cosine: float, lexical: float, importance: float) -> float:
    return W_COSINE * cosine + W_LEXICAL * lexical + W_IMPORTANCE * importance


def admitted(cosine: float, shared_tokens: int, score: float) -> bool:
    """Règle d'admission Hop 0 (anti-pollution du Bloc 3)."""
    if cosine < COSINE_NOISE_FLOOR and shared_tokens == 0:
        return False
    return score >= MIN_HYBRID_SCORE


def rare_link_threshold(visible_memories: int) -> int:
    """Un wikilink est « rare » s'il apparaît dans au plus max(2, N/3) souvenirs visibles de la lignée."""
    return max(2, visible_memories // 3)
