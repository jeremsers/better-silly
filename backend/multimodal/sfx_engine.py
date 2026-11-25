"""Moteur SFX réactif (EXT-01) — bruitages ponctuels résolus sur CPU (0 Mo de VRAM).

- Banque `SFX_DIR` (`data/audio/sfx/`) décrite par `manifest.json`, auto-généré s'il est absent (8 entrées
  procédurales). Une entrée porte `id`, `label`, `filename` (optionnel : sinon synthèse procédurale côté client),
  `procedural_preset`, `tags` (français / anglais) et `category`.
- `resolve_cue` : score = 0,7 × cos(bge-m3) + 0,3 × couverture lexicale de l'indication (tokens `graph_rag`), seuil 0,55.
  Sans bge-m3, le recouvrement lexical seul. Embeddings du catalogue et résultats par requête en cache LRU ;
  cooldown anti-spam de 3 s par bruitage et par session.
- L'embedder est celui de la mémoire RAG (bge-m3 ONNX, `CPUExecutionProvider`) : aucune allocation GPU.
"""

from __future__ import annotations

import json
import logging
import re
import threading
import time
from collections import OrderedDict
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import numpy as np

from backend.memory.graph_rag import tokenize_significant

logger = logging.getLogger("orchestrator.sfx")

SFX_MIN_SCORE = 0.55
SFX_COOLDOWN_S = 3.0
W_COSINE, W_LEXICAL = 0.7, 0.3
CACHE_SIZE = 256
SFX_EXTENSIONS = {".wav": "audio/wav", ".ogg": "audio/ogg", ".mp3": "audio/mpeg", ".flac": "audio/flac"}
_SAFE_FILENAME = re.compile(r"^[\w][\w.\-]{0,127}$")

# Mots de remplissage des indications sonores réelles du Narrateur (« bruit de… », « … lointain », « … sourd ») :
# ils ne désignent aucun bruitage et dilueraient la couverture lexicale (essais réels M9 sur gemma-4).
SFX_FILLERS = frozenset({
    "bruit", "son", "sound", "noise", "sfx", "effet", "ambiance", "ambient", "ambiant", "fond", "background",
    "lointain", "lointaine", "loin", "distant", "distance", "sourd", "sourde", "faible", "fort", "forte", "leger",
    "legere", "doux", "douce", "lourd", "lourde", "heavy", "soft", "loud",
})

DEFAULT_SFX: list[dict[str, Any]] = [
    {"id": "door_creak", "label": "Porte qui grince", "category": "porte",
     "tags": "porte bois grince grincement claque claquement craquement charnière ouverture door creak slam wooden hinge"},
    {"id": "footsteps_stone", "label": "Pas sur la pierre", "category": "pas",
     "tags": "pas marche démarche bottes semelles pavés pierre dalles plancher escalier couloir footsteps boots stone walking steps"},
    {"id": "rain_thunder", "label": "Pluie et tonnerre", "category": "météo",
     "tags": "pluie battante averse orage orageux tonnerre gronde grondement éclair tempête vitres rain thunder rumble storm lightning"},
    {"id": "glass_clink", "label": "Verres qui tintent", "category": "objet",
     "tags": "verre verres cristal tinter tintement entrechoque trinquer chope bouteille taverne glass clink toast"},
    {"id": "sword_unsheath", "label": "Lame dégainée", "category": "arme",
     "tags": "épée lame dégainer fourreau acier métal combat sword unsheath blade steel"},
    {"id": "paper_rustle", "label": "Froissement de papier", "category": "objet",
     "tags": "papier parchemin lettre page livre carte froissement feuilleter paper rustle scroll"},
    {"id": "coin_pouch", "label": "Bourse de pièces", "category": "objet",
     "tags": "pièces monnaie bourse argent or tinter cliquetis payer comptoir coins clink pouch gold"},
    {"id": "fire_crackle", "label": "Feu qui crépite", "category": "ambiance",
     "tags": "feu flammes crépitement cheminée âtre braises bois torche fire crackle hearth"},
]


@dataclass(frozen=True)
class SfxEntry:
    id: str
    label: str
    procedural_preset: str
    tags: str
    category: str
    filename: str | None = None

    @property
    def text(self) -> str:
        return f"{self.label} — {self.tags}"


@dataclass(frozen=True)
class SfxMatch:
    sfx_id: str
    label: str
    url: str | None  # fichier de la banque, sinon None : synthèse procédurale (`preset`) côté client
    preset: str
    category: str
    score: float
    cosine: float | None
    lexical: float

    def public(self) -> dict[str, Any]:
        return asdict(self)


def default_manifest() -> dict[str, Any]:
    return {"version": 1, "entries": [{**e, "filename": None, "procedural_preset": e["id"]} for e in DEFAULT_SFX]}


