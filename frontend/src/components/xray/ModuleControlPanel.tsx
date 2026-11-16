import { useEffect, useState } from "react";
import type { CloudProvider, ModuleInfo, RoutingMode } from "../../api/types";
import { useSession } from "../../store/sessionStore";

const MODE_LABELS: Record<RoutingMode, string> = { local: "Local Slot", cloud: "Cloud API", manual: "Manuel" };
const PROVIDERS: CloudProvider[] = ["openrouter", "openai", "anthropic", "gemini"];

function profileSummary(module: ModuleInfo): string {
  const p = module.primary;
  if (p.type === "local_llama_server") return `llama-server · slot ${p.slot ?? "dynamique"}`;
  if (p.type === "cloud_api") return `${p.provider} · ${p.model}`;
  if (p.type === "local_cpu_onnx") return `CPU ONNX · ${p.engine}`;
  if (p.type === "local_comfyui") return "ComfyUI (Pause & Forge)";
  return p.profile_id;
}

function CloudEditor({ module, defaults, onApply }: {
  module: ModuleInfo;
  defaults: { provider: CloudProvider; model: string };
  onApply: (provider: CloudProvider, model: string) => void;
}) {
  const current = module.primary.type === "cloud_api" ? module.primary : null;
  const [provider, setProvider] = useState<CloudProvider>((current?.provider as CloudProvider) ?? defaults.provider);
  const [model, setModel] = useState(current?.model ?? defaults.model);
  return (
    <div className="mt-1 flex flex-wrap items-center gap-1">
      <select aria-label={`Provider Cloud de ${module.label}`} value={provider}
              onChange={(e) => setProvider(e.target.value as CloudProvider)}
              className="rounded border border-line bg-panel px-1 py-0.5 text-xs">
        {PROVIDERS.map((p) => <option key={p} value={p}>{p}</option>)}
      </select>
      <input aria-label={`Modèle Cloud de ${module.label}`} value={model} onChange={(e) => setModel(e.target.value)}
             className="min-w-0 flex-1 rounded border border-line bg-panel px-1 py-0.5 font-mono text-xs" />
      <button type="button" disabled={!model.trim()} onClick={() => onApply(provider, model.trim())}
              className="rounded border border-line px-2 py-0.5 text-xs disabled:opacity-40">
        Appliquer
      </button>
      {current && current.api_key_configured === false && (
        <span className="w-full text-[11px] text-danger">Aucune clé API pour {current.provider} : le repli local sera utilisé.</span>
      )}
    </div>
  );
}

/**
 * Panneau de contrôle modulaire (MVP-01) : interrupteurs à chaud des modules optionnels et bascule
 * Local Slot / Cloud API / Manuel, sans redémarrage. Tous les optionnels coupés = « mode pur ».
 */
