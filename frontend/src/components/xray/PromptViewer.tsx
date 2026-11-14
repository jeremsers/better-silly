import type { PromptXRay } from "../../api/types";

const BLOCK_COLORS: Record<number, string> = {
  1: "var(--color-block-1)",
  2: "var(--color-block-2)",
  3: "var(--color-block-3)",
  4: "var(--color-block-4)",
  5: "var(--color-block-5)",
  6: "var(--color-block-6)",
  7: "var(--color-block-7)",
};

const formatter = new Intl.NumberFormat("fr-FR");

/** Prompt exact transmis au Narrateur, coloré par bloc (1-4 préfixe commun, 5-7 dynamic-tail). */
export function PromptViewer({ prompt }: { prompt: PromptXRay | undefined }) {
  if (!prompt) {
    return (
      <p data-testid="prompt-empty" className="p-3 text-sm text-muted">
        Aucun prompt : ce nœud n'a pas donné lieu à une inférence (racine ou ajustement d'état).
      </p>
    );
  }
  const approx = prompt.tokens_exact ? "" : "≈ ";
  const usable = prompt.context_tokens - prompt.generation_reserve;

  return (
    <div data-testid="prompt-viewer" className="space-y-3 p-3">
      <div className="space-y-1.5">
        <p className="text-sm">
          <span data-testid="prompt-total-tokens" className="font-semibold">
            {approx}
            {formatter.format(prompt.total_tokens)} tokens
          </span>
          <span className="text-muted">
            {" "}
            / {formatter.format(usable)} utilisables · rôle {prompt.role}
          </span>
        </p>
        <div className="flex h-2 overflow-hidden rounded bg-line" aria-hidden="true">
          {prompt.blocks.map((block) => (
            <span
              key={block.index}
              style={{ width: `${(block.tokens / usable) * 100}%`, background: BLOCK_COLORS[block.index] }}
            />
          ))}
        </div>
        <p className="text-xs text-muted">
          {prompt.tokens_exact ? "Décompte exact (tokenizer du modèle)" : "Décompte estimé (llama-server injoignable)"}
          {" · "}historique : {prompt.history_turns} tour(s)
          {prompt.evicted_turns > 0 && `, ${prompt.evicted_turns} évincé(s)`}
        </p>
        {prompt.warnings.map((warning) => (
          <p key={warning} className="rounded bg-danger-soft px-2 py-1 text-xs text-danger">
            {warning}
          </p>
        ))}
      </div>

      <ol className="space-y-2">
        {prompt.blocks.map((block) => (
          <li
            key={block.index}
            data-testid={`prompt-block-${block.index}`}
            data-prefix={block.index <= 4 ? "common" : "dynamic-tail"}
            className="rounded-md border border-line bg-panel"
            style={{ borderLeft: `4px solid ${BLOCK_COLORS[block.index]}` }}
          >
            <details open={block.index >= 5}>
              <summary className="flex cursor-pointer items-center justify-between gap-2 px-3 py-2 text-xs">
                <span className="font-semibold" style={{ color: BLOCK_COLORS[block.index] }}>
                  Bloc {block.index} · {block.title}
                </span>
                <span data-testid={`prompt-block-${block.index}-tokens`} className="shrink-0 font-mono text-muted">
                  {approx}
                  {formatter.format(block.tokens)} tok
                </span>
              </summary>
              <pre className="max-h-80 overflow-auto border-t border-line px-3 py-2 font-mono text-[11px] leading-relaxed whitespace-pre-wrap">
                {block.text}
              </pre>
            </details>
          </li>
        ))}
      </ol>
    </div>
  );
}
