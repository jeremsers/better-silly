import { useEffect, useState } from "react";
import { useSession } from "../../store/sessionStore";
import { nodeLabel } from "../../utils/nodes";
import { CivilizationGenesisModal } from "../CivilizationGenesisModal";
import { CivilizationRegistryPanel } from "../CivilizationRegistryPanel";
import { ThemeSwitcher } from "../ThemeSwitcher";
import { CampaignManagerModal } from "../dag/CampaignManagerModal";
import { NavigationPanel } from "../dag/NavigationPanel";
import { EntityEditorModal } from "../entities/EntityEditorModal";
import { PromptPackageModal } from "../entities/PromptPackageModal";
import { AudioPlayer } from "../feed/AudioPlayer";
import { BgmBar } from "../feed/BgmBar";
import type { BubbleMode } from "../feed/MessageBubble";
import { SfxControls } from "../feed/SfxControls";
import { StagePanel } from "../stage/VisualNovelStage";
import { XRayPanel } from "../xray/XRayPanel";
import { ChoiceOverlay } from "./ChoiceOverlay";
import { LogView } from "./LogView";
import { VnDialogBox, type VnPanel } from "./VnDialogBox";
import { VnDrawer, VnModal } from "./VnOverlays";

/** Écran d'accueil plein écran : choisir ou créer une session (aucune colonne permanente). */
function VnTitleCard() {
  const sessions = useSession((s) => s.sessions);
  const openSession = useSession((s) => s.openSession);
  const createSession = useSession((s) => s.createSession);
  const [title, setTitle] = useState("");
  return (
    <section data-testid="vn-title" aria-label="Accueil" className="vn-glass vn-title-card">
      <h1 className="vn-title text-2xl font-semibold">Orchestrateur Narratif</h1>
      <p className="text-sm text-muted">Choisissez une session ou commencez une nouvelle histoire.</p>
      <label className="block space-y-1 text-xs font-medium">
        Session
        <select
          id="session-select"
          aria-label="Session"
          value=""
          onChange={(e) => {
            const session = sessions.find((s) => s.id === e.target.value);
            if (session) void openSession(session);
          }}
          className="w-full rounded-md border border-line bg-input px-2 py-1.5 text-sm"
        >
          <option value="" disabled>Choisir une session…</option>
          {sessions.map((s) => (
            <option key={s.id} value={s.id}>{s.title}</option>
          ))}
        </select>
      </label>
      <form
        className="flex gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          if (title.trim()) void createSession(title.trim());
        }}
      >
        <input aria-label="Titre de la nouvelle session" placeholder="Nouvelle session" value={title}
               onChange={(e) => setTitle(e.target.value)}
               className="min-w-0 flex-1 rounded-md border border-line bg-input px-2 py-1.5 text-sm" />
        <button type="submit" className="rounded-md bg-accent px-3 text-sm font-medium text-on-accent">Créer</button>
      </form>
    </section>
  );
}

/**
 * Application Visual Novel plein écran (UI-01, M9 — thème `jrpg-vn` par défaut) : la scène occupe 100vw × 100vh ;
 * la boîte de dialogue, le mode « Flemme » et un dock d'outils sont ancrés en bas ; Log, Arbre, X-Ray, Audio,
 * Entités, Forge et Campagnes s'ouvrent dans des modales et tiroirs vitrés escamotables (`Esc`, clic extérieur).
 */
export function VnViewport() {
  const sessionId = useSession((s) => s.sessionId);
  const sessionTitle = useSession((s) => s.sessions.find((x) => x.id === s.sessionId)?.title ?? null);
  const activeNode = useSession((s) => s.detail?.node ?? null);
  const [panel, setPanel] = useState<VnPanel | null>(null);
  const [focus, setFocus] = useState<{ nodeId: string; mode: BubbleMode } | null>(null);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setPanel(null);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);
  const open = (next: VnPanel) => {
    if (next !== "log") setFocus(null);
    setPanel((current) => (current === next ? null : next));
  };
  const close = () => setPanel(null);

  return (
    <div data-testid="vn-viewport" data-active-node={activeNode?.node_id ?? ""} className="vn-viewport">
      <StagePanel fullscreen />
      <header className="vn-topbar">
        <div className="vn-glass vn-topbar-title">
          <span className="vn-title text-sm font-semibold">Orchestrateur Narratif</span>
          {sessionTitle && <span className="text-xs text-muted"> · {sessionTitle}</span>}
          {activeNode && <span data-testid="vn-node" className="font-mono text-[11px] text-muted"> · {nodeLabel(activeNode)}</span>}
        </div>
        <div className="vn-glass vn-topbar-tools">
          <ThemeSwitcher />
        </div>
      </header>
      {!sessionId ? (
        <VnTitleCard />
      ) : (
        <>
          <ChoiceOverlay />
          <VnDialogBox onOpen={open} onEdit={(nodeId, mode) => {
            setFocus({ nodeId, mode });
            setPanel("log");
          }} />
        </>
      )}

      {panel === "log" && (
        <VnModal title="Journal" testId="vn-log-modal" onClose={close}>
          <LogView focus={focus} />
        </VnModal>
      )}
      <VnDrawer title="Sessions & arbre des branches" side="left" open={panel === "tree"} onClose={close} testId="vn-tree-drawer">
        {panel === "tree" && <NavigationPanel />}
      </VnDrawer>
      <VnDrawer title="Inspecteur X-Ray" side="right" open={panel === "xray"} onClose={close} testId="vn-xray-drawer">
        {panel === "xray" && <XRayPanel />}
      </VnDrawer>
      {/* Audio : toujours monté (la musique suit bgm_cue et la navigation même tiroir fermé). */}
      <VnDrawer title="Audio" side="right" open={panel === "audio"} onClose={close} testId="vn-audio-drawer">
        <div className="space-y-2 p-2">
          <AudioPlayer />
          <BgmBar />
          <SfxControls className="px-3 py-1" />
        </div>
      </VnDrawer>
      {panel === "entities" && <EntityEditorModal onClose={close} />}
      {panel === "forge" && <PromptPackageModal onClose={close} />}
      {panel === "campaigns" && <CampaignManagerModal onClose={close} />}
      {panel === "genesis" && <CivilizationGenesisModal onClose={close} />}
      {panel === "registry" && <CivilizationRegistryPanel onClose={close} />}
    </div>
  );
}
