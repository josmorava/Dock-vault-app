import { router } from "@inertiajs/vue3";
import type { App } from "vue";

/** Avisa al servidor de los errores de JavaScript y de red que le ocurren a alguien, para que queden en el mismo log
 *  que lo demás (`client :: …`). Manda solo el tipo, el mensaje corto, el lugar del código y la página (sin
 *  parámetros); nunca el contenido de formularios ni de documentos. Cada mensaje se manda una vez y como mucho 5
 *  por carga de página, y el servidor lo limita además por IP. */
export const MAX_REPORTS = 5;

export class ReportBudget {
  private seen = new Set<string>();

  /** `true` si este mensaje todavía debe mandarse (no repetido y dentro del tope). */
  take(message: string): boolean {
    if (this.seen.has(message) || this.seen.size >= MAX_REPORTS) return false;
    this.seen.add(message);
    return true;
  }
}

export function cleanMessage(value: unknown): string {
  const text = value instanceof Error ? `${value.name}: ${value.message}` : String(value ?? "");
  return text.replace(/\s+/g, " ").trim().slice(0, 300);
}

function csrfToken(): string {
  const match = document.cookie.match(/(?:^|; )XSRF-TOKEN=([^;]*)/);
  return match ? decodeURIComponent(match[1]) : "";
}

const budget = new ReportBudget();

export function reportClientError(kind: "js" | "promise" | "vue" | "network", value: unknown, where = ""): void {
  const message = cleanMessage(value);
  if (!message || !budget.take(`${kind}:${message}`)) return;
  void fetch("/client-errors", {
    method: "POST",
    keepalive: true,
    credentials: "same-origin",
    headers: { "Content-Type": "application/json", "X-XSRF-TOKEN": csrfToken() },
    body: JSON.stringify({ kind, message, where: where.slice(0, 120), page: window.location.pathname }),
  }).catch(() => undefined);
}

export function installErrorReporting(): void {
  window.addEventListener("error", (event) => {
    if (event.target && event.target !== window) return; // un recurso que no cargó, no un error de código
    reportClientError("js", event.error ?? event.message, `${event.filename.split("/").pop() ?? ""}:${event.lineno}`);
  });
  window.addEventListener("unhandledrejection", (event) => reportClientError("promise", event.reason));
  router.on("exception", (event) => reportClientError("network", event.detail.exception));
}

export function installVueErrorReporting(app: App): void {
  app.config.errorHandler = (error, _instance, info) => {
    reportClientError("vue", error, info);
    console.error(error);
  };
}
