/** Notificaciones push en el navegador (spec 03 D12, D15). El service worker vive en `/sw.js`. */

export type PushSupport = "ok" | "unsupported" | "ios-install";

interface Env {
  hasWorker: boolean;
  hasPush: boolean;
  userAgent: string;
  standalone: boolean;
}

function currentEnv(): Env {
  return {
    hasWorker: typeof navigator !== "undefined" && "serviceWorker" in navigator,
    hasPush: typeof window !== "undefined" && "PushManager" in window && "Notification" in window,
    userAgent: typeof navigator !== "undefined" ? navigator.userAgent : "",
    standalone:
      typeof window !== "undefined" &&
      (window.matchMedia?.("(display-mode: standalone)").matches || (navigator as Navigator & { standalone?: boolean }).standalone === true),
  };
}

/** En iPhone/iPad solo funciona con la app añadida a la pantalla de inicio: se avisa de ello en vez de «no compatible». */
export function pushSupport(env: Env = currentEnv()): PushSupport {
  const ios = /iPhone|iPad|iPod/.test(env.userAgent);
  if (ios && !env.standalone) return "ios-install";
  return env.hasWorker && env.hasPush ? "ok" : "unsupported";
}

/** La clave pública VAPID viene en base64url; el navegador la pide en bytes. */
export function keyToBytes(base64url: string): Uint8Array<ArrayBuffer> {
  const padded = (base64url + "=".repeat((4 - (base64url.length % 4)) % 4)).replace(/-/g, "+").replace(/_/g, "/");
  const raw = atob(padded);
  const bytes = new Uint8Array(new ArrayBuffer(raw.length));
  for (let i = 0; i < raw.length; i += 1) bytes[i] = raw.charCodeAt(i);
  return bytes;
}

async function registration(): Promise<ServiceWorkerRegistration> {
  await navigator.serviceWorker.register("/sw.js", { scope: "/" });
  return navigator.serviceWorker.ready;
}

/** La suscripción de este navegador, si la hay. */
export async function currentSubscription(): Promise<PushSubscription | null> {
  const existing = await navigator.serviceWorker.getRegistration("/");
  return existing ? existing.pushManager.getSubscription() : null;
}

/** Pide permiso y suscribe este navegador. Devuelve `null` si la persona no da permiso. */
export async function subscribe(publicKey: string): Promise<PushSubscriptionJSON | null> {
  const permission = await Notification.requestPermission();
  if (permission !== "granted") return null;
  const reg = await registration();
  const sub = (await reg.pushManager.getSubscription()) ?? (await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: keyToBytes(publicKey) }));
  return sub.toJSON();
}

/** Da de baja este navegador y devuelve su endpoint (para borrarlo también en el servidor). */
export async function unsubscribe(): Promise<string | null> {
  const sub = await currentSubscription();
  if (!sub) return null;
  const endpoint = sub.endpoint;
  await sub.unsubscribe();
  return endpoint;
}
