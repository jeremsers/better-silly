// UI-02 — Inspecteur X-Ray v1 : PromptViewer (blocs colorés + tokens) & StateEditor (state_override).
import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import { api } from "../api/client";
import type { JsonObject, PromptXRay, WorldState } from "../api/types";
import { PromptViewer } from "../components/xray/PromptViewer";
import { resetSessionStore, sessionStore } from "../store/sessionStore";
import { applyMergePatch, mergeDiff } from "../utils/mergePatch";
import { ENTITY, makeNode, makeState, mockBackend, NODES, STATES } from "./fixtures";

const created: string[] = [];

/** Faux backend : reproduit la sémantique de POST /nodes/{id}/state-override (fusion RFC 7396). */
function mockStateOverride() {
  return vi.spyOn(api, "stateOverride").mockImplementation(async (parentId, patch: JsonObject) => {
    const parentWorld = (STATES[parentId] ?? makeState(parentId)).world_state;
    const id = `override-${created.length + 1}`;
    created.push(id);
    NODES[id] = makeNode(id, parentId, { node_type: "state_override", assistant_output: "", user_raw_input: null });
    const overrides = applyMergePatch(parentWorld.entities_overrides, patch) as WorldState["entities_overrides"];
    STATES[id] = makeState(id, { ...parentWorld, entities_overrides: overrides });
    return { node: NODES[id], state: STATES[id] };
  });
}

const editor = () => screen.getByLabelText("World State JSON (entités)") as HTMLTextAreaElement;
const saveButton = () => screen.getByRole("button", { name: "Sauvegarder les modifications" });
const activeIds = () =>
  ["nav-panel", "feed-panel", "xray-panel"].map((id) => screen.getByTestId(id).getAttribute("data-active-node"));

async function openStateTab(nodeId: string) {
  render(<App />);
  await act(() => sessionStore.getState().selectNode(nodeId));
  await userEvent.click(screen.getByRole("tab", { name: "World State" }));
}

function edit(transform: (value: JsonObject) => void) {
  const value = JSON.parse(editor().value);
  transform(value);
  fireEvent.change(editor(), { target: { value: JSON.stringify(value, null, 2) } });
}

beforeEach(() => {
  resetSessionStore();
  mockBackend();
});

afterEach(() => {
  vi.restoreAllMocks();
  for (const id of created.splice(0)) {
    delete NODES[id];
    delete STATES[id];
  }
});

describe("StateEditor", () => {
  it("test_state_editor_creates_state_override_node", async () => {
    const stateOverride = mockStateOverride();
    await openStateTab("a");
    expect(saveButton()).toBeDisabled(); // rien à enregistrer tant que rien n'a changé

    edit((value) => ((value[ENTITY] as JsonObject).location = "Égouts"));
    expect(saveButton()).toBeEnabled();
    await userEvent.click(saveButton());

    // Patch minimal RFC 7396 envoyé pour le nœud actif.
    expect(stateOverride).toHaveBeenCalledWith("a", { [ENTITY]: { location: "Égouts" } });
    // Le nouveau nœud enfant devient actif dans les trois colonnes.
    await waitFor(() => expect(activeIds()).toEqual(["override-1", "override-1", "override-1"]));
    const state = sessionStore.getState();
    expect(state.detail?.node).toMatchObject({ node_type: "state_override", assistant_output: "", parent_id: "a" });
    expect(state.lineage.map((n) => n.node_id)).toEqual(["root", "a", "override-1"]);
    expect(within(screen.getByTestId("nav-panel")).getByText("Ajustement d'état")).toBeInTheDocument();
  });

  it("test_entities_overrides_persisted", async () => {
    const stateOverride = mockStateOverride();
    await openStateTab("a");
    edit((value) => ((value[ENTITY] as JsonObject).location = "Égouts"));
    await userEvent.click(saveButton());
    await waitFor(() => expect(sessionStore.getState().activeNodeId).toBe("override-1"));

    // État relu depuis le backend : surcharge dans entities_overrides, état initial intact.
    const persisted = sessionStore.getState().detail!.state!.world_state;
    expect(persisted.entities_overrides).toEqual({ [ENTITY]: { location: "Égouts" } });
    expect((persisted.entities[ENTITY] as JsonObject).location).toBe("Boutique");
    // L'éditeur (remonté sur le nouveau nœud) affiche l'état effectif.
    expect(JSON.parse(editor().value)[ENTITY].location).toBe("Égouts");

    // Second ajustement : le patch est relatif à l'état effectif, la surcharge précédente est conservée.
    edit((value) => (((value[ENTITY] as JsonObject).emotional_vector as JsonObject).peur = 0.9));
    await userEvent.click(saveButton());
    expect(stateOverride).toHaveBeenLastCalledWith("override-1", { [ENTITY]: { emotional_vector: { peur: 0.9 } } });
    await waitFor(() => expect(sessionStore.getState().activeNodeId).toBe("override-2"));
    expect(sessionStore.getState().detail!.state!.world_state.entities_overrides).toEqual({
      [ENTITY]: { location: "Égouts", emotional_vector: { peur: 0.9 } },
    });
    expect(STATES["override-1"].world_state.entities_overrides).toEqual({ [ENTITY]: { location: "Égouts" } });
  });

  it("test_state_editor_blocks_invalid_json_and_highlights_error", async () => {
    const stateOverride = mockStateOverride();
    await openStateTab("a");
    const broken = editor().value.replace('"location": "Boutique"', '"location": "Boutique",,');
    fireEvent.change(editor(), { target: { value: broken } });

    expect(saveButton()).toBeDisabled();
    expect(editor()).toHaveAttribute("aria-invalid", "true");
    expect(screen.getByRole("alert")).toHaveTextContent(/JSON invalide/);
    const brokenLine = broken.split("\n").findIndex((line) => line.includes(",,")) + 1;
    expect(screen.getByTestId("error-line")).toHaveTextContent(String(brokenLine)); // ligne surlignée en rouge
    await userEvent.click(saveButton());
    expect(stateOverride).not.toHaveBeenCalled();
  });

  it("test_state_editor_rejects_arrays_and_initial_key_deletion", async () => {
    await openStateTab("a");
    edit((value) => ((value[ENTITY] as JsonObject).inventaire = ["torche"]));
    expect(screen.getByRole("alert")).toHaveTextContent("Tableaux interdits");
    expect(saveButton()).toBeDisabled();

    fireEvent.change(editor(), { target: { value: JSON.stringify({ [ENTITY]: { name: "Julien" } }) } });
    expect(screen.getByRole("alert")).toHaveTextContent("ne peut pas être supprimé");
    expect(saveButton()).toBeDisabled();
  });
});

