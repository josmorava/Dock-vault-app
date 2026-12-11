/** Pestaña de Ajustes en la URL (`?tab=`, spec 02 R14). */

export const SETTINGS_TABS = ["profile", "organization", "notifications", "security", "appearance", "activity", "users"] as const;
export type SettingsTab = (typeof SETTINGS_TABS)[number];

/** La pestaña pedida en la URL; una desconocida (o ninguna) es «profile». */
export function readTab(search: string): SettingsTab {
  const value = new URLSearchParams(search).get("tab");
  return (SETTINGS_TABS as readonly string[]).includes(value ?? "") ? (value as SettingsTab) : "profile";
}

/** La misma URL con la pestaña; «profile» (la de entrada) no se escribe. */
export function tabUrl(href: string, tab: SettingsTab): string {
  const url = new URL(href);
  if (tab === "profile") url.searchParams.delete("tab");
  else url.searchParams.set("tab", tab);
  return url.pathname + url.search + url.hash;
}
