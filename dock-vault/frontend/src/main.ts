import { createInertiaApp } from "@inertiajs/vue3";
import { createApp, h, type DefineComponent } from "vue";
import "./main.css";
import { initAppearance } from "./composables/useAppearance";
import { initTheme } from "./composables/useTheme";
import { installGettext } from "./gettext";
import { installErrorReporting, installVueErrorReporting } from "./utils/errorReport";
import { installFormGuard } from "./utils/formGuard";
import { initPwa } from "./utils/pwa";

initTheme();
initAppearance();
initPwa();
installFormGuard();
installErrorReporting();

createInertiaApp({
  // Cada página es su propio archivo: se descarga al entrar en ella, así la primera carga no trae el panel de
  // administración, los textos legales ni lo que esa persona quizá nunca abra.
  resolve: async (name) => {
    const pages = import.meta.glob<{ default: DefineComponent }>("./Pages/**/*.vue");
    return (await pages[`./Pages/${name}.vue`]()).default;
  },
  setup({ el, App, props, plugin }) {
    const app = createApp({ render: () => h(App, props) }).use(plugin);
    installGettext(app);
    installVueErrorReporting(app);
    app.mount(el);
  },
});
