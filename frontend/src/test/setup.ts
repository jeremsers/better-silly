import "@testing-library/jest-dom/vitest";
import { cleanup } from "@testing-library/react";
import { afterEach } from "vitest";
import { setDefaultTheme } from "../themes/registry";

// UI-01 (M9) : l'application démarre en Visual Novel plein écran (`jrpg-vn`). Les suites historiques testent le
// layout 3 colonnes : leur environnement épingle `classic` ; les tests VN (vn_ui.test.tsx) choisissent `jrpg-vn`.
setDefaultTheme("classic");

// jsdom ne fournit pas PointerEvent : sans lui, fireEvent.pointer* crée un Event sans coordonnées.
if (typeof window !== "undefined" && !("PointerEvent" in window)) {
  class PointerEvent extends MouseEvent {
    readonly pointerId: number;
    constructor(type: string, init: PointerEventInit = {}) {
      super(type, init);
      this.pointerId = init.pointerId ?? 1;
    }
  }
  Object.assign(window, { PointerEvent });
}

// jsdom n'implémente pas la lecture média : play/pause sont simulés.
if (typeof window !== "undefined") {
  Object.defineProperty(window.HTMLMediaElement.prototype, "play", { configurable: true, value: () => Promise.resolve() });
  Object.defineProperty(window.HTMLMediaElement.prototype, "pause", { configurable: true, value: () => undefined });
}

afterEach(() => cleanup());
