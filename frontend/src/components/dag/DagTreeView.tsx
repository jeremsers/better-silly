import { memo, useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { TreeNode } from "../../api/types";
import { layoutTree, type TreeLayout } from "../../utils/treeLayout";

const MIN_SCALE = 0.2;
const MAX_SCALE = 3;
const FALLBACK_SIZE = { width: 280, height: 480 };

const TYPE_FILL: Record<TreeNode["node_type"], string> = {
  turn: "var(--color-block-2)",
  npc_initiative: "var(--color-block-5)",
  state_override: "var(--color-block-1)",
};

export interface Viewport {
  k: number;
  x: number;
  y: number;
}

interface DagTreeViewProps {
  nodes: TreeNode[];
  activeNodeId: string | null;
  lineageIds: Set<string>;
  onSelect: (nodeId: string) => void;
}

function clamp(value: number, min: number, max: number) {
  return Math.min(max, Math.max(min, value));
}

interface GraphProps {
  nodes: TreeNode[];
  layout: TreeLayout;
  activeNodeId: string | null;
  lineageIds: Set<string>;
  onSelect: (nodeId: string) => void;
}

/** Contenu de l'arbre, mémoïsé : zoom et pan ne modifient que la transformation du groupe parent. */
const TreeGraph = memo(function TreeGraph({ nodes, layout, activeNodeId, lineageIds, onSelect }: GraphProps) {
  return (
    <>
      {layout.edges.map(([parent, child]) => {
        const a = layout.positions.get(parent)!;
        const b = layout.positions.get(child)!;
        const onLineage = lineageIds.has(parent) && lineageIds.has(child);
        const midY = (a.y + b.y) / 2;
        return (
          <path
            key={child}
            d={`M${a.x},${a.y} C${a.x},${midY} ${b.x},${midY} ${b.x},${b.y}`}
            fill="none"
            stroke={onLineage ? "var(--color-accent)" : "var(--color-line)"}
            strokeWidth={onLineage ? 3 : 1.5}
          />
        );
      })}
      {nodes.map((node) => {
        const p = layout.positions.get(node.node_id);
        if (!p) return null;
        const active = node.node_id === activeNodeId;
        const onLineage = lineageIds.has(node.node_id);
        const label = node.branch_label ?? (active ? node.excerpt.slice(0, 24) : "");
        return (
          <g
            key={node.node_id}
            data-testid={`nav-node-${node.node_id}`}
            data-lineage={onLineage ? "true" : undefined}
            data-locked={node.actions_locked ? "true" : undefined}
            aria-current={active ? "true" : undefined}
            aria-label={`${node.node_type} ${node.excerpt || "(sans texte)"}`}
            role="button"
            tabIndex={0}
            transform={`translate(${p.x},${p.y})`}
            className="cursor-pointer outline-none"
            onClick={(e) => {
              e.stopPropagation();
              onSelect(node.node_id);
            }}
            onKeyDown={(e) => {
              if (e.key === "Enter" || e.key === " ") onSelect(node.node_id);
            }}
          >
            <title>{node.excerpt || (node.parent_id ? "(sans texte)" : "Origine")}</title>
            {active && <circle r={15} fill="none" stroke="var(--color-accent)" strokeWidth={2} />}
            <circle
              r={node.parent_id === null ? 10 : 8}
              fill={TYPE_FILL[node.node_type]}
              stroke={onLineage ? "var(--color-accent)" : "var(--color-panel)"}
              strokeWidth={onLineage ? 3 : 2}
              strokeDasharray={node.actions_locked ? "3 2" : undefined}
              opacity={node.actions_locked ? 0.6 : 1}
            />
            {node.actions_locked && (
              <text x={10} y={-8} fontSize={10} aria-hidden="true">
                🔒
              </text>
            )}
            {label && (
              <text x={14} y={4} fontSize={11} fill="var(--color-ink)" className="pointer-events-none select-none">
                {label}
              </text>
            )}
          </g>
        );
      })}
    </>
  );
});

/** Arbre interactif du DAG : zoom (molette), pan (glisser), recentrage auto sur le nœud actif. */
export function DagTreeView({ nodes, activeNodeId, lineageIds, onSelect }: DagTreeViewProps) {
  const container = useRef<HTMLDivElement>(null);
  const layout = useMemo(() => layoutTree(nodes), [nodes]);
  const [view, setView] = useState<Viewport>({ k: 1, x: 0, y: 0 });
  const drag = useRef<{ x: number; y: number; moved: boolean } | null>(null);

  const size = () => {
    const el = container.current;
    return el && el.clientWidth && el.clientHeight ? { width: el.clientWidth, height: el.clientHeight } : FALLBACK_SIZE;
  };

  const recenter = useCallback(() => {
    const target = activeNodeId ? layout.positions.get(activeNodeId) : undefined;
    if (!target) return;
    const { width, height } = size();
    setView((v) => ({ k: v.k, x: width / 2 - target.x * v.k, y: height / 2 - target.y * v.k }));
  }, [activeNodeId, layout]);

  useEffect(recenter, [recenter]);

  // Molette : listener non passif pour empêcher le défilement de la page pendant le zoom.
  useEffect(() => {
    const el = container.current;
    if (!el) return;
    const onWheel = (e: WheelEvent) => {
      e.preventDefault();
      const rect = el.getBoundingClientRect();
      const cx = e.clientX - rect.left;
      const cy = e.clientY - rect.top;
      setView((v) => {
        const k = clamp(v.k * Math.exp(-e.deltaY * 0.0015), MIN_SCALE, MAX_SCALE);
        return { k, x: cx - ((cx - v.x) * k) / v.k, y: cy - ((cy - v.y) * k) / v.k };
      });
    };
    el.addEventListener("wheel", onWheel, { passive: false });
    return () => el.removeEventListener("wheel", onWheel);
  }, []);

  const zoomBy = (factor: number) => {
    const { width, height } = size();
    setView((v) => {
      const k = clamp(v.k * factor, MIN_SCALE, MAX_SCALE);
      return { k, x: width / 2 - ((width / 2 - v.x) * k) / v.k, y: height / 2 - ((height / 2 - v.y) * k) / v.k };
    });
  };

  return (
    <div className="relative min-h-0 flex-1">
      <div
        ref={container}
        data-testid="dag-viewport"
        className="absolute inset-0 cursor-grab touch-none overflow-hidden active:cursor-grabbing"
        onPointerDown={(e) => {
          drag.current = { x: e.clientX, y: e.clientY, moved: false };
        }}
        onPointerMove={(e) => {
          const d = drag.current;
          if (!d) return;
          const dx = e.clientX - d.x;
          const dy = e.clientY - d.y;
          if (!d.moved && Math.hypot(dx, dy) < 3) return;
          d.moved = true;
          drag.current = { x: e.clientX, y: e.clientY, moved: true };
          setView((v) => ({ ...v, x: v.x + dx, y: v.y + dy }));
        }}
        onPointerUp={() => (drag.current = null)}
        onPointerLeave={() => (drag.current = null)}
      >
        <svg width="100%" height="100%" role="tree" aria-label={`DAG de la session (${nodes.length} nœuds)`}>
          <g data-testid="dag-transform" transform={`translate(${view.x},${view.y}) scale(${view.k})`}>
            <TreeGraph nodes={nodes} layout={layout} activeNodeId={activeNodeId} lineageIds={lineageIds} onSelect={onSelect} />
          </g>
        </svg>
      </div>
      <div className="absolute right-2 bottom-2 flex gap-1">
        {[
          { label: "Zoom avant", text: "+", run: () => zoomBy(1.25) },
          { label: "Zoom arrière", text: "−", run: () => zoomBy(0.8) },
          { label: "Recentrer sur le nœud actif", text: "◎", run: recenter },
        ].map((b) => (
          <button
            key={b.label}
            type="button"
            aria-label={b.label}
            title={b.label}
            onClick={b.run}
            className="h-7 w-7 rounded-md border border-line bg-panel text-sm shadow-sm"
          >
            {b.text}
          </button>
        ))}
      </div>
    </div>
  );
}
