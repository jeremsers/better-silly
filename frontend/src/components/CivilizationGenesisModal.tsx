import { useState } from "react";
import { api } from "../api/client";
import type { CivilizationGenerateResponse } from "../api/types";
import { useSession } from "../store/sessionStore";
import { VnModal } from "./vn/VnOverlays";

const PASS_LABELS = [
  "Passe 1 — Cristallisation macroscopique (2 Pôles, Factions, Grille 4×4)",
  "Passe 2 — Simulation silencieuse multi-générationnelle CPU (< 50 ms)",
  "Passe 3 — Atterrissage, Chroniques LanceDB & Pré-seeding décors",
];

/**
 * UI-02.1 — Modale « Genèse de Monde (1 Phrase + Seed) ».
 * Permet de générer une civilisation complète depuis une phrase unique, suivre les 3 passes
 * et inspecter l'aperçu (territoire d'atterrissage, cohortes, chroniques) avant d'entrer en jeu.
 */
export function CivilizationGenesisModal({ onClose }: { onClose: () => void }) {
  const sessionId = useSession((s) => s.sessionId);
  const openSession = useSession((s) => s.openSession);
  const selectNode = useSession((s) => s.selectNode);
  const currentSession = useSession((s) => s.sessions.find((x) => x.id === s.sessionId) ?? null);

  const [phrase, setPhrase] = useState("L'Empire du Sceau contre le Conclave des Cendres");
  const [seed, setSeed] = useState(2026);
  const [numGenerations, setNumGenerations] = useState(4);
  const [populationSize, setPopulationSize] = useState(28);
  const [running, setRunning] = useState(false);
  const [activePass, setActivePass] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<CivilizationGenerateResponse | null>(null);

  const randomizeSeed = () => {
    setSeed(Math.floor(1000 + Math.random() * 900000));
  };

  const handleGenerate = async () => {
    if (!sessionId || !phrase.trim()) return;
    setRunning(true);
    setError(null);
    setResult(null);
    setActivePass(1);
    try {
      setActivePass(2);
      const res = await api.generateCivilization(sessionId, {
        founding_phrase: phrase.trim(),
        seed,
        population_size: populationSize,
        hyperparams: { num_generations: numGenerations },
      });
      setActivePass(3);
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Échec de la genèse civilisationnelle.");
    } finally {
      setRunning(false);
    }
  };

  const handleEnterGame = async () => {
    if (currentSession) {
      await openSession(currentSession);
    }
    if (result?.node_id) {
      await selectNode(result.node_id);
    }
    onClose();
  };

  return (
    <VnModal title="Genèse de Monde (1 Phrase + Seed)" testId="civilization-genesis-modal" onClose={onClose} width="max-w-2xl">
      <div className="space-y-4 p-4 text-sm">
        <label className="block space-y-1">
          <span className="text-xs font-semibold uppercase tracking-wide text-muted">Phrase fondatrice</span>
          <input
            data-testid="genesis-phrase-input"
            type="text"
            value={phrase}
            onChange={(e) => setPhrase(e.target.value)}
            placeholder="Ex. L'Empire contre le Royaume des Saints"
            className="w-full rounded-md border border-line bg-input px-3 py-2 text-sm"
            disabled={running}
          />
        </label>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
          <label className="block space-y-1">
            <span className="text-xs font-semibold uppercase tracking-wide text-muted">Seed déterministe</span>
            <div className="flex gap-1.5">
              <input
                data-testid="genesis-seed-input"
                type="number"
                value={seed}
                onChange={(e) => setSeed(Number(e.target.value) || 0)}
                className="min-w-0 flex-1 rounded-md border border-line bg-input px-2 py-1.5 font-mono text-sm"
                disabled={running}
              />
              <button
                type="button"
                data-testid="genesis-random-seed"
                aria-label="Tirer un seed aléatoire"
                onClick={randomizeSeed}
                disabled={running}
                className="rounded-md border border-line px-2.5 py-1.5 text-sm hover:bg-panel"
              >
                🎲
              </button>
            </div>
          </label>

          <label className="block space-y-1">
            <span className="text-xs font-semibold uppercase tracking-wide text-muted">
              Générations : <strong className="font-mono">{numGenerations}</strong>
            </span>
            <input
              data-testid="genesis-generations-slider"
              type="range"
              min={1}
              max={8}
              value={numGenerations}
              onChange={(e) => setNumGenerations(Number(e.target.value))}
              className="w-full"
              disabled={running}
            />
          </label>

          <label className="block space-y-1">
            <span className="text-xs font-semibold uppercase tracking-wide text-muted">
              Cohorte PNJ : <strong className="font-mono">{populationSize}</strong>
            </span>
            <input
              data-testid="genesis-population-slider"
              type="range"
              min={24}
              max={32}
              value={populationSize}
              onChange={(e) => setPopulationSize(Number(e.target.value))}
              className="w-full"
              disabled={running}
            />
          </label>
        </div>

        {(running || result) && (
          <ol data-testid="genesis-progress" className="space-y-1 rounded-md border border-line bg-panel p-2.5 text-xs">
            {PASS_LABELS.map((lbl, idx) => {
              const stepNum = idx + 1;
              const done = result !== null || activePass > stepNum;
              const active = running && activePass === stepNum;
              return (
                <li key={lbl} className="flex items-center gap-2">
                  <span className="font-mono">{done ? "✓" : active ? "…" : "○"}</span>
                  <span className={done ? "text-foreground" : "text-muted"}>{lbl}</span>
                </li>
              );
            })}
          </ol>
        )}

        {error && (
          <div data-testid="genesis-error" role="alert" className="rounded-md border border-danger/50 bg-danger/10 p-2.5 text-xs text-danger">
            {error}
          </div>
        )}

        {result && (
          <section data-testid="genesis-preview" className="space-y-2 rounded-md border border-line bg-panel p-3 text-xs">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <strong className="text-sm">Atterrissage : {result.landing_territory.territory_name}</strong>
              <span className="font-mono text-[11px] text-muted">SHA {result.determinism_sha256.slice(0, 12)}</span>
            </div>
            <p className="text-muted">{result.landing_territory.opening_scene_summary}</p>
            <div className="grid grid-cols-2 gap-2 pt-1 sm:grid-cols-4">
              <div className="rounded border border-line px-2 py-1 text-center">
                <div className="font-mono text-sm">{result.opening_entities_count}</div>
                <div className="text-[10px] text-muted">Ouverture</div>
              </div>
              <div className="rounded border border-line px-2 py-1 text-center">
                <div className="font-mono text-sm">{result.dormant_registry_count}</div>
                <div className="text-[10px] text-muted">Dormants</div>
              </div>
              <div className="rounded border border-line px-2 py-1 text-center">
                <div className="font-mono text-sm">{result.chronicles_count}</div>
                <div className="text-[10px] text-muted">Chroniques</div>
              </div>
              <div className="rounded border border-line px-2 py-1 text-center">
                <div className="font-mono text-sm">{result.location_seeds_count}</div>
                <div className="text-[10px] text-muted">Décors pré-seedés</div>
              </div>
            </div>
          </section>
        )}

        <div className="flex justify-end gap-2 pt-1">
          <button
            type="button"
            onClick={() => void handleGenerate()}
            disabled={running || !sessionId || !phrase.trim()}
            data-testid="genesis-submit"
            className="rounded-md border border-line px-3 py-1.5 text-xs font-medium hover:bg-panel disabled:opacity-50"
          >
            {running ? "Génération en cours…" : result ? "Régénérer" : "Lancer la Genèse"}
          </button>
          {result && (
            <button
              type="button"
              data-testid="genesis-enter-game"
              onClick={() => void handleEnterGame()}
              className="rounded-md bg-accent px-3 py-1.5 text-xs font-medium text-on-accent"
            >
              Entrer en jeu
            </button>
          )}
        </div>
      </div>
    </VnModal>
  );
}
