/** ¿Lo que se arrastra son archivos (y no texto o una imagen de la página)? */
export function hasFiles(transfer: { types?: readonly string[] | DOMStringList } | null | undefined): boolean {
  return Array.from(transfer?.types ?? []).includes("Files");
}
