/**
 * PNG RGBA procéduraux (sans dépendance) pour les tests fonctionnels : calques de sprite paper-doll
 * (buste, tenue, expression) superposables et un décor. Format identique aux sorties de l'Asset Factory
 * (832×1216 réduit à 208×304, fond transparent).
 */
import { crc32, deflateSync } from "node:zlib";

type RGBA = [number, number, number, number];

export class Canvas {
  readonly data: Uint8Array;
  constructor(readonly width: number, readonly height: number) {
    this.data = new Uint8Array(width * height * 4);
  }

  private set(x: number, y: number, [r, g, b, a]: RGBA): void {
    if (x < 0 || y < 0 || x >= this.width || y >= this.height) return;
    const i = (y * this.width + x) * 4;
    this.data.set([r, g, b, a], i);
  }

  rect(x0: number, y0: number, w: number, h: number, color: RGBA): this {
    for (let y = y0; y < y0 + h; y++) for (let x = x0; x < x0 + w; x++) this.set(x, y, color);
    return this;
  }

  ellipse(cx: number, cy: number, rx: number, ry: number, color: RGBA): this {
    for (let y = Math.floor(cy - ry); y <= cy + ry; y++)
      for (let x = Math.floor(cx - rx); x <= cx + rx; x++)
        if (((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1) this.set(x, y, color);
    return this;
  }

  gradient(top: RGBA, bottom: RGBA): this {
    for (let y = 0; y < this.height; y++) {
      const t = y / (this.height - 1);
      const c = top.map((v, i) => Math.round(v + (bottom[i] - v) * t)) as RGBA;
      this.rect(0, y, this.width, 1, c);
    }
    return this;
  }

  png(): Buffer {
    const chunk = (type: string, body: Buffer) => {
      const head = Buffer.alloc(8);
      head.writeUInt32BE(body.length, 0);
      head.write(type, 4, "ascii");
      const crc = Buffer.alloc(4);
      crc.writeUInt32BE(crc32(Buffer.concat([head.subarray(4), body])) >>> 0, 0);
      return Buffer.concat([head, body, crc]);
    };
    const ihdr = Buffer.alloc(13);
    ihdr.writeUInt32BE(this.width, 0);
    ihdr.writeUInt32BE(this.height, 4);
    ihdr.set([8, 6, 0, 0, 0], 8); // 8 bits, RGBA
    const rows = Buffer.alloc((this.width * 4 + 1) * this.height);
    for (let y = 0; y < this.height; y++) {
      rows[y * (this.width * 4 + 1)] = 0; // filtre « None »
      rows.set(this.data.subarray(y * this.width * 4, (y + 1) * this.width * 4), y * (this.width * 4 + 1) + 1);
    }
    return Buffer.concat([
      Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]),
      chunk("IHDR", ihdr),
      chunk("IDAT", deflateSync(rows)),
      chunk("IEND", Buffer.alloc(0)),
    ]);
  }
}

const W = 208;
const H = 304;
const SKIN: RGBA = [236, 200, 170, 255];

/** Buste neutre : tête, cou, épaules (chemise). */
export function spriteBase(hair: RGBA): Buffer {
  return new Canvas(W, H)
    .rect(36, 190, 136, 114, [228, 228, 222, 255])
    .rect(92, 150, 24, 44, SKIN)
    .ellipse(104, 110, 46, 56, SKIN)
    .ellipse(104, 70, 50, 28, hair)
    .png();
}

/** Tenue : manteau sur le buste (zone corps uniquement, transparent ailleurs). */
export function spriteOutfit(color: RGBA): Buffer {
  return new Canvas(W, H).rect(30, 196, 60, 108, color).rect(118, 196, 60, 108, color).png();
}

/** Expression : yeux et bouche sur la tête (zone visage uniquement). */
export function spriteExpression(kind: "neutre" | "méfiant"): Buffer {
  const c = new Canvas(W, H);
  const eye: RGBA = [40, 30, 30, 255];
  if (kind === "méfiant") {
    c.rect(76, 104, 20, 5, eye).rect(112, 104, 20, 5, eye).rect(72, 96, 26, 4, [90, 60, 40, 255])
      .rect(110, 92, 26, 4, [90, 60, 40, 255]).rect(92, 140, 24, 4, [150, 70, 70, 255]);
  } else {
    c.ellipse(86, 106, 6, 6, eye).ellipse(122, 106, 6, 6, eye).rect(94, 138, 20, 4, [170, 90, 90, 255]);
  }
  return c.png();
}

/** Décor : nuit pluvieuse, vitrine éclairée. */
export function decor(): Buffer {
  return new Canvas(416, 288)
    .gradient([22, 26, 48, 255], [70, 52, 40, 255])
    .rect(40, 70, 150, 120, [220, 170, 90, 255])
    .rect(46, 76, 138, 108, [250, 210, 130, 255])
    .rect(240, 120, 140, 168, [60, 40, 30, 255])
    .rect(0, 250, 416, 38, [40, 30, 26, 255])
    .png();
}