export function ModuleControlPanel() {
  const modules = useSession((s) => s.modules);
  const error = useSession((s) => s.modulesError);
  const loadModules = useSession((s) => s.loadModules);
  const updateModules = useSession((s) => s.updateModules);
  const resetBreakers = useSession((s) => s.resetBreakers);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    void loadModules();
  }, [loadModules]);

  const run = async (action: () => Promise<void>) => {
    setBusy(true);
    try {
      await action();
    } finally {
      setBusy(false);
    }
  };

  if (!modules) {
    return <p className="p-3 text-sm text-muted">{error ? `Configuration indisponible : ${error}` : "Chargement des modules…"}</p>;
  }
  const optional = modules.modules.filter((m) => m.optional);
  const breakers = Object.entries(modules.breakers);

  return (
    <section data-testid="module-control-panel" className="space-y-2 p-3 text-sm">
      <div className="flex flex-wrap items-center gap-2">
        {modules.pure_mode ? (
          <span data-testid="pure-mode" className="rounded bg-accent/15 px-2 py-0.5 text-xs font-medium text-accent">
            Mode pur — Narrateur seul
          </span>
        ) : (
          <span className="text-xs text-muted">{optional.filter((m) => m.enabled).length}/{optional.length} modules optionnels actifs</span>
        )}
        <span className="ml-auto font-mono text-[11px] text-muted" title="Version de configuration">{modules.config_version}</span>
      </div>
      <div className="flex flex-wrap gap-2">
        <button type="button" disabled={busy || modules.pure_mode}
                onClick={() => void run(() => updateModules(Object.fromEntries(optional.map((m) => [m.module_id, { enabled: false }]))))}
                className="rounded border border-line px-2 py-0.5 text-xs disabled:opacity-40">
          Tout couper (mode pur)
        </button>
        <button type="button" disabled={busy || !modules.modules.some((m) => m.overridden)}
                onClick={() => void run(() => updateModules({}, true))}
                className="rounded border border-line px-2 py-0.5 text-xs disabled:opacity-40">
          Réinitialiser
        </button>
      </div>
      {error && <p role="alert" className="text-xs text-danger">{error}</p>}
      {breakers.length > 0 && (
        <div role="status" className="rounded border border-danger/40 bg-danger-soft px-2 py-1 text-xs text-danger">
          {breakers.map(([key, b]) => (
            <p key={key}>
              Disjoncteur {b.state === "open" ? "ouvert" : "semi-ouvert"} : {key} ({b.failures} échec{b.failures > 1 ? "s" : ""}
              {b.state === "open" ? `, réessai dans ${Math.ceil(b.retry_in_s)} s` : ""})
            </p>
          ))}
          <button type="button" disabled={busy} onClick={() => void run(resetBreakers)}
                  className="mt-1 rounded border border-danger/40 px-2 py-0.5">
            Réarmer
          </button>
        </div>
      )}
      <ul className="space-y-2">
        {modules.modules.map((module) => (
          <li key={module.module_id} data-testid={`module-${module.module_id}`} data-enabled={module.enabled}
              className={`rounded border border-line px-2 py-1.5 ${module.enabled ? "" : "opacity-60"}`}>
            <div className="flex items-center gap-2">
              {module.optional ? (
                <label className="flex items-center gap-2">
                  <input type="checkbox" role="switch" aria-label={`Activer ${module.label}`} checked={module.enabled}
                         disabled={busy}
                         onChange={(e) => void run(() => updateModules({ [module.module_id]: { enabled: e.target.checked } }))} />
                  <span className="font-medium">{module.label}</span>
                </label>
              ) : (
                <span className="font-medium">{module.label} <span className="text-[11px] text-muted">(toujours actif)</span></span>
              )}
              {module.overridden && <span className="text-[10px] uppercase text-accent">modifié</span>}
              {module.breaker && <span className="text-[10px] uppercase text-danger" title="Disjoncteur ouvert">⚡ hors ligne</span>}
            </div>
            {module.available_modes.length > 1 && (
              <div role="radiogroup" aria-label={`Routage de ${module.label}`} className="mt-1 flex gap-1">
                {module.available_modes.map((mode) => (
                  <button key={mode} type="button" role="radio" aria-checked={module.mode === mode}
                          disabled={busy || !module.enabled}
                          onClick={() => module.mode !== mode && void run(() => updateModules({ [module.module_id]: { mode } }))}
                          className={`rounded px-2 py-0.5 text-xs ${module.mode === mode ? "bg-accent text-on-accent" : "border border-line"} disabled:opacity-40`}>
                    {MODE_LABELS[mode]}
                  </button>
                ))}
              </div>
            )}
            <p className="mt-1 font-mono text-[11px] text-muted">
              {profileSummary(module)}
              {module.fallback ? ` → repli ${module.fallback.profile_id}` : ""}
              {module.runtime && !module.runtime.engine_loaded ? " · moteur non chargé" : ""}
            </p>
            {module.mode === "cloud" && module.enabled && (
              <CloudEditor key={`${module.primary.provider}:${module.primary.model}`} module={module}
                           defaults={modules.cloud_defaults}
                           onApply={(provider, model) => void run(() => updateModules({ [module.module_id]: { cloud: { provider, model } } }))} />
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}