describe("PromptViewer", () => {
  const prompt: PromptXRay = {
    role: "NARRATOR",
    blocks: [1, 2, 3, 4, 5, 6, 7].map((index) => ({
      index,
      key: `k${index}`,
      title: `TITRE ${index}`,
      tokens: index * 100,
      text: `### [BLOC ${index}]\ncontenu ${index}\n\n`,
    })),
    total_tokens: 2800,
    tokens_exact: true,
    context_tokens: 12288,
    generation_reserve: 1024,
    prefix_budget: 9728,
    history_turns: 3,
    evicted_turns: 1,
    warnings: [],
  };

  it("test_prompt_viewer_colors_blocks_and_counts_tokens", () => {
    render(<PromptViewer prompt={prompt} />);
    expect(screen.getByTestId("prompt-total-tokens")).toHaveTextContent(/^2\s800 tokens$/);
    for (const index of [1, 2, 3, 4, 5, 6, 7]) {
      const block = screen.getByTestId(`prompt-block-${index}`);
      expect(block).toHaveAttribute("data-prefix", index <= 4 ? "common" : "dynamic-tail");
      expect(block.style.borderLeft).toContain(`var(--color-block-${index})`);
      expect(screen.getByTestId(`prompt-block-${index}-tokens`)).toHaveTextContent(`${index * 100} tok`);
      expect(block).toHaveTextContent(`contenu ${index}`);
    }
    expect(screen.getByText(/Décompte exact/)).toHaveTextContent("1 évincé(s)");
  });

  it("test_prompt_viewer_marks_estimates_and_handles_nodes_without_prompt", () => {
    const { unmount } = render(<PromptViewer prompt={{ ...prompt, tokens_exact: false }} />);
    expect(screen.getByTestId("prompt-total-tokens")).toHaveTextContent(/^≈ 2\s800 tokens$/);
    unmount();
    render(<PromptViewer prompt={undefined} />);
    expect(screen.getByTestId("prompt-empty")).toBeInTheDocument();
  });
});

describe("mergePatch utils", () => {
  it("test_merge_diff_roundtrip_rfc7396", () => {
    const before = { a: { b: 1, c: { d: 2 } }, e: 3 };
    const after = { a: { b: 1, c: { d: 5 } }, f: 4 };
    const patch = mergeDiff(before, after);
    expect(patch).toEqual({ a: { c: { d: 5 } }, e: null, f: 4 });
    expect(applyMergePatch(before, patch)).toEqual(after);
    expect(mergeDiff(before, structuredClone(before))).toBeUndefined();
  });
});
