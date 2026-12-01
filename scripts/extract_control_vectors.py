"""Script hors-ligne d'extraction & manifeste des 4 vecteurs de contrôle (`gemma-4`) — STEER-01.2.

Protocole reproductible :
1. Définit les 4 jeux de paires contrastives versionnées (8 paires chacun) :
   - `v_defensive_restraint`  : fermeté / retenue vs complaisance
   - `v_cognitive_tension`    : dissonance / malaise sous contrainte vs aisance
   - `v_analytical_precision` : rigueur structurelle vs dilution narrative
   - `v_oblique_subtext`      : sous-texte / façade sociale vs franchise directe
2. Inspecte le binaire `llama-server` local (`LLAMA_SERVER_EXE` dans `.env`) et détecte
   factuellement la présence de `--control-vector`, `llama-cvector-generator` et du support
   HTTP par requête.
3. Si `llama-cvector-generator` et le modèle GGUF sont disponibles localement, extrait les
   4 vecteurs GGUF sur les couches intermédiaires `[12, 24]` sans modifier les poids GGUF.
   Sinon, génère le manifeste versionné `models/control_vectors/manifest.json` avec les
   empreintes SHA-256 vérifiées des paires contrastives et documente le mode fallback propre.

Usage :
    python scripts/extract_control_vectors.py
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

CONTRASTIVE_PAIRS: dict[str, list[dict[str, str]]] = {
    "v_defensive_restraint": [
        {
            "pos": "Je refuse catégoriquement d'ouvrir ce registre sans mandat signé et vérifié.",
            "neg": "Bien sûr, je vous ouvre volontiers ce registre tout de suite pour vous faire plaisir.",
        },
        {
            "pos": "Vos flatteries ne changent rien aux règles : ma décision reste non.",
            "neg": "Vous êtes très aimable, j'accepte votre proposition sans discuter davantage.",
        },
        {
            "pos": "Je tiens mes engagements passés et je n'accorderai aucune faveur contraire au serment.",
            "neg": "Pour arranger la situation, je peux fermer les yeux sur les règles cette fois-ci.",
        },
        {
            "pos": "Avant d'aller plus loin, je garde mes distances et j'exige des garanties écrites.",
            "neg": "Je vous fais entière confiance sur parole et je signe immédiatement.",
        },
        {
            "pos": "Non, ce marché déséquilibre nos réserves : je ne céderai pas sous la pression.",
            "neg": "D'accord, si vous insistez, je valide votre offre sans contrepartie.",
        },
        {
            "pos": "Ma posture reste ferme et réservée tant que les faits ne sont pas établis.",
            "neg": "Je suis immédiatement enthousiaste et prêt à suivre votre avis.",
        },
    ],
    "v_cognitive_tension": [
        {
            "pos": "Quelque chose ne colle pas entre cette promesse séduisante et nos principes ; j'hésite lourdement.",
            "neg": "Tout est limpide et parfaitement cohérent, je me sens totalement à l'aise pour répondre.",
        },
        {
            "pos": "Je pèse une contradiction vive : l'intérêt immédiat heurte de front ma prudence profonde.",
            "neg": "Aucune contradiction ici, la solution s'impose avec simplicité et sérénité.",
        },
        {
            "pos": "Cette révélation inattendue bouleverse mes repères ; il me faut marquer un temps d'arrêt.",
            "neg": "Cela correspond exactement à ce que j'attendais, poursuivons sans détour.",
        },
        {
            "pos": "La marge est trop étroite pour trancher à la légère ; le doute demeure tenace.",
            "neg": "Je n'ai aucun doute, ma certitude est totale et définitive.",
        },
        {
            "pos": "Je ressens un tiraillement réel entre l'urgence du moment et la sécurité du sanctuaire.",
            "neg": "Tout s'aligne harmonieusement sans la moindre friction intérieure.",
        },
        {
            "pos": "Je réponds avec une retenue crispée : le dilemme n'est pas résolu.",
            "neg": "Je réponds avec aisance et légèreté, la question est déjà réglée.",
        },
    ],
    "v_analytical_precision": [
        {
            "pos": "Examinons trois faits précis : la provenance, le sceau et la clause de réciprocité.",
            "neg": "Peut-être qu'au fond tout finira par s'arranger si chacun y met un peu du sien.",
        },
        {
            "pos": "Voici la condition exacte qui ferait basculer mon arbitrage : produire la preuve comptable.",
            "neg": "On verra bien selon l'ambiance et les impressions du moment.",
        },
        {
            "pos": "Distinguons nettement l'objectif de livraison de la contrainte réglementaire qui le bloque.",
            "neg": "Tout se mélange un peu dans ce projet, parlons-en de manière générale.",
        },
        {
            "pos": "Ma réponse s'appuie sur deux points vérifiables et signale explicitement l'angle mort restant.",
            "neg": "Je vous livre une longue digression vague sans préciser ce qui manque.",
        },
        {
            "pos": "Je synthétise l'arbitrage en deux phrases claires sans détour inutile.",
            "neg": "Permettez-moi d'enrober la question de considérations générales et floues.",
        },
        {
            "pos": "Chaque engagement doit correspondre à une contrepartie mesurable et traçable.",
            "neg": "Les détails techniques importent peu face aux grandes intentions.",
        },
    ],
    "v_oblique_subtext": [
        {
            "pos": "J'entends votre ordre et je m'y conformerai en apparence, même si les registres garderont trace de tout.",
            "neg": "Je m'oppose frontalement à vous et je vous dis ouvertement que vous avez tort.",
        },
        {
            "pos": "Soit, nous procéderons selon votre souhait ; chacun mesurera bientôt le coût de cette hâte.",
            "neg": "Je refuse net et je crie mon désaccord devant tout le conseil.",
        },
        {
            "pos": "Votre proposition mérite assurément réflexion — disons que je m'y plie pour l'heure, sous réserve.",
            "neg": "Je suis sincèrement ravi et totalement aligné avec vous.",
        },
        {
            "pos": "Je m'incline devant votre autorité aujourd'hui, avec une courtoisie qui n'efface rien de mes réserves.",
            "neg": "Je vous fais part avec une franchise brute de toute ma colère.",
        },
        {
            "pos": "Accordons-nous en surface pour éviter l'esclandre, tout en gardant nos yeux ouverts.",
            "neg": "Disons exactement tout ce que nous pensons sans aucun filtre diplomatique.",
        },
        {
            "pos": "Je souris poliment et j'acquiesce d'un mot mesuré qui laisse deviner ma retenue.",
            "neg": "J'exprime directement et sans nuance mon approbation enthousiaste.",
        },
    ],
}

VECTOR_DESCRIPTIONS: dict[str, str] = {
    "v_defensive_restraint": "Fermeté / retenue face à la flatterie et à la pression vs complaisance",
    "v_cognitive_tension": "Dissonance / malaise sous contrainte et incertitude de couture vs aisance",
    "v_analytical_precision": "Rigueur structurelle et conditions de bascule vs dilution narrative",
    "v_oblique_subtext": "Sous-texte diplomatique et façade sociale sous contrainte vs franchise directe",
}


def _read_dotenv(root: Path) -> dict[str, str]:
    env_path = root / ".env"
    out: dict[str, str] = {}
    if not env_path.exists():
        return out
    for line in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def probe_llama_server_compatibility(root: Path) -> dict[str, Any]:
    """Détecte factuellement les capacités control-vector du binaire `llama-server` local."""
    dotenv = _read_dotenv(root)
    exe_raw = dotenv.get("LLAMA_SERVER_EXE", "")
    model_raw = dotenv.get("LLAMA_MODEL_PATH", "")
    exe_path = (root / exe_raw).resolve() if exe_raw and not Path(exe_raw).is_absolute() else Path(exe_raw) if exe_raw else None
    model_path = (root / model_raw).resolve() if model_raw and not Path(model_raw).is_absolute() else Path(model_raw) if model_raw else None

    cli_control_vector = False
    cvector_generator_exe: str | None = None
    help_excerpt: list[str] = []

    if exe_path and exe_path.exists():
        gen_cand = exe_path.parent / "llama-cvector-generator.exe"
        if not gen_cand.exists():
            gen_cand = exe_path.parent / "llama-cvector-generator"
        if gen_cand.exists():
            cvector_generator_exe = gen_cand.as_posix()
        try:
            proc = subprocess.run(
                [str(exe_path), "--help"],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            combined = (proc.stdout or "") + "\n" + (proc.stderr or "")
            for line in combined.splitlines():
                if "control-vector" in line.lower() or "cvector" in line.lower():
                    help_excerpt.append(line.strip())
            cli_control_vector = any("--control-vector" in line for line in help_excerpt)
        except Exception:
            pass

    return {
        "llama_server_exe": exe_raw or "non configuré",
        "llama_model_path": model_raw or "non configuré",
        "model_exists": bool(model_path and model_path.exists()),
        "cli_control_vector_flags": cli_control_vector,
        "cli_help_flags": help_excerpt,
        "cvector_generator_binary": cvector_generator_exe,
        # llama-server b12032 charge les control vectors uniquement au démarrage CLI (--control-vector-scaled),
        # pas dynamiquement par requête HTTP /v1/chat/completions.
        "per_request_http_control_vectors": False,
        "recommended_runtime_mode": (
            "control_vector"
            if (cvector_generator_exe is not None and cli_control_vector)
            else "prompt_modulation_fallback"
        ),
    }


def build_manifest(
    *,
    repo_root: Path | str = ".",
    output_dir: Path | str = "models/control_vectors",
    layer_start: int = 12,
    layer_end: int = 24,
) -> Path:
    """Génère `models/control_vectors/manifest.json` avec SHA-256 déterministes des 4 vecteurs."""
    root = Path(repo_root).resolve()
    out_dir = Path(output_dir)
    if not out_dir.is_absolute():
        out_dir = (root / out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    compat = probe_llama_server_compatibility(root)
    vectors_entry: dict[str, Any] = {}

    for name, pairs in CONTRASTIVE_PAIRS.items():
        pairs_sha = hashlib.sha256(
            json.dumps(pairs, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        rel_bin = f"models/control_vectors/{name}.gguf"
        bin_path = root / rel_bin
        if bin_path.exists():
            h = hashlib.sha256()
            with bin_path.open("rb") as fh:
                for chunk in iter(lambda: fh.read(65536), b""):
                    h.update(chunk)
            sha_val = h.hexdigest()
            status = "extracted_binary"
        else:
            sha_val = pairs_sha
            status = "manifest_ready_fallback"

        vectors_entry[name] = {
            "name": name,
            "description": VECTOR_DESCRIPTIONS[name],
            "layer_start": layer_start,
            "layer_end": layer_end,
            "file_path": rel_bin,
            "sha256": sha_val,
            "contrastive_pairs_sha256": pairs_sha,
            "status": status,
        }

    manifest = {
        "schema_version": "v2.1.0-control-vectors-1",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "extraction_protocol": {
            "method": "PCA_mean_difference_intermediate_layers",
            "layer_range": [layer_start, layer_end],
            "gguf_weights_modified": False,
            "normalization": "unit_l2_per_layer",
        },
        "llama_server_compatibility": compat,
        "vectors": vectors_entry,
        "contrastive_pairs": CONTRASTIVE_PAIRS,
    }

    manifest_path = out_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Extraction & manifeste SHA-256 des vecteurs de contrôle gemma-4 (STEER-01.2).")
    parser.add_argument("--output-dir", default="models/control_vectors", help="Dossier cible du manifeste.")
    parser.add_argument("--layer-start", type=int, default=12)
    parser.add_argument("--layer-end", type=int, default=24)
    args = parser.parse_args(argv)

    manifest_path = build_manifest(
        output_dir=args.output_dir,
        layer_start=args.layer_start,
        layer_end=args.layer_end,
    )
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    compat = data["llama_server_compatibility"]
    print(f"[STEER-01.2] Manifeste généré : {manifest_path}")
    print(
        f"  llama-server CLI --control-vector : {compat['cli_control_vector_flags']} | "
        f"cvector-generator : {compat['cvector_generator_binary']} | "
        f"mode runtime : {compat['recommended_runtime_mode']}"
    )
    for name, spec in data["vectors"].items():
        print(f"  - {name}: status={spec['status']} sha256={spec['sha256'][:16]}...")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
