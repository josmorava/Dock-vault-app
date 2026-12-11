/** Si una petición de Inertia «tiene éxito» pero acaba en /login, es que la sesión caducó (el servidor redirigió
 *  al login). El registro de consola no debe presentarlo como un guardado correcto. */
export function lostSession(url: string): boolean {
  return url.split("?")[0].replace(/\/+$/, "") === "/login";
}

export const SESSION_LOST_MESSAGE = "la sesión caducó: hay que iniciar sesión de nuevo";
