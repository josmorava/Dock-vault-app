import { computed, ref } from "vue";

/** Elección explícita de la persona. Mientras no haya ninguna, la página sigue el tema del navegador. */
export type ThemeMode = "light" | "dark";

const STORAGE_KEY = "docvault-theme";
const isMode = (value: unknown): value is ThemeMode => value === "light" || value === "dark";

/** Elección guardada en este navegador. Un valor antiguo («system») cuenta como «sin elegir». */
function readStored(): ThemeMode | null {
  try {
    const value = localStorage.getItem(STORAGE_KEY);
    return isMode(value) ? value : null;
  } catch {
    return null;
  }
}

function prefersDark(): boolean {
  return typeof window !== "undefined" && !!window.matchMedia?.("(prefers-color-scheme: dark)").matches;
}

const choice = ref<ThemeMode | null>(readStored());
const systemDark = ref(prefersDark());
const isDark = computed(() => (choice.value ? choice.value === "dark" : systemDark.value));
const mode = computed<ThemeMode>(() => (isDark.value ? "dark" : "light"));

function apply(): void {
  document.documentElement.classList.toggle("dark", isDark.value);
}

let listening = false;

/** Aplica el tema al cargar y, si la persona no ha elegido uno, sigue los cambios del tema del sistema. */
export function initTheme(): void {
  systemDark.value = prefersDark();
  apply();
  const media = window.matchMedia?.("(prefers-color-scheme: dark)");
  if (media && !listening) {
    listening = true;
    media.addEventListener?.("change", (event) => {
      systemDark.value = event.matches;
      apply();
    });
  }
}

/** Elige claro u oscuro y lo recuerda en este navegador. */
export function setThemeMode(next: ThemeMode): void {
  choice.value = next;
  try {
    localStorage.setItem(STORAGE_KEY, next);
  } catch {
    /* sin almacenamiento: el tema vale solo para esta sesión */
  }
  apply();
}

/** Vuelve a seguir el tema del navegador (olvida la elección). */
export function resetThemeChoice(): void {
  choice.value = null;
  systemDark.value = prefersDark();
  try {
    localStorage.removeItem(STORAGE_KEY);
  } catch {
    /* nada que olvidar */
  }
  apply();
}

/** Usa el tema guardado en el perfil solo si este navegador aún no eligió uno («system» en el perfil = sin elegir). */
export function adoptServerTheme(serverMode: string | undefined): void {
  if (readStored() === null && isMode(serverMode)) {
    choice.value = serverMode;
    apply();
  }
}

export function useTheme() {
  /** Pasa de claro a oscuro y viceversa, partiendo de lo que se está viendo ahora. */
  function toggle(): void {
    setThemeMode(isDark.value ? "light" : "dark");
  }
  return { mode, isDark, setThemeMode, toggle };
}
