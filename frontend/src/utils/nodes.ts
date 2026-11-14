import type { DagNode } from "../api/types";

export function excerpt(text: string, max = 80): string {
  const flat = text.replace(/\s+/g, " ").trim();
  return flat.length > max ? `${flat.slice(0, max - 1)}…` : flat;
}

export function nodeLabel(node: DagNode): string {
  if (node.parent_id === null) return "Origine";
  if (node.node_type === "state_override") return "Ajustement d'état";
  if (node.node_type === "npc_initiative") return "Initiative PNJ";
  return "Tour";
}

export function nodeSummary(node: DagNode): string {
  if (node.parent_id === null) return "Début de la session";
  if (node.node_type === "state_override") return "Surcharge manuelle du World State";
  return excerpt(node.assistant_output || node.user_raw_input || "");
}

export function playerText(node: DagNode): string | null {
  return node.user_sublimated_text ?? node.user_raw_input;
}
