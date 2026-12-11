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
  resolve: (name) => {
    const pages = import.meta.glob<DefineComponent>("./Pages/**/*.vue", { eager: true });
    return pages[`./Pages/${name}.vue`];
  },
  setup({ el, App, props, plugin }) {
    const app = createApp({ render: () => h(App, props) }).use(plugin);
    installGettext(app);
    installVueErrorReporting(app);
    app.mount(el);
  },
});
