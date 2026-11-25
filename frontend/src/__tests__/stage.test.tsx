// MM-03 — scène Visual Novel : distribution issue des stage_cue, sprites modulaires, assombrissement, rebond TTS.
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import { api } from "../api/client";
import type { AudioSegment, Entity, TurnEvent } from "../api/types";
import { VisualNovelStage } from "../components/stage/VisualNovelStage";
import { resetSessionStore, sessionStore } from "../store/sessionStore";
import { activeSpeaker, applyStageCue, castFromLineage, resolveSprite, type StageCharacter } from "../utils/stage";
import { resolveSpeakerName } from "../utils/tagParser";
import { makeNode, makeState, mockBackend, NODES, STATES } from "./fixtures";

const MANIFEST = {
  base: "/assets/julien/base.png",
  outfits: { tablier: "/assets/julien/tablier.png", manteau: "/assets/julien/manteau.png" },
  default_outfit: "tablier",
  expressions: { neutre: "/assets/julien/neutre.png", "méfiant": "/assets/julien/mefiant.png" },
};
const entity = (name: string, manifest: Entity["sprite_manifest"] = null): Entity => ({
  id: `e-${name}`, session_id: "s1", name, invariants: {}, initial_state: {}, initial_agendas: {},
  sprite_manifest: manifest, deleted_at: null,
});
const ENTITIES = [entity("Julien", MANIFEST), entity("Mira")];
const cue = (data: Record<string, unknown>): TurnEvent => ({ event: "stage_cue", data });
const line = (char: string | null, text: string): TurnEvent =>
  ({ event: "text_chunk", data: char ? { kind: "dialogue", char, text } : { kind: "narration", text } });

const sprite = (char: string) => screen.getByTestId(`sprite-${char}`);
const layers = (char: string) => [...sprite(char).querySelectorAll("img")].map((img) => img.getAttribute("src"));

beforeEach(() => resetSessionStore());
afterEach(() => {
  vi.restoreAllMocks();
  delete NODES.s1;
  delete NODES.s2;
  delete STATES.s2;
});

