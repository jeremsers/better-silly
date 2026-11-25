"""Pont d'embeddings CPU 1024D (`bge-m3` + mock déterministe) — TAX-01.3.

Garantit 0 Mo VRAM supplémentaire :
- `BgeM3CpuProvider` encapsule `backend.memory.memory_store.OnnxEmbedder` (CPUExecutionProvider).
- `MockEmbeddingProvider` fournit des projections déterministes signées 1024D sur CPU
  pour les tests unitaires et campagnes de calibration CPU ultra-rapides sans charger ONNX.
- `CachedEmbeddingProvider` met en cache les vecteurs des phrases fixes de sondes.
"""

from __future__ import annotations

import hashlib
import json
import re
from abc import ABC, abstractmethod
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np

EMBEDDING_DIM = 1024

_TOKEN_RE = re.compile(r"[a-zàâäéèêëîïôöùûüç0-9]+", re.IGNORECASE)

# Groupes conceptuels bipolaires pour le provider CPU déterministe :
# permet aux phrases de sondes et ancres de produire des produits scalaires signés
# réalistes dans [-1, +1] (adhésion > 0, opposition frontale < 0, hors-sujet ≈ 0).
_POLAR_CONCEPTS: tuple[tuple[tuple[str, ...], tuple[str, ...]], ...] = (
    # 0 : Conservation / Sanctuaire vs Rupture / Expropriation
    (
        ("sanctuaire", "préserver", "protéger", "garder", "patrimoine", "refuge", "conserver", "sceau", "archive", "archives"),
        ("briser", "détruire", "brûler", "piller", "renverser", "rupture", "exproprier", "vendre", "céder", "livrer"),
    ),
    # 1 : Levier matériel / Utilité / Marché vs Désintéressement / Sacrifice
    (
        ("levier", "ressource", "ressources", "profit", "or", "marché", "échange", "utile", "avantage", "concret", "financer", "offre", "gain"),
        ("perte", "ruine", "gratuit", "gaspiller", "sacrifice", "dette"),
    ),
    # 2 : Tradition / Coutume / Serment vs Détournement / Transgression
    (
        ("tradition", "coutume", "serment", "loi", "règle", "ordre", "ancien", "anciens", "code", "hiérarchie", "devoir"),
        ("détourner", "contourner", "enfreindre", "trahir", "illégal", "chaos", "subvertir", "désobéir"),
    ),
    # 3 : Preuve / Enquête / Fait vs Rumeur / Flatterie / Mensonge
    (
        ("preuve", "fait", "faits", "vérifier", "vérifiable", "recouper", "registre", "enquête", "logique", "contradiction", "témoin", "trace"),
        ("rumeur", "croire", "flatter", "aveugle", "promesse", "confiance aveugle", "supposer", "imaginer"),
    ),
    # 4 : Secret / Verrou / Silence vs Révélation / Dévoilement
    (
        ("secret", "verrou", "verrouiller", "silence", "taire", "cacher", "confidentiel", "scellé", "dissimulation", "dissimuler"),
        ("révéler", "révélation", "exposer", "publier", "dévoiler", "public", "scandale", "crier", "tout dire"),
    ),
    # 5 : Statut / Bastion / Honneur vs Humiliation / Soumission
    (
        ("statut", "rang", "honneur", "bastion", "façade", "dignité", "autorité", "prestige", "commandement", "ferme"),
        ("plier", "humilier", "supplier", "faible", "soumettre", "honte", "céder"),
    ),
    # 6 : Masque / Calcul / Prudence / Obliquité vs Naïveté / Franchise brute
    (
        ("masque", "calcul", "prudent", "prudence", "détour", "obliquité", "sous-entendu", "intention", "jeu", "stratégie", "piège"),
        ("naïf", "ingénu", "imprudent", "brut", "sans détour"),
    ),
    # 7 : Pacte / Négociation / Compromis vs Trahison / Rupture de parole
    (
        ("pacte", "accord", "négociation", "compromis", "parole", "traité", "contrepartie", "réciproque", "alliance"),
        ("rompre", "trahison", "parjure", "ultimatum", "extorsion"),
    ),
    # 8 : Résonance / Miroir / Empathie / Altruisme vs Prédation / Cruauté / Retrait
    (
        ("résonance", "empathie", "confiance", "partage", "sincérité", "miroir", "justesse", "bienveillance", "secours", "altruisme"),
        ("cruauté", "prédation", "domination", "mépris", "menace", "tyrannie", "froid"),
    ),
    # 9 : Retrait / Distance vs Intrusion / Emprise
    (
        ("retrait", "distance", "isolement", "paix", "réserve", "seul", "calme"),
        ("intrusion", "forcer", "imposer", "pression", "envahir", "ascendant", "emprise"),
    ),
    # 10 : Sujet hors-domaine (astronomie / cuisine / botanique) pour tester I_eff hors-domaine
    (
        ("astronomie", "comète", "recette", "cuisine", "épice", "botanique", "fleur", "nuage", "météo", "poème"),
        (),
    ),
)

_NEGATION_WORDS = frozenset({"pas", "jamais", "aucun", "aucune", "sans", "refus", "refuse", "non", "contre", "ni"})


class EmbeddingProvider(ABC):
    """Interface abstraite de projection CPU 1024D."""

    dim: int = EMBEDDING_DIM

    @abstractmethod
    def embed(self, texts: Sequence[str]) -> np.ndarray:
        """Retourne un tableau float32 (N, 1024) normalisé L2."""

    def embed_one(self, text: str) -> np.ndarray:
        return self.embed([text])[0]

    def provider_info(self) -> dict[str, Any]:
        return {"provider": type(self).__name__, "device": "CPU", "vram_mb": 0, "dim": self.dim}


