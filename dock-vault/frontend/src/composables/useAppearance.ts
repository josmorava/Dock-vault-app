import { ref } from "vue";

/** Preferencias de apariencia: se guardan en ESTE navegador y se aplican como clases/atributos en
 *  `<html>`: `data-font` (tamaño de letra), `hc` (alto contraste) y `no-motion` (sin animaciones). */
export type FontSize = "normal" | "large" | "xlarge";
export type Contrast = "normal" | "high";
export type Motion = "on" | "off";
export type Density = "comfortable" | "compact";

const KEYS = { font: "docvault-font", contrast: "docvault-contrast", motion: "docvault-motion", density: "docvault-density" } as const;

export const FONT_SIZES: readonly FontSize[] = ["normal", "large", "xlarge"];
export const parseFont = (value: unknown): FontSize => (FONT_SIZES.includes(value as FontSize) ? (value as FontSize) : "normal");
export const parseContrast = (value: unknown): Contrast => (value === "high" ? "high" : "normal");
export const parseDensity = (value: unknown): Density => (value === "compact" ? "compact" : "comfortable");
export const parseMotion = (value: unknown): Motion => (value === "off" ? "off" : "on");

function read(key: string): string | null {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}
function write(key: string, value: string): void {
  try {
    localStorage.setItem(key, value);
  } catch {
    /* sin almacenamiento: vale solo para esta sesión */
  }
}

const font = ref<FontSize>(parseFont(read(KEYS.font)));
const contrast = ref<Contrast>(parseContrast(read(KEYS.contrast)));
const motion = ref<Motion>(parseMotion(read(KEYS.motion)));
const density = ref<Density>(parseDensity(read(KEYS.density)));

function apply(): void {
  const root = document.documentElement;
  root.dataset.font = font.value;
  root.classList.toggle("hc", contrast.value === "high");
  root.classList.toggle("no-motion", motion.value === "off");
  root.dataset.density = density.value;
}

/** Aplica lo guardado al cargar la página. */
export function initAppearance(): void {
  font.value = parseFont(read(KEYS.font));
  contrast.value = parseContrast(read(KEYS.contrast));
  motion.value = parseMotion(read(KEYS.motion));
  density.value = parseDensity(read(KEYS.density));
  apply();
}

export function useAppearance() {
  return {
    font,
    contrast,
    motion,
    density,
    setFont(next: FontSize) {
      font.value = next;
      write(KEYS.font, next);
      apply();
    },
    setContrast(next: Contrast) {
      contrast.value = next;
      write(KEYS.contrast, next);
      apply();
    },
    setDensity(next: Density) {
      density.value = next;
      write(KEYS.density, next);
      apply();
    },
    setMotion(next: Motion) {
      motion.value = next;
      write(KEYS.motion, next);
      apply();
    },
  };
}
