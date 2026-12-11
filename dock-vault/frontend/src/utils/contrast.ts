/** Contraste de color según WCAG 2.x (para comprobar que los tokens del tema cumplen lo mínimo). */
export type Rgb = [number, number, number];

function channel(value: number): number {
  const v = value / 255;
  return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
}

export function luminance([r, g, b]: Rgb): number {
  return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b);
}

/** Relación de contraste entre dos colores (de 1 a 21). */
export function contrastRatio(a: Rgb, b: Rgb): number {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
}

/** Lee `--nombre: R G B;` de un bloque de CSS (`:root` o `.dark`). */
export function readTokens(css: string, selector: string): Record<string, Rgb> {
  const start = css.indexOf(`${selector} {`);
  if (start < 0) return {};
  const block = css.slice(start, css.indexOf("}", start));
  const tokens: Record<string, Rgb> = {};
  for (const match of block.matchAll(/--([\w-]+):\s*(\d+)\s+(\d+)\s+(\d+)\s*;/g)) tokens[match[1]] = [Number(match[2]), Number(match[3]), Number(match[4])];
  return tokens;
}