class SfxEngine:
    def __init__(self, sfx_dir: Path | str | Callable[[], Path], embedder: Any | None = None,
                 min_score: float | Callable[[], float] = SFX_MIN_SCORE,
                 cooldown_s: float | Callable[[], float] = SFX_COOLDOWN_S, clock: Callable[[], float] = time.monotonic):
        self._dir = sfx_dir if callable(sfx_dir) else (lambda: Path(sfx_dir))
        self.embedder = embedder
        self._min_score = min_score if callable(min_score) else (lambda: min_score)
        self._cooldown = cooldown_s if callable(cooldown_s) else (lambda: cooldown_s)
        self._clock = clock
        self._lock = threading.Lock()
        self._entries: list[SfxEntry] = []
        self._signature: tuple | None = None
        self._vectors: np.ndarray | None = None
        self._cache: OrderedDict[str, tuple[SfxEntry, float, float | None, float] | None] = OrderedDict()
        self._last_played: dict[tuple[str, str], float] = {}
        self.entries()

    @property
    def directory(self) -> Path:
        return Path(self._dir())

    # ------------------------------------------------------------------ manifeste
    def entries(self) -> list[SfxEntry]:
        """Entrées du manifeste (créé s'il manque, relu si modifié) ; entrée invalide ignorée et journalisée."""
        path = self.directory / "manifest.json"
        with self._lock:
            if not path.is_file():
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(default_manifest(), ensure_ascii=False, indent=2), encoding="utf-8")
            stat = path.stat()
            signature = (str(path), stat.st_mtime_ns, stat.st_size)
            if signature == self._signature:
                return self._entries
            try:
                raw = json.loads(path.read_text(encoding="utf-8")).get("entries", [])
            except (OSError, ValueError, AttributeError) as exc:
                logger.warning("unreadable SFX manifest %s: %s", path, exc)
                raw = []
            entries = []
            for item in raw if isinstance(raw, list) else []:
                try:
                    entries.append(SfxEntry(
                        id=str(item["id"]), label=str(item["label"]), tags=str(item.get("tags", "")),
                        category=str(item.get("category", "")),
                        procedural_preset=str(item.get("procedural_preset") or item["id"]),
                        filename=item.get("filename") or None))
                except (KeyError, TypeError) as exc:
                    logger.warning("invalid SFX manifest entry ignored: %s (%s)", item, exc)
            self._entries, self._signature = entries, signature
            self._vectors, self._cache = None, OrderedDict()
            return entries

    def file_path(self, filename: str) -> Path | None:
        """Fichier audio de la banque, ou None (nom invalide, extension refusée, traversée, absent)."""
        if not _SAFE_FILENAME.match(filename or "") or Path(filename).suffix.lower() not in SFX_EXTENSIONS:
            return None
        base = self.directory.resolve()
        path = (base / filename).resolve()
        return path if path.parent == base and path.is_file() else None

    def _url(self, entry: SfxEntry) -> str | None:
        return f"/audio/sfx/files/{entry.filename}" if entry.filename and self.file_path(entry.filename) else None

    def catalog(self) -> list[dict[str, Any]]:
        return [{"id": e.id, "label": e.label, "category": e.category, "tags": e.tags, "preset": e.procedural_preset,
                 "filename": e.filename, "url": self._url(e)} for e in self.entries()]

    # ---------------------------------------------------------------- résolution
    def _entry_vectors(self, entries: list[SfxEntry]) -> np.ndarray:
        if self._vectors is None or len(self._vectors) != len(entries):
            vectors = np.asarray(self.embedder.embed([e.text for e in entries]), dtype=np.float32)
            self._vectors = vectors / np.clip(np.linalg.norm(vectors, axis=1, keepdims=True), 1e-12, None)
        return self._vectors

    def _best(self, cue: str, entries: list[SfxEntry]) -> tuple[SfxEntry, float, float | None, float] | None:
        tokens = tokenize_significant(cue.replace("_", " ")) - SFX_FILLERS
        # Recouvrement lexical = couverture de l'indication (part de ses tokens significatifs retrouvés dans le label,
        # les tags ou l'identifiant) : une longue liste de tags ne doit pas diluer le score d'une indication courte.
        lexical = [len(tokens & tokenize_significant(f"{e.text} {e.id.replace('_', ' ')}")) / max(1, len(tokens))
                   for e in entries]
        if self.embedder is not None:
            query = np.asarray(self.embedder.embed([cue.replace("_", " ")])[0], dtype=np.float32)
            query = query / max(float(np.linalg.norm(query)), 1e-12)
            cosines = (self._entry_vectors(entries) @ query).tolist()
            scores = [W_COSINE * c + W_LEXICAL * lex for c, lex in zip(cosines, lexical, strict=True)]
        else:
            cosines = [None] * len(entries)
            scores = lexical
        index = max(range(len(entries)), key=lambda i: scores[i])
        if scores[index] < self._min_score():
            return None
        return entries[index], round(scores[index], 4), cosines[index], round(lexical[index], 4)

    def resolve_cue(self, cue_text: str, session_id: str | None = None, *,
                    use_cooldown: bool = True) -> SfxMatch | None:
        """Bruitage le plus proche de l'indication du Narrateur, ou None (sous le seuil, ou en période anti-spam)."""
        cue = (cue_text or "").strip()
        entries = self.entries()
        if not cue or not entries:
            return None
        key = cue.casefold()
        with self._lock:
            hit = key in self._cache
            best = self._cache.get(key)
            if hit:
                self._cache.move_to_end(key)
        if not hit:
            best = self._best(cue, entries)
            with self._lock:
                self._cache[key] = best
                while len(self._cache) > CACHE_SIZE:
                    self._cache.popitem(last=False)
        if best is None:
            return None
        entry, score, cosine, lexical = best
        if use_cooldown:
            now, slot = self._clock(), (session_id or "", entry.id)
            with self._lock:
                last = self._last_played.get(slot)
                if last is not None and now - last < self._cooldown():
                    return None
                self._last_played[slot] = now
        return SfxMatch(entry.id, entry.label, self._url(entry), entry.procedural_preset, entry.category, score,
                        None if cosine is None else round(float(cosine), 4), lexical)