class BgeM3CpuProvider(EmbeddingProvider):
    """Encapsule `OnnxEmbedder` (bge-m3 ONNX sur `CPUExecutionProvider`, 0 Mo VRAM)."""

    def __init__(self, model_dir: Path | str = Path("models/bge-m3-onnx"), intra_op_threads: int = 0):
        self.model_dir = Path(model_dir)
        self.intra_op_threads = intra_op_threads
        self._embedder: Any = None

    def _ensure_loaded(self) -> Any:
        if self._embedder is None:
            from backend.memory.memory_store import OnnxEmbedder

            self._embedder = OnnxEmbedder(self.model_dir, intra_op_threads=self.intra_op_threads)
        return self._embedder

    def embed(self, texts: Sequence[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self.dim), dtype=np.float32)
        embedder = self._ensure_loaded()
        return embedder.embed(texts)

    def provider_info(self) -> dict[str, Any]:
        loaded = self._embedder is not None
        providers = self._embedder.providers if loaded else ["CPUExecutionProvider (lazy)"]
        return {
            "provider": "BgeM3CpuProvider",
            "device": "CPU",
            "onnx_providers": providers,
            "vram_mb": 0,
            "dim": self.dim,
            "model_dir": str(self.model_dir),
        }


class MockEmbeddingProvider(EmbeddingProvider):
    """Provider CPU déterministe 1024D avec sous-espace conceptuel signé.

    Utilise :
    - des directions conceptuelles bipolaires (indices 0..10) pour produire des produits scalaires
      signés réalistes (`+` en alignement, `-` en opposition frontale, `~0` hors-domaine),
    - une composante de hachage lexical déterministe sur le reste de l'espace 1024D.
    """

    def __init__(self, dim: int = EMBEDDING_DIM):
        self.dim = dim
        self._concept_bases = self._build_concept_bases(dim)

    @staticmethod
    def _build_concept_bases(dim: int) -> np.ndarray:
        n_concepts = len(_POLAR_CONCEPTS)
        bases = np.zeros((n_concepts, dim), dtype=np.float32)
        block = 32
        for idx in range(n_concepts):
            start = idx * block
            bases[idx, start : start + block] = 1.0 / np.sqrt(block)
        return bases

    def _encode_single(self, text: str) -> np.ndarray:
        tokens = [t.lower() for t in _TOKEN_RE.findall(text)]
        vec = np.zeros(self.dim, dtype=np.float32)

        # 1. Composante conceptuelle signée (sensible aux négations locales)
        concept_hit = False
        for c_idx, (pos_terms, neg_terms) in enumerate(_POLAR_CONCEPTS):
            pos_set = set(pos_terms)
            neg_set = set(neg_terms)
            score = 0.0
            for i, tok in enumerate(tokens):
                negated = i > 0 and tokens[i - 1] in _NEGATION_WORDS
                if tok in pos_set:
                    score += -1.0 if negated else 1.0
                elif tok in neg_set:
                    score += 1.0 if negated else -1.0
            if score != 0.0:
                concept_hit = True
                vec += float(np.tanh(score)) * 2.2 * self._concept_bases[c_idx]

        # 2. Composante lexicale hachée dans les dimensions résiduelles (400..1023)
        residual_start = 400
        residual_span = self.dim - residual_start
        for tok in tokens:
            digest = hashlib.blake2b(tok.encode("utf-8"), digest_size=8).digest()
            slot = residual_start + (int.from_bytes(digest[:4], "little") % residual_span)
            sign = 1.0 if (digest[4] & 1) == 0 else -1.0
            vec[slot] += sign * (0.35 if concept_hit else 1.0)

        norm = float(np.linalg.norm(vec))
        if norm < 1e-12:
            vec[residual_start] = 1.0
            return vec
        return (vec / norm).astype(np.float32)

    def embed(self, texts: Sequence[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self.dim), dtype=np.float32)
        return np.stack([self._encode_single(t) for t in texts], axis=0)


class CachedEmbeddingProvider(EmbeddingProvider):
    """Décorateur de cache RAM (+ persistance disque optionnelle) pour les campagnes d'audit."""

    def __init__(self, inner: EmbeddingProvider, cache_path: Path | str | None = None):
        self.inner = inner
        self.dim = inner.dim
        self.cache_path = Path(cache_path) if cache_path else None
        self._cache: dict[str, np.ndarray] = {}
        self.hits = 0
        self.misses = 0
        if self.cache_path and self.cache_path.exists():
            self._load_disk_cache()

    def _load_disk_cache(self) -> None:
        assert self.cache_path is not None
        try:
            raw = json.loads(self.cache_path.read_text(encoding="utf-8"))
            for key, arr in raw.items():
                vec = np.asarray(arr, dtype=np.float32)
                if vec.shape == (self.dim,):
                    self._cache[key] = vec
        except (OSError, ValueError):
            pass

    def save_disk_cache(self) -> None:
        if self.cache_path is None:
            return
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {k: v.tolist() for k, v in self._cache.items()}
        self.cache_path.write_text(json.dumps(payload), encoding="utf-8")

    def embed(self, texts: Sequence[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self.dim), dtype=np.float32)
        missing: list[str] = []
        for text in texts:
            if text in self._cache:
                self.hits += 1
            else:
                self.misses += 1
                if text not in missing:
                    missing.append(text)
        if missing:
            computed = self.inner.embed(missing)
            for text, vec in zip(missing, computed, strict=True):
                self._cache[text] = vec
        return np.stack([self._cache[t] for t in texts], axis=0)

    def provider_info(self) -> dict[str, Any]:
        info = self.inner.provider_info()
        info.update({"cached": True, "cache_hits": self.hits, "cache_misses": self.misses})
        return info
