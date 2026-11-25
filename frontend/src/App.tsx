import { useEffect } from "react";
import { Layout3Col } from "./components/Layout3Col";
import { NavigationPanel } from "./components/dag/NavigationPanel";
import { FeedPanel } from "./components/feed/FeedPanel";
import { VnViewport } from "./components/vn/VnViewport";
import { XRayPanel } from "./components/xray/XRayPanel";
import { useSession } from "./store/sessionStore";
import { loadCustomThemes } from "./themes/loader";
import { layoutModeOf } from "./themes/registry";

export default function App() {
  const loadSessions = useSession((s) => s.loadSessions);
  const loadModules = useSession((s) => s.loadModules);
  const refreshThemes = useSession((s) => s.refreshThemes);
  const error = useSession((s) => s.error);
  // UI-01 (M9) : mise en page `vn` (thème `jrpg-vn`, par défaut) = application Visual Novel plein écran ;
  // `feed` (thème `classic`) = layout 3 colonnes historique.
  const vn = useSession((s) => layoutModeOf(s.theme) === "vn");

  useEffect(() => {
    loadSessions().catch(() => undefined);
    void loadModules(); // interrupteurs MVP-01 : Stage, TTS et Sublimateur s'y conforment
    // Thèmes externes (THEME-05) ; backend injoignable : seuls les thèmes intégrés, préférence revalidée.
    loadCustomThemes().then(refreshThemes, refreshThemes);
  }, [loadSessions, loadModules, refreshThemes]);

  return (
    <>
      {vn ? <VnViewport /> : <Layout3Col left={<NavigationPanel />} center={<FeedPanel />} right={<XRayPanel />} />}
      {error && (
        <p role="alert" className="fixed bottom-4 left-1/2 -translate-x-1/2 rounded-md bg-danger-soft px-3 py-2 text-sm text-danger">
          {error}
        </p>
      )}
    </>
  );
}
