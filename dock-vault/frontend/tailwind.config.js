/** Tokens del estilo híbrido Quiet Archive × DocuPunk (ver .docs/04-UIUX-Design-Brief.md §2).
 *  Los colores son variables CSS (main.css) que cambian con la clase `dark`; aquí solo se nombran. */
const token = (name) => `rgb(var(--${name}) / <alpha-value>)`;

/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{vue,ts,js}"],
  theme: {
    extend: {
      colors: {
        canvas: token("canvas"),
        surface: token("surface"),
        raised: token("raised"),
        sunken: token("sunken"),
        thumb: token("thumb"),
        line: { DEFAULT: token("line"), strong: token("line-strong") },
        ink: { DEFAULT: token("ink"), 2: token("ink-2"), 3: token("ink-3") },
        ctrl: token("ctrl"),
        edge: token("edge"),
        brand: { DEFAULT: token("brand"), ink: token("on-brand") },
        pop: { DEFAULT: token("pop"), ink: token("on-pop") },
        fav: token("fav"),
        ok: token("ok"),
        danger: token("danger"),
        // Stickers de categoría: relleno pastel fijo y texto oscuro fijo en ambos modos
        sticker: {
          ink: "#111213",
          identity: "#C7CCFF",
          education: "#A8EDEA",
          health: "#FFC2BF",
          legal: "#FFE0A3",
          finance: "#B5F0CD",
          vehicles: "#BBD9FF",
          housing: "#DCCBFF",
          other: "#DADDE0",
        },
      },
      boxShadow: {
        // Sombras duras (sin desenfoque): el color sale del token `shadow` y cambia en modo oscuro
        hard: "3px 3px 0 0 rgb(var(--shadow))",
        "hard-sm": "2px 2px 0 0 rgb(var(--shadow))",
        "hard-lg": "5px 5px 0 0 rgb(var(--shadow))",
        "hard-xl": "6px 6px 0 0 rgb(var(--shadow))",
        "hard-pop": "3px 3px 0 0 rgb(var(--pop))",
      },
      fontFamily: {
        display: ['"Space Grotesk Variable"', '"Space Grotesk"', "system-ui", "sans-serif"],
        sans: ['"Inter Variable"', "Inter", "system-ui", "-apple-system", "Segoe UI", "sans-serif"],
      },
      borderRadius: { xl: "0.75rem", "2xl": "1rem" },
    },
  },
  plugins: [],
};
