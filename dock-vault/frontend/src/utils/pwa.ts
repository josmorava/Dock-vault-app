/** App instalable (PWA, spec 04): registrar el service worker y ofrecer «Instalar». */
import { ref } from "vue";

interface InstallPromptEvent extends Event {
  prompt: () => Promise<void>;
  userChoice: Promise<{ outcome: "accepted" | "dismissed" }>;
}

export type InstallState = "installed" | "prompt" | "ios" | "manual";

/** El aviso de instalación del navegador (Chrome, Edge, Android). Llega una vez, al cargar: se guarda para el botón. */
const deferred = ref<InstallPromptEvent | null>(null);
const installed = ref(false);

interface Env {
  userAgent: string;
  standalone: boolean;
  canPrompt: boolean;
}

/** Qué se le puede ofrecer a esta persona: ya instalada, el botón, los pasos de iPhone o los del menú del navegador. */
export function installState(env: Env): InstallState {
  if (env.standalone) return "installed";
  if (env.canPrompt) return "prompt";
  if (/iPhone|iPad|iPod/.test(env.userAgent) || (/Macintosh/.test(env.userAgent) && /Mobile/.test(env.userAgent))) return "ios";
  return "manual";
}

function isStandalone(): boolean {
  return window.matchMedia?.("(display-mode: standalone)").matches || (navigator as Navigator & { standalone?: boolean }).standalone === true;
}

export function currentInstallState(): InstallState {
  return installState({ userAgent: navigator.userAgent, standalone: installed.value || isStandalone(), canPrompt: deferred.value !== null });
}

/** Muestra el aviso del navegador. Devuelve si la persona aceptó. */
export async function promptInstall(): Promise<boolean> {
  const event = deferred.value;
  if (!event) return false;
  await event.prompt();
  const { outcome } = await event.userChoice;
  deferred.value = null;
  if (outcome === "accepted") installed.value = true;
  return outcome === "accepted";
}

/** Estado reactivo para la interfaz (se vuelve a leer cuando llega o se usa el aviso). */
export function useInstall() {
  return { deferred, installed };
}

/** Al arrancar la app: registra `/sw.js` (avisos push y página sin conexión) y guarda el aviso de instalación. */
export function initPwa(): void {
  if (typeof window === "undefined") return;
  window.addEventListener("beforeinstallprompt", (event) => {
    event.preventDefault(); // sin la mini barra del navegador: se ofrece en Ajustes
    deferred.value = event as InstallPromptEvent;
  });
  window.addEventListener("appinstalled", () => {
    installed.value = true;
    deferred.value = null;
  });
  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("/sw.js", { scope: "/" }).catch(() => {
      // sin service worker la app funciona igual (solo sin avisos push ni página sin conexión)
    });
  }
}
