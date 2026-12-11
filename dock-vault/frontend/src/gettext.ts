// Traducciones del frontend: envuelve las funciones globales que define el catálogo que genera Django
// (`generate_i18n_js`, ver backend). Si el catálogo no está cargado, se muestran los textos originales.
//
// Uso:  plantillas → $_("Save")  ·  scripts → _("Save")  ·  plurales → $n_("%s doc", "%s docs", n)
// Los textos van como cadenas literales (nunca con acentos graves ni concatenados) para que
// `manage.py extract_translations` los encuentre y los pase a los .po de cada app.
import type { App } from "vue";

declare global {
  interface Window {
    gettext?: (msgid: string) => string;
    ngettext?: (singular: string, plural: string, count: number) => string;
    interpolate?: (fmt: string, obj: unknown[] | Record<string, unknown>, named?: boolean) => string;
    setlang?: (lang: string) => void;
    __DJANGO_LANG__?: string;
  }
}

export function _(msgid: string): string {
  return window.gettext ? window.gettext(msgid) : msgid;
}

export function n_(singular: string, plural: string, count: number): string {
  if (window.ngettext) return window.ngettext(singular, plural, count);
  return count === 1 ? singular : plural;
}

/** Sustituye %s (lista) o %(nombre)s (objeto) en un texto traducido. */
export function interpolate(fmt: string, values: unknown[] | Record<string, unknown>, named = false): string {
  if (window.interpolate) return window.interpolate(fmt, Array.isArray(values) ? [...values] : values, named);
  if (named) return fmt.replace(/%\((\w+)\)s/g, (_m, key: string) => String((values as Record<string, unknown>)[key]));
  const list = [...(values as unknown[])];
  return fmt.replace(/%s/g, () => String(list.shift()));
}

export function useGettext() {
  return { _, n_, interpolate };
}

export function installGettext(app: App): void {
  app.config.globalProperties.$_ = _;
  app.config.globalProperties.$n_ = n_;
}

declare module "vue" {
  interface ComponentCustomProperties {
    $_: typeof _;
    $n_: typeof n_;
  }
}
