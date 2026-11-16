import { useState } from "react";
import { api } from "../../api/client";
import { resolveSprite, type SpriteManifest, type StageCharacter } from "../../utils/stage";

const SLOT: Record<StageCharacter["pos"], string> = {
  left: "left-[4%]",
  center: "left-1/2 -translate-x-1/2",
  right: "right-[4%]",
};

interface CharacterSpriteProps {
  character: StageCharacter;
  manifest: SpriteManifest | null;
  dimmed: boolean; // un autre personnage a la parole
  speaking: boolean; // parole TTS en cours : micro-rebond vertical
}

/**
 * Sprite modulaire (paper-doll) : buste `base` + calque de tenue + calque d'expression, superposés.
 * Expression absente du manifeste (ou image introuvable) => expression `neutre`. Sans manifeste : silhouette.
 */
export function CharacterSprite({ character, manifest, dimmed, speaking }: CharacterSpriteProps) {
  const [broken, setBroken] = useState<string | null>(null); // expression dont l'image n'a pas pu être chargée
  const emotion = broken === character.emotion ? "neutre" : character.emotion;
  const layers = resolveSprite(manifest, emotion, character.outfit);
  const fallback = layers.fallback || broken === character.emotion;
  const hasArt = Boolean(layers.base || layers.outfit || layers.expression);

  return (
    <figure
      data-testid={`sprite-${character.char}`}
      data-pos={character.pos}
      data-expression={layers.expressionName}
      data-fallback={fallback ? "true" : "false"}
      data-dimmed={dimmed ? "true" : "false"}
      data-speaking={speaking ? "true" : "false"}
      data-leaving={character.leaving ? "true" : "false"}
      aria-label={`${character.char} (${layers.expressionName})`}
      className={`ui-sprite absolute bottom-0 z-[2] m-0 flex h-[92%] w-[30%] max-w-56 flex-col items-center justify-end transition-[opacity,filter,transform] duration-300 ${SLOT[character.pos]} ${
        character.leaving ? "pointer-events-none translate-y-3 opacity-0" : "sprite-enter"
      } ${dimmed ? "brightness-50 saturate-50" : ""}`}
    >
      <div className={`relative h-full w-full ${speaking ? "sprite-bounce" : ""}`}>
        {hasArt ? (
          [layers.base, layers.outfit, layers.expression].map(
            (src, i) =>
              src && (
                <img
                  key={i}
                  src={api.assetUrl(src)}
                  alt=""
                  draggable={false}
                  onError={i === 2 && emotion !== "neutre" ? () => setBroken(character.emotion) : undefined}
                  className="absolute inset-0 h-full w-full object-contain object-bottom select-none"
                />
              ),
          )
        ) : (
          <div className="absolute inset-x-[18%] bottom-0 top-[12%] flex items-start justify-center rounded-t-full bg-ink/25 pt-[22%] text-3xl font-semibold text-canvas/90">
            {character.char.slice(0, 1).toUpperCase()}
          </div>
        )}
      </div>
      <figcaption className="mb-1 rounded bg-stage-caption px-1.5 text-[11px] text-on-stage">
        {character.char}
        {character.outfit && <span className="opacity-70"> · {character.outfit}</span>}
        <span className="opacity-70"> · {layers.expressionName}</span>
      </figcaption>
    </figure>
  );
}
