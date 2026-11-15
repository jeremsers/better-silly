// MOD-D1 (UI) — le tour en direct reflète le blocage TTS jusqu'au verdict pass == true du Critic.
import { act, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import { api } from "../api/client";
import type { TurnEvent } from "../api/types";
import { resetSessionStore, sessionStore } from "../store/sessionStore";
import { mockBackend } from "./fixtures";

beforeEach(() => {
  resetSessionStore();
  mockBackend();
});
afterEach(() => vi.restoreAllMocks());

/** Rejoue `script` puis attend `gate` : permet d'inspecter l'UI au milieu du flux. */
function scriptTurn(script: TurnEvent[][]) {
  const steps = script.map(() => {
    let release!: () => void;
    const gate = new Promise<void>((resolve) => (release = resolve));
    return { gate, release };
  });
  vi.spyOn(api, "executeTurn").mockImplementation(async (_payload, onEvent) => {
    for (const [i, events] of script.entries()) {
      events.forEach(onEvent);
      await steps[i].gate;
    }
  });
  return steps;
}

describe("Signal TTS du Critic", () => {
  it("test_live_turn_tts_waits_for_critic_pass", async () => {
    const steps = scriptTurn([
      [{ event: "text_chunk", data: { kind: "narration", text: "Tu cèdes.", attempt: 0 } }],
      [
        { event: "critic_verdict", data: { pass: false, attempt: 0 } },
        { event: "correction_applied", data: { attempt: 1, discarded_attempt: 0, notice: "Correction de cohérence appliquée" } },
        { event: "text_chunk", data: { kind: "narration", text: "Julien hésite.", attempt: 1 } },
      ],
      [
        { event: "critic_verdict", data: { pass: true, attempt: 1 } },
        { event: "tts_release", data: { attempt: 1, reason: "critic_pass", segments: [{ text: "Julien hésite." }] } },
      ],
    ]);
    render(<App />);
    await act(() => sessionStore.getState().selectNode("a"));
    void sessionStore.getState().submitTurn("Je négocie."); // hors act : findBy* synchronise le rendu

    // Brouillon streamé, audit en cours : TTS en attente.
    expect(await screen.findByText("Tu cèdes.")).toBeInTheDocument();
    expect(screen.queryByTestId("tts-status")).not.toBeInTheDocument();
    expect(sessionStore.getState().live?.tts).toBe("pending");

    await act(async () => steps[0].release());
    expect(await screen.findByText("Julien hésite.")).toBeInTheDocument();
    expect(screen.queryByText("Tu cèdes.")).not.toBeInTheDocument(); // brouillon interrompu
    expect(screen.queryByTestId("tts-status")).not.toBeInTheDocument(); // toujours bloqué après le rejet

    await act(async () => steps[1].release());
    expect(screen.getByTestId("tts-status")).toHaveTextContent("Synthèse vocale autorisée");
    expect(sessionStore.getState().live?.ttsSegments).toEqual([{ text: "Julien hésite." }]);
    await act(async () => steps[2].release());
  });

  it("test_live_turn_tts_withheld_after_repeated_rejections", async () => {
    const steps = scriptTurn([[
      { event: "text_chunk", data: { kind: "narration", text: "Tu cèdes.", attempt: 2 } },
      { event: "critic_verdict", data: { pass: false, attempt: 2 } },
      { event: "tts_withheld", data: { attempt: 2, reason: "critic_rejected" } },
    ]]);
    render(<App />);
    await act(() => sessionStore.getState().selectNode("a"));
    void sessionStore.getState().submitTurn("x");
    expect(await screen.findByTestId("tts-status")).toHaveTextContent("Synthèse vocale retenue : rejet du Critic");
    expect(sessionStore.getState().live?.ttsSegments).toEqual([]);
    await act(async () => steps[0].release());
  });
});
