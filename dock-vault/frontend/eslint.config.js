import js from "@eslint/js";
import pluginVue from "eslint-plugin-vue";
import globals from "globals";
import tseslint from "typescript-eslint";
import vueParser from "vue-eslint-parser";

// Flat config (ESLint 10), como Corpus pero con TypeScript. ESLint se ocupa de los errores y de las buenas
// prácticas de Vue; el formato no se discute (sin reglas de estilo: nada de comillas o sangrías forzadas).
export default tseslint.config(
  { ignores: ["dist/**", "node_modules/**", "coverage/**"] },

  js.configs.recommended,
  ...tseslint.configs.recommended,
  ...pluginVue.configs["flat/recommended"],

  {
    languageOptions: {
      globals: { ...globals.browser, ...globals.es2022 },
    },
  },

  // .vue: el <script lang="ts"> lo analiza typescript-eslint dentro del parser de Vue
  {
    files: ["**/*.vue"],
    languageOptions: {
      parser: vueParser,
      parserOptions: { parser: tseslint.parser, extraFileExtensions: [".vue"], sourceType: "module" },
    },
  },

  {
    rules: {
      // Permite { omitida, ...resto } para excluir claves, y `_x` para lo que se ignora a propósito
      "@typescript-eslint/no-unused-vars": ["error", { ignoreRestSiblings: true, argsIgnorePattern: "^_", varsIgnorePattern: "^_" }],
      // La gettext del proyecto se llama `_()` y los componentes de una sola palabra (Icon, Modal…) son válidos
      "vue/multi-word-component-names": "off",
      // Con TypeScript una prop opcional ya vale `undefined`: pedirle un valor por defecto es ruido
      "vue/require-default-prop": "off",
      // El proyecto escribe los elementos en una línea (clases de Tailwind largas): ESLint no impone el formato
      "vue/max-attributes-per-line": "off",
      "vue/singleline-html-element-content-newline": "off",
      "vue/multiline-html-element-content-newline": "off",
      "vue/html-self-closing": "off",
      "vue/html-indent": "off",
      "vue/html-closing-bracket-newline": "off",
      "vue/first-attribute-linebreak": "off",
    },
  },

  // Las props de las páginas son las claves que manda Django por Inertia (snake_case): no se pueden renombrar aquí
  {
    files: ["src/Pages/**/*.vue"],
    rules: { "vue/prop-name-casing": "off" },
  },

  // Las pruebas pueden usar `any` y no-null-assertions para montar casos
  {
    files: ["**/*.test.ts"],
    rules: { "@typescript-eslint/no-explicit-any": "off", "@typescript-eslint/no-non-null-assertion": "off" },
  },
);
