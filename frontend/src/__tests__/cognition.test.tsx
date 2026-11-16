// COG-03 — Observabilité X-Ray de la mémoire épistémique (M8) : trace RAG, projections colorées, anti-overfitting.
import { act, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import { api } from "../api/client";
import type { MemoryView, NodeDetail } from "../api/types";
import { ARBITRAGE_TAG, EpistemicMemoryPanel, normalizeName } from "../components/xray/EpistemicMemoryPanel";
import { resetSessionStore, sessionStore } from "../store/sessionStore";
import { detailOf, makeState, mockBackend, NODES } from "./fixtures";

const MEMORY: MemoryView = {
  rag_trace: {
    injected_node_ids: ["a", "root"],
    hop0_ids: ["a"],
    hop1_ids: ["root"],
    evicted_bloc4_count: 2,
    cooldown_penalized_ids: ["c"],
    defragmented_skipped_count: 1,
    unwitnessed_count: 1,
    rejected_count: 3,
    active_witnesses: ["julien"],
    memories: [
      {
        node_id: "a", memory_id: "m-a", hop: 0, score: 0.8123, cosine: 0.71, lexical: 0.5, importance: 0.8,
        summary: "[[Julien]] cache la [[fiole]] de poison.", wikilinks: ["Julien", "fiole"], witnesses: ["julien"],
        perspectives: { julien: `${ARBITRAGE_TAG} (Avant : allié) -> Maintenant : Le joueur l'a trahi.` },
        cooldown: false, via: null,
      },
      {
        node_id: "root", memory_id: "m-r", hop: 1, score: 0.31, cosine: 0.12, lexical: 0, importance: 0.4,
        summary: "La [[fiole]] vient du marché noir.", wikilinks: ["fiole"], witnesses: ["*"], perspectives: {},
        cooldown: false, via: "fiole",
      },
    ],
  },
  indexed: { status: "indexed", memory_id: "m-b", importance: 0.8 },
  epistemic: { witnesses: ["julien", "mara"], perspectives: {} },
  consolidation: { status: "consolidated", compared: 3, merged: [{ node_id: "a", memory_id: "m-a", cosine: 0.9 }],
                   arbitrage: [{ node_id: "c", memory_id: "m-c", cosine: 0.78, witnesses: ["julien"] }] },
};

beforeEach(() => {
  resetSessionStore();
  mockBackend();
});

afterEach(() => vi.restoreAllMocks());

describe("EpistemicMemoryPanel", () => {
  it("test_xray_memory_panel_renders_trace_badges_projections_and_counters", () => {
    render(<EpistemicMemoryPanel node={NODES.b} state={makeState("b")} memory={MEMORY} />);
    const section = screen.getByTestId("epistemic-memory");
    expect(within(section).getByText("Mémoire Épistémique & GraphRAG (M8)")).toBeTruthy();

    const cards = screen.getAllByTestId("rag-memory");
    expect(cards.map((c) => c.getAttribute("data-node"))).toEqual(["a", "root"]);
    expect(within(cards[0]).getByTestId("hop-badge").textContent).toBe("Hop 0 (Vecteur + BM25)");
    expect(within(cards[1]).getByTestId("hop-badge").textContent).toBe("Hop 1 (Wikilink)");
    expect(cards[0].textContent).toContain("S = 0.81");
    expect(cards[1].textContent).toContain("via [[fiole]]");
    expect(within(cards[0]).getAllByTestId("wikilink").map((w) => w.textContent)).toEqual(["[[Julien]]", "[[fiole]]"]);

    // Projection colorée du témoin présent, avec le badge d'évolution d'arbitrage (COG-03).
    const perspective = within(cards[0]).getByTestId("perspective");
    expect(perspective.textContent).toContain("[Point de vue de Julien]");
    expect(within(perspective).getByTestId("arbitrage-badge").textContent).toBe(ARBITRAGE_TAG);

    expect(screen.getByTestId("count-evicted").textContent).toBe("2");
    expect(screen.getByTestId("count-cooldown").textContent).toBe("1");
    expect(screen.getByTestId("count-defrag").textContent).toBe("1");
    expect(section.textContent).toContain("En scène : Julien");
    expect(section.textContent).toContain("3 rejeté(s) par le garde-fou anti-bruit");
    expect(screen.getByTestId("defrag-merged").textContent).toContain("1 souvenir(s) redondant(s)");
    expect(screen.getByTestId("defrag-arbitrage").textContent).toContain("Julien");
    expect(screen.getByTestId("memory-indexed").textContent).toContain("Témoins : Julien, Mara");
  });

  it("test_xray_memory_panel_handles_empty_and_missing_traces", () => {
    const { rerender } = render(<EpistemicMemoryPanel node={NODES.a} state={null} memory={null} />);
    expect(screen.getByTestId("epistemic-memory").textContent).toContain("Aucune trace RAG pour ce nœud");
    const empty: MemoryView = { rag_trace: { injected_node_ids: [], hop0_ids: [], hop1_ids: [], evicted_bloc4_count: 0,
                                             cooldown_penalized_ids: [], defragmented_skipped_count: 0, memories: [] },
                                indexed: null, epistemic: null, consolidation: null };
    rerender(<EpistemicMemoryPanel node={NODES.a} state={null} memory={empty} />);
    expect(screen.getByTestId("rag-empty").textContent).toBe("Aucun souvenir injecté au Bloc 3 pour ce tour.");
    expect(screen.getByTestId("epistemic-memory").textContent).toContain("personne (aucun filtrage épistémique)");
  });

  it("test_normalize_name_matches_backend_witness_keys", () => {
    expect(normalizeName("  Élodie   de  Montfort ")).toBe("elodie de montfort");
  });
});

describe("XRayPanel — onglet Mémoire", () => {
  it("test_xray_memory_tab_shows_the_selected_node_trace", async () => {
    vi.spyOn(api, "getNode").mockImplementation(async (id): Promise<NodeDetail> => ({ ...detailOf(id), memory: MEMORY }));
    render(<App />);
    await act(() => sessionStore.getState().selectNode("b"));
    await userEvent.click(screen.getByRole("tab", { name: "Mémoire" }));
    const panel = screen.getByTestId("xray-panel");
    expect(within(panel).getByTestId("epistemic-memory")).toBeTruthy();
    expect(within(panel).getAllByTestId("rag-memory")).toHaveLength(2);
  });
});
