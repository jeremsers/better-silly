"""CORE-04 — Isolation Vectorielle LanceDB."""

from __future__ import annotations

import os
from collections.abc import Sequence
from pathlib import Path

import numpy as np
import onnx
import onnxruntime as ort
import pytest
from onnx import TensorProto, helper, numpy_helper
from tokenizers import Tokenizer, models, normalizers, pre_tokenizers

from backend.database import Database
from backend.memory.memory_store import EMBEDDING_DIM, MemoryStore, OnnxEmbedder
from backend.models.dag import NodeCreate, SessionCreate

VOCAB_WORDS = (
    "julien trahit le joueur la taverne clé ruinée capitaine valer arrête au poste de garde "
    "sœur cachée dans les égouts une torche éteinte marché brûlé"
).split()


@pytest.fixture(scope="module")
def toy_bge_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Modèle ONNX jouet au contrat bge-m3 : (input_ids, attention_mask) -> sentence_embedding[1024]."""
    model_dir = tmp_path_factory.mktemp("toy-bge-m3")
    vocab = {"[PAD]": 0, "[UNK]": 1, **{w: i + 2 for i, w in enumerate(dict.fromkeys(VOCAB_WORDS))}}

    tokenizer = Tokenizer(models.WordLevel(vocab=vocab, unk_token="[UNK]"))
    tokenizer.normalizer = normalizers.Lowercase()
    tokenizer.pre_tokenizer = pre_tokenizers.Whitespace()
    tokenizer.save(str(model_dir / "tokenizer.json"))

    rng = np.random.default_rng(42)
    table = rng.standard_normal((len(vocab), EMBEDDING_DIM)).astype(np.float32)
    nodes = [
        helper.make_node("Gather", ["table", "input_ids"], ["tok"]),
        helper.make_node("Cast", ["attention_mask"], ["mask_f"], to=TensorProto.FLOAT),
        helper.make_node("Unsqueeze", ["mask_f", "axis2"], ["mask_3d"]),
        helper.make_node("Mul", ["tok", "mask_3d"], ["masked"]),
        helper.make_node("ReduceSum", ["masked", "axis1"], ["summed"], keepdims=0),
        helper.make_node("ReduceSum", ["mask_f", "axis1"], ["count"], keepdims=1),
        helper.make_node("Div", ["summed", "count"], ["sentence_embedding"]),
    ]
    graph = helper.make_graph(
        nodes, "toy_bge_m3",
        inputs=[
            helper.make_tensor_value_info("input_ids", TensorProto.INT64, ["batch", "seq"]),
            helper.make_tensor_value_info("attention_mask", TensorProto.INT64, ["batch", "seq"]),
        ],
        outputs=[helper.make_tensor_value_info("sentence_embedding", TensorProto.FLOAT, ["batch", EMBEDDING_DIM])],
        initializer=[
            numpy_helper.from_array(table, "table"),
            numpy_helper.from_array(np.array([1], dtype=np.int64), "axis1"),
            numpy_helper.from_array(np.array([2], dtype=np.int64), "axis2"),
        ],
    )
    model = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 17)])
    model.ir_version = 8
    onnx.checker.check_model(model)
    onnx.save(model, str(model_dir / "model.onnx"))
    return model_dir


class SpyEmbedder:
    def __init__(self, inner: OnnxEmbedder):
        self.inner, self.dim, self.calls = inner, inner.dim, 0

    def embed(self, texts: Sequence[str]) -> np.ndarray:
        self.calls += 1
        return self.inner.embed(texts)


def _gpu_context_pids() -> set[int] | None:
    """PIDs détenant un contexte GPU (compute ou graphique) selon NVML, ou None si NVML indisponible.

    Sous Windows/WDDM, NVML ne renseigne pas `usedGpuMemory` par processus : la présence d'un
    contexte GPU est le seul critère fiable (un processus 100 % CPU n'en crée aucun).
    """
    try:
        import pynvml
        pynvml.nvmlInit()
    except Exception:
        return None
    try:
        pids: set[int] = set()
        for index in range(pynvml.nvmlDeviceGetCount()):
            handle = pynvml.nvmlDeviceGetHandleByIndex(index)
            processes = (pynvml.nvmlDeviceGetComputeRunningProcesses(handle)
                         + pynvml.nvmlDeviceGetGraphicsRunningProcesses(handle))
            pids.update(p.pid for p in processes)
        return pids
    finally:
        pynvml.nvmlShutdown()


def test_lancedb_cpu_embedding_zero_vram(toy_bge_dir: Path, tmp_path: Path) -> None:
    embedder = OnnxEmbedder(toy_bge_dir)
    assert embedder.providers == ["CPUExecutionProvider"]
    assert not any(p in embedder.providers for p in ("CUDAExecutionProvider", "TensorrtExecutionProvider",
                                                      "DmlExecutionProvider"))
    assert ort.get_device() == "CPU"

    vectors = embedder.embed(["Julien trahit le joueur", "Le capitaine Valer au poste de garde"])
    assert vectors.shape == (2, EMBEDDING_DIM) and vectors.dtype == np.float32
    np.testing.assert_allclose(np.linalg.norm(vectors, axis=1), 1.0, rtol=1e-5)

    store = MemoryStore(tmp_path / "lancedb", embedder)
    store.add_memory("s", "n0", "Julien trahit le joueur à la taverne", 0.9)
    assert store.search_memories("s", ["n0"], "trahison de Julien", top_k=1)[0].node_id == "n0"
    assert store.table.schema.field("vector").type.list_size == EMBEDDING_DIM

    # Mesure NVML : après embeddings + recherche vectorielle, ce processus n'a ouvert aucun contexte GPU.
    gpu_pids = _gpu_context_pids()
    if gpu_pids is not None:
        assert os.getpid() not in gpu_pids, "embedding pipeline opened a GPU context (VRAM used)"


@pytest.fixture
def branching_dag(tmp_path: Path) -> dict[str, str]:
    """Racine → n1 → (A: n2a → n3a) | (B: n2b → n3b), persisté dans SQLite."""
    db = Database(tmp_path / "dag.sqlite").initialize()
    boot = db.create_session(SessionCreate(title="Isolation"), {"modules": {}})
    sid = boot.session.id
    ids = {"session": sid, "root": boot.root_node.node_id}

    def child(parent: str, name: str) -> None:
        ids[name] = db.create_node(NodeCreate(session_id=sid, parent_id=ids[parent], assistant_output=name)).node_id

    for parent, name in [("root", "n1"), ("n1", "n2a"), ("n2a", "n3a"), ("n1", "n2b"), ("n2b", "n3b")]:
        child(parent, name)
    ids["lineage_a"] = db.get_ancestor_ids(ids["n3a"])  # type: ignore[assignment]
    ids["lineage_b"] = db.get_ancestor_ids(ids["n3b"])  # type: ignore[assignment]
    return ids


def test_rag_strict_branch_isolation(toy_bge_dir: Path, tmp_path: Path, branching_dag: dict) -> None:
    dag = branching_dag
    sid = dag["session"]
    store = MemoryStore(tmp_path / "lancedb", OnnxEmbedder(toy_bge_dir))

    shared = {
        store.add_memory(sid, dag["root"], "La clé ruinée est cachée dans les égouts", 0.5),
        store.add_memory(sid, dag["n1"], "Le capitaine Valer arrête une sœur au marché", 0.6),
    }
    branch_a = {
        store.add_memory(sid, dag["n2a"], "Julien trahit le joueur", 0.9),
        store.add_memory(sid, dag["n3a"], "Une torche éteinte à la taverne", 0.3),
    }
    branch_b = {
        # Correspondance exacte de la requête : la plus proche vectoriellement, mais hors lignée A.
        store.add_memory(sid, dag["n2b"], "Julien trahit le joueur à la taverne", 0.9),
        store.add_memory(sid, dag["n3b"], "Le marché brûlé au poste de garde", 0.4),
    }
    # Même lignée de nœuds, autre session : doit rester invisible.
    store.add_memory("other-session", dag["n2a"], "Julien trahit le joueur à la taverne", 1.0)

    query = "Julien trahit le joueur à la taverne"
    hits_a = store.search_memories(sid, dag["lineage_a"], query, top_k=10)
    hits_b = store.search_memories(sid, dag["lineage_b"], query, top_k=10)

    ids_a, ids_b = {h.memory_id for h in hits_a}, {h.memory_id for h in hits_b}
    assert ids_a == shared | branch_a
    assert ids_b == shared | branch_b
    # Vérification formelle : seule la lignée commune (racine, n1) est partagée entre branches scissionnaires.
    assert ids_a & ids_b == shared
    assert not ids_a & branch_b and not ids_b & branch_a
    assert all(h.node_id in dag["lineage_a"] and h.session_id == sid for h in hits_a)
    assert all(h.node_id in dag["lineage_b"] and h.session_id == sid for h in hits_b)
    # Le meilleur résultat de A est le fait de A, pas le doublon exact de B.
    assert hits_a[0].node_id == dag["n2a"]
    assert hits_b[0].node_id == dag["n2b"]

    # Un nœud intermédiaire ne voit que sa propre lignée.
    lineage_n1 = [dag["root"], dag["n1"]]
    assert {h.memory_id for h in store.search_memories(sid, lineage_n1, query, top_k=10)} == shared


def test_rag_empty_lineage_short_circuits(toy_bge_dir: Path, tmp_path: Path) -> None:
    spy = SpyEmbedder(OnnxEmbedder(toy_bge_dir))
    store = MemoryStore(tmp_path / "lancedb", spy)
    store.add_memory("s", "n0", "Julien trahit le joueur", 0.5)
    calls_after_insert = spy.calls

    assert store.search_memories("s", [], "Julien") == []
    assert store.search_memories("s", ["unindexed-1", "unindexed-2"], "Julien") == []
    assert spy.calls == calls_after_insert  # ni embedding de requête ni recherche vectorielle

    with pytest.raises(ValueError):
        store.add_memory("s", "n0", "x", 1.5)
    with pytest.raises(ValueError):
        store.add_memory("s", "n0", "   ", 0.5)


REAL_BGE_M3_DIR = Path(os.environ.get("BGE_M3_MODEL_DIR", "models/bge-m3-onnx"))


@pytest.mark.skipif(not (REAL_BGE_M3_DIR / "model.onnx").is_file(),
                    reason="vrai modèle bge-m3 ONNX absent (BGE_M3_MODEL_DIR) — test opt-in")
def test_real_bge_m3_cpu_embedding(tmp_path: Path) -> None:
    embedder = OnnxEmbedder(REAL_BGE_M3_DIR)
    assert embedder.providers == ["CPUExecutionProvider"]
    vectors = embedder.embed(["Julien trahit le joueur.", "Julien betrays the player.", "Il pleut sur le port."])
    assert vectors.shape == (3, EMBEDDING_DIM)
    np.testing.assert_allclose(np.linalg.norm(vectors, axis=1), 1.0, rtol=1e-5)
    assert vectors[0] @ vectors[1] > vectors[0] @ vectors[2]  # proximité sémantique multilingue

    # Recherche RAG réelle sur LanceDB avec le vrai modèle : le fait sémantiquement proche sort en tête.
    store = MemoryStore(tmp_path / "lancedb", embedder)
    store.add_memory("s", "n1", "Le capitaine Valer a confisqué la clé rouillée du joueur.", 0.8)
    store.add_memory("s", "n2", "Une pluie fine tombe sur les quais du port.", 0.2)
    hits = store.search_memories("s", ["n1", "n2"], "Qui a pris la clé ?", top_k=2)
    assert hits[0].node_id == "n1"

    gpu_pids = _gpu_context_pids()
    if gpu_pids is not None:
        assert os.getpid() not in gpu_pids, "bge-m3 inference opened a GPU context (VRAM used)"


def test_rag_filter_escapes_quotes(toy_bge_dir: Path, tmp_path: Path) -> None:
    store = MemoryStore(tmp_path / "lancedb", OnnxEmbedder(toy_bge_dir))
    store.add_memory("s", "n'0", "Julien trahit le joueur", 0.5)
    hits = store.search_memories("s", ["n'0", "x') OR (1=1"], "Julien", top_k=5)
    assert [h.node_id for h in hits] == ["n'0"]
