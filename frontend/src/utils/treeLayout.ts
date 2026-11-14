import type { TreeNode } from "../api/types";

export const DX = 34; // espacement horizontal entre feuilles
export const DY = 56; // espacement vertical entre générations
export const PAD = 24;

export interface Point {
  x: number;
  y: number;
}

export interface TreeLayout {
  positions: Map<string, Point>;
  edges: [parent: string, child: string][];
  width: number;
  height: number;
}

/**
 * Disposition « tidy » verticale (racine en haut) : chaque feuille reçoit une colonne,
 * chaque parent est centré sur ses enfants. Itératif (aucune récursion) : tient des arbres
 * de plusieurs milliers de nœuds et des lignées très profondes.
 */
export function layoutTree(nodes: TreeNode[]): TreeLayout {
  const ids = new Set(nodes.map((n) => n.node_id));
  const children = new Map<string, string[]>();
  const roots: string[] = [];
  for (const node of nodes) {
    if (node.parent_id && ids.has(node.parent_id)) {
      const list = children.get(node.parent_id) ?? [];
      list.push(node.node_id);
      children.set(node.parent_id, list);
    } else {
      roots.push(node.node_id);
    }
  }

  const depth = new Map<string, number>();
  const column = new Map<string, number>();
  const edges: [string, string][] = [];
  let nextColumn = 0;
  let maxDepth = 0;

  for (const root of roots) {
    depth.set(root, 0);
    // Parcours postfixe itératif : (id, enfants déjà empilés ?)
    const stack: [string, boolean][] = [[root, false]];
    while (stack.length) {
      const [id, expanded] = stack.pop()!;
      const kids = children.get(id) ?? [];
      if (!expanded) {
        stack.push([id, true]);
        for (let i = kids.length - 1; i >= 0; i--) {
          depth.set(kids[i], depth.get(id)! + 1);
          edges.push([id, kids[i]]);
          stack.push([kids[i], false]);
        }
        continue;
      }
      maxDepth = Math.max(maxDepth, depth.get(id)!);
      column.set(id, kids.length ? (column.get(kids[0])! + column.get(kids[kids.length - 1])!) / 2 : nextColumn++);
    }
  }

  const positions = new Map<string, Point>();
  for (const [id, col] of column) positions.set(id, { x: PAD + col * DX, y: PAD + depth.get(id)! * DY });
  return {
    positions,
    edges,
    width: PAD * 2 + Math.max(0, nextColumn - 1) * DX,
    height: PAD * 2 + maxDepth * DY,
  };
}
