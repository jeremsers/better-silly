// MM-02 (UI) — lecteur TTS : lecture uniquement après tts_release, enchaînement des segments, interlocuteur courant.
import { act, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi, type MockInstance } from "vitest";
import App from "../App";
import { api } from "../api/client";
import type { AudioSegment, TurnEvent } from "../api/types";
import { resetSessionStore, sessionStore, speakingCharacter } from "../store/sessionStore";
import { makeNode, mockBackend, NODES } from "./fixtures";

const segment = (index: number, char: string | null, text: string): AudioSegment => ({
  index, kind: char ? "dialogue" : "narration", char, emotion: null, voice: char ? "am_michael" : "ff_siwis",
  voice_source: char ? "auto" : "narrator", text, url: `/audio/nodes/t/segments/${index}.wav`,
  duration_s: index === 0 ? 1.2 : null, cached: false,
});
const SEGMENTS = [segment(0, null, "La pluie bat les volets."), segment(1, "Julien", "Entrez.")];

let prefetch: MockInstance<typeof api.prefetchAudio>;
beforeEach(() => {
  resetSessionStore();
  mockBackend();
  prefetch = vi.spyOn(api, "prefetchAudio").mockResolvedValue(true);
});
afterEach(() => {
  vi.restoreAllMocks();
  delete NODES.t;
});

function scriptedTurn(events: TurnEvent[]) {
  NODES.t = makeNode("t", "a");
  vi.spyOn(api, "executeTurn").mockImplementation(async (_payload, onEvent) => {
    events.forEach(onEvent);
    onEvent({ event: "turn_committed", data: { node: { node_id: "t" } } });
  });
}

describe("Lecteur TTS", () => {
  it("test_audio_plays_only_after_tts_release", async () => {
    const synthesize = vi.spyOn(api, "synthesizeNode").mockResolvedValue({ node_id: "t", voices: {}, segments: SEGMENTS });
    scriptedTurn([
      { event: "text_chunk", data: { kind: "narration", text: "La pluie bat les volets.", attempt: 0 } },
      { event: "critic_verdict", data: { pass: true, attempt: 0 } },
      { event: "tts_release", data: { attempt: 0, reason: "critic_pass", segments: [] } },
    ]);
    render(<App />);
    await act(() => sessionStore.getState().selectNode("a"));
    await act(() => sessionStore.getState().submitTurn("J'écoute."));

    await waitFor(() => expect(synthesize).toHaveBeenCalledWith("t"));
    expect(await screen.findByTestId("audio-now")).toHaveTextContent("1/2 · Narration (ff_siwis) — La pluie bat les volets.");
    const element = screen.getByTestId("audio-player").querySelector("audio")!;
    expect(element.src).toContain("/api/audio/nodes/t/segments/0.wav");
    // Rendu à la demande : le segment suivant est demandé au serveur pendant la lecture du premier.
    await waitFor(() => expect(prefetch).toHaveBeenCalledWith(SEGMENTS[1]));
    expect(prefetch).toHaveBeenCalledTimes(1);
  });

  it("test_audio_never_requested_when_tts_withheld", async () => {
    const synthesize = vi.spyOn(api, "synthesizeNode");
    scriptedTurn([
      { event: "text_chunk", data: { kind: "narration", text: "Tu cèdes.", attempt: 2 } },
      { event: "critic_verdict", data: { pass: false, attempt: 2 } },
      { event: "tts_withheld", data: { attempt: 2, reason: "critic_rejected" } },
    ]);
    render(<App />);
    await act(() => sessionStore.getState().selectNode("a"));
    await act(() => sessionStore.getState().submitTurn("x"));
    await waitFor(() => expect(sessionStore.getState().activeNodeId).toBe("t"));
    expect(synthesize).not.toHaveBeenCalled();
    expect(screen.getByTestId("audio-player")).toHaveTextContent("Aucune lecture en cours");
  });

  it("test_audio_sequences_segments_and_exposes_speaking_character", async () => {
    vi.spyOn(api, "synthesizeNode").mockResolvedValue({ node_id: "b", voices: {}, segments: SEGMENTS });
    render(<App />);
    await act(() => sessionStore.getState().selectNode("b"));
    await userEvent.click(within(screen.getByTestId("feed-node-b")).getByRole("button", { name: "Écouter" }));
    await waitFor(() => expect(sessionStore.getState().audio?.playing).toBe(true));
    expect(speakingCharacter(sessionStore.getState())).toBeNull(); // narration

    const element = screen.getByTestId("audio-player").querySelector("audio")!;
    act(() => element.dispatchEvent(new Event("ended")));
    expect(screen.getByTestId("audio-now")).toHaveTextContent("2/2 · Julien (am_michael) — Entrez.");
    expect(speakingCharacter(sessionStore.getState())).toBe("Julien"); // pilote le rebond du sprite

    await userEvent.click(screen.getByRole("button", { name: "Pause" }));
    expect(speakingCharacter(sessionStore.getState())).toBeNull();
    await userEvent.click(screen.getByRole("button", { name: "Lecture" }));
    act(() => element.dispatchEvent(new Event("ended")));
    expect(sessionStore.getState().audio?.playing).toBe(false); // fin de la file
  });

  it("test_audio_reports_server_refusal", async () => {
    const { ApiError } = await import("../api/client");
    vi.spyOn(api, "synthesizeNode").mockRejectedValue(
      new ApiError(409, { detail: { code: "TTS_WITHHELD", message: "speech synthesis was withheld by the Critic" } }));
    render(<App />);
    await act(() => sessionStore.getState().selectNode("b"));
    await userEvent.click(within(screen.getByTestId("feed-node-b")).getByRole("button", { name: "Écouter" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("withheld by the Critic");
  });
});