describe("Scène Visual Novel", () => {
  it("test_stage_renders_active_characters_and_fallback_expression", () => {
    const cast: StageCharacter[] = [
      { char: "Julien", emotion: "hostile", outfit: "manteau", pos: "left", leaving: false }, // absente du manifeste
      { char: "Mira", emotion: "amusé", outfit: null, pos: "right", leaving: false }, // aucun manifeste
    ];
    render(<VisualNovelStage cast={cast} entities={ENTITIES} active="Julien" speaking="Julien"
                             background={{ cue: "Boutique de Julien, crépuscule", url: "/assets/decors/boutique.png" }} />);

    // Calques superposés base + tenue + expression ; expression indisponible => `neutre`.
    expect(sprite("Julien")).toHaveAttribute("data-expression", "neutre");
    expect(sprite("Julien")).toHaveAttribute("data-fallback", "true");
    expect(layers("Julien")).toEqual(["/api/assets/julien/base.png", "/api/assets/julien/manteau.png",
                                      "/api/assets/julien/neutre.png"]);
    // Interlocuteur actif mis en avant et animé ; l'autre est assombri.
    expect(sprite("Julien")).toHaveAttribute("data-dimmed", "false");
    expect(sprite("Julien").querySelector(".sprite-bounce")).not.toBeNull();
    expect(sprite("Mira")).toHaveAttribute("data-dimmed", "true");
    expect(sprite("Mira")).toHaveClass("brightness-50");
    expect(sprite("Mira").querySelector(".sprite-bounce")).toBeNull();
    // Sans manifeste : silhouette, expression demandée conservée faute de matrice.
    expect(layers("Mira")).toEqual([]);
    expect(sprite("Mira")).toHaveAttribute("data-pos", "right");
    // Décor flouté en arrière-plan.
    expect(screen.getByTestId("stage-background")).toHaveAttribute("src", "/api/assets/decors/boutique.png");
    expect(screen.getByTestId("stage-background")).toHaveClass("blur-[3px]");
    expect(screen.getByTestId("stage-scene")).toHaveTextContent("Boutique de Julien, crépuscule");
  });

  it("test_stage_expression_image_error_falls_back_to_neutral", () => {
    const cast: StageCharacter[] = [{ char: "Julien", emotion: "méfiant", outfit: null, pos: "center", leaving: false }];
    render(<VisualNovelStage cast={cast} entities={ENTITIES} active={null} speaking={null} background={null} />);
    expect(sprite("Julien")).toHaveAttribute("data-expression", "méfiant");
    expect(layers("Julien")).toEqual(["/api/assets/julien/base.png", "/api/assets/julien/tablier.png",
                                      "/api/assets/julien/mefiant.png"]); // tenue par défaut
    fireEvent.error(sprite("Julien").querySelectorAll("img")[2]);
    expect(sprite("Julien")).toHaveAttribute("data-expression", "neutre");
    expect(sprite("Julien")).toHaveAttribute("data-fallback", "true");
    expect(sprite("Julien")).toHaveAttribute("data-dimmed", "false"); // personne n'a la parole : aucun assombrissement
  });

  it("test_stage_cues_enter_update_exit_across_lineage", () => {
    const n1 = makeNode("n1", "root", { xray_metadata: { events: [
      cue({ char: "Julien", action: "enter", emotion: "méfiant", outfit: "tablier", pos: "left" }),
      cue({ char: "Valer", action: "enter" }), line("Julien", "Entrez."),
    ] } });
    const n2 = makeNode("n2", "n1", { xray_metadata: { events: [
      cue({ char: "julien", action: "update", emotion: "surpris" }), cue({ char: "Valer", action: "exit" }),
    ] } });
    const cast = castFromLineage([n1, n2]);
    expect(cast.map((c) => [c.char, c.emotion, c.outfit, c.pos, c.leaving])).toEqual([
      ["Julien", "surpris", "tablier", "left", false], // mise à jour partielle : tenue et position conservées
      ["Valer", "neutre", null, "center", true], // sortie du dernier tour : transition de sortie
    ]);
    // Au tour suivant (live), le sortant a disparu ; un `update` sur un absent vaut entrée en scène.
    const next = castFromLineage([n1, n2], [cue({ char: "Mira", emotion: "amusé" }), line("Mira", "Coucou.")]);
    expect(next.map((c) => [c.char, c.pos])).toEqual([["Julien", "left"], ["Mira", "center"]]);
    expect(activeSpeaker(null, [line("Mira", "Coucou."), line(null, "Silence.")])).toBe("Mira");
    expect(activeSpeaker("Julien", [line("Mira", "Coucou.")])).toBe("Julien"); // la voix TTS prime
    // Une position déjà occupée est cédée : jamais deux sprites superposés.
    const crowded = applyStageCue(next, { char: "Valer", action: "enter", pos: "left" });
    expect(new Set(crowded.map((c) => c.pos)).size).toBe(3);
    expect(resolveSprite(null, "tendu", null)).toMatchObject({ base: null, expression: null, fallback: true });
  });

  it("test_feed_resolves_entity_id_speakers_in_old_nodes", async () => {
    // CLN-01 : un nœud persisté avant la résolution backend affiche le nom de l'entité, pas son identifiant.
    const id = "12df1477-dadb-4984-84f3-f01b3dad36d4";
    expect(resolveSpeakerName(id, { [id]: { name: "Julien" } })).toBe("Julien");
    expect(resolveSpeakerName("12DF1477-dadb", { [id]: { name: "Julien" } })).toBe("Julien");
    expect(resolveSpeakerName("12df14", { [id]: { name: "Julien" } })).toBe("12df14");
    expect(resolveSpeakerName("Garde", { [id]: { name: "Julien" } })).toBe("Garde");
    NODES.u1 = makeNode("u1", "root", { assistant_output: `${id} : « Vous revoilà. »\nLa pluie tombe.` });
    STATES.u1 = makeState("u1", { entities: { [id]: { name: "Julien" } }, entities_overrides: {} });
    mockBackend();
    render(<App />);
    await act(() => sessionStore.getState().selectNode("u1"));
    const feed = screen.getByTestId("feed-panel");
    expect(feed.textContent).toContain("Julien : « Vous revoilà. »");
    expect(feed.textContent).not.toContain(id);
    delete NODES.u1;
    delete STATES.u1;
  });

  it("test_stage_cue_naming_an_entity_by_id_resolves_to_its_name", () => {
    // Défaut révélé par l'essai réel M8 : gemma-4 désigne parfois un personnage par son identifiant (Bloc 1).
    const julien = { id: "12df1477-dadb", name: "Julien" } as Entity;
    const n1 = makeNode("n1", "root", { xray_metadata: { events: [cue({ char: "12df1477-dadb", action: "update" })] } });
    const n2 = makeNode("n2", "n1", { xray_metadata: { events: [cue({ char: "Julien", emotion: "tendu" })] } });
    const cast = castFromLineage([n1, n2], null, [julien]);
    expect(cast.map((c) => [c.char, c.emotion])).toEqual([["Julien", "tendu"]]); // un seul sprite, nommé
  });

  it("test_stage_follows_lineage_scene_and_tts_speaker", async () => {
    mockBackend();
    vi.spyOn(api, "listEntities").mockResolvedValue(ENTITIES);
    vi.spyOn(api, "prefetchAudio").mockResolvedValue(true);
    NODES.s1 = makeNode("s1", "root", { xray_metadata: { events: [
      cue({ char: "Julien", action: "enter", emotion: "méfiant", pos: "left" }),
      cue({ char: "Mira", action: "enter", emotion: "amusé", pos: "right" }),
      line("Julien", "Entrez."), line("Mira", "Bonsoir !"),
    ] } });
    NODES.s2 = makeNode("s2", "s1");
    STATES.s2 = { ...makeState("s2"), sidecar_metadata: { scene: { cue: "Ruelle sous la pluie", node_id: "s1" } } };
    const segment = (index: number, char: string | null): AudioSegment => ({
      index, kind: char ? "dialogue" : "narration", char, emotion: null, voice: "ff_siwis", voice_source: "auto",
      text: "…", url: `/audio/nodes/s2/segments/${index}.wav`, duration_s: null, cached: false });
    vi.spyOn(api, "synthesizeNode").mockResolvedValue({ node_id: "s2", voices: {},
                                                        segments: [segment(0, null), segment(1, "Mira")] });

    render(<App />);
    act(() => sessionStore.setState({ sessionId: "s1" }));
    await act(() => sessionStore.getState().selectNode("s2"));

    // Distribution héritée de la lignée (s1) et décor reporté par le Sidecar sur le nœud actif.
    await waitFor(() => expect(sprite("Julien")).toHaveAttribute("data-expression", "méfiant"));
    expect(screen.getByTestId("stage-scene")).toHaveTextContent("Ruelle sous la pluie");
    expect(sprite("Mira")).toHaveAttribute("data-dimmed", "false");

    // Narration lue par le TTS : personne n'est assombri ; réplique de Mira : Mira rebondit, Julien s'assombrit.
    await act(() => sessionStore.getState().playNodeAudio("s2"));
    expect(sprite("Julien")).toHaveAttribute("data-dimmed", "false");
    act(() => screen.getByTestId("audio-player").querySelector("audio")!.dispatchEvent(new Event("ended")));
    expect(sprite("Mira")).toHaveAttribute("data-speaking", "true");
    expect(sprite("Julien")).toHaveAttribute("data-dimmed", "true");
    act(() => sessionStore.getState().stopAudio());
    expect(sprite("Mira")).toHaveAttribute("data-speaking", "false");

    await userEvent.click(screen.getByRole("button", { name: "Masquer la scène" }));
    expect(screen.queryByTestId("vn-stage")).toBeNull();
    await userEvent.click(screen.getByRole("button", { name: "Afficher la scène" }));
    expect(screen.getByTestId("vn-stage")).toBeInTheDocument();
  });
});
