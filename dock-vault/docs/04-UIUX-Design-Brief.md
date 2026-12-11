# UI/UX Design Brief — DocVault · v3 (2026-11-20)

> **Estilo adoptado: híbrido Quiet Archive × DocuPunk**, con modo claro y oscuro. Regla de oro: **calma en reposo, golpe al interactuar**.
> - De **Quiet Archive** (minimalista): la estructura aireada, los bordes finos, la jerarquía tranquila y el modo oscuro aprobado.
> - De **DocuPunk** (neobrutalista): borde grueso y sombra dura en lo interactivo, amarillo y morado de marca, stickers y un toque juguetón, para que la app no se vea "tan seria".
> Hay dos vistas previas locales (fuera del repo, en `analisis/`): la del Quiet Archive puro y la del híbrido. **Aprobado por el dueño el 2026-11-20.**

## 1. Principios
- **Calma en reposo:** lo que no se toca (tarjetas, listas, fondos) es neutro, fino y con mucho aire.
- **Golpe al interactuar:** botones, selección, foco, modales y marca usan borde de 2 px, sombra dura sin desenfoque y color.
- **Pocos colores con función:** amarillo = acción primaria; morado = selección y foco; rosa = favoritos; verde = éxito; el resto es neutro. Las categorías se distinguen con stickers pastel.
- **Mobile-first:** cada pantalla se diseña primero para 375 px.
- **Honestidad:** no se muestran afirmaciones de seguridad que la app no cumpla (por ejemplo "zero-knowledge", "AES-256", "air-gapped") hasta que sean ciertas.

## 2. Tokens de color (claro y oscuro)

Se definen **una sola vez** como variables CSS (`:root` y `.dark`) y Tailwind los expone por nombre semántico (`bg-canvas`, `text-ink-2`, `border-edge`, `shadow-hard`…). Nunca se escriben colores sueltos en los componentes.

```
tailwind.config.js → colors: { canvas: "rgb(var(--canvas) / <alpha-value>)", ... }
main.css           → :root { --canvas: 247 247 246; ... }   .dark { --canvas: 17 18 19; ... }
```

La clase `dark` en `<html>` ya la gestiona `useTheme`; `darkMode: "class"` está activo.

| Token | Uso | Claro | Oscuro |
|---|---|---|---|
| `canvas` | Fondo de la página | `#F7F7F6` | `#111213` |
| `surface` | Tarjetas, hojas, inputs | `#FFFFFF` | `#1A1C1D` |
| `raised` | Modales y menús flotantes | `#FFFFFF` | `#232627` |
| `sunken` | Barras, zonas hundidas, estado pulsado | `#F2F2F0` | `#202324` |
| `thumb` | Fondo de miniaturas | `#EEEEED` | `#232627` |
| `line` / `line-strong` | Bordes finos en reposo | `#E5E5E3` / `#DCDCD9` | `#2C2F31` / `#3A3E41` |
| `ink` | Texto principal | `#181A1B` | `#ECECEA` |
| `ink-2` | Texto secundario | `#5E646A` | `#A5AAAF` |
| `ink-3` | Placeholder, inactivo | `#666C72` | `#8A9096` |
| `ctrl` | Borde de controles sin marcar (decorativo) | `#8C9298` | `#7E848A` |
| **`edge`** | **Borde grueso de énfasis (2 px)** | `#181A1B` | `#ECECEA` |
| **`shadow`** | **Color de la sombra dura** | `#181A1B` | `#ECECEA` |
| **`brand`** / `on-brand` | **Acción primaria** (amarillo) y su texto | `#FFE600` / `#181A1B` | `#FFE600` / `#111213` |
| **`pop`** / `on-pop` | **Selección, foco, enlaces** (morado) y su texto | `#7C3AED` / `#FFFFFF` | `#A78BFA` / `#111213` |
| `fav` | Favoritos (rosa) | `#FF2E93` | `#FF5FA9` |
| `ok` | Éxito (verde) | `#4ADE80` | `#4ADE80` |
| `danger` | Texto/borde destructivo y errores | `#924040` | `#E39A97` |
| `scrim` | Fondo tras un modal | `#181A1B` 18 % + blur 8 px | negro 60 % + blur 8 px |

El color de la sombra dura en oscuro (`#ECECEA`) es un token ajustable: si resulta demasiado intenso se atenúa sin tocar componentes.

**Contraste medido** (WCAG; texto ≥ 4,5:1, elementos gráficos ≥ 3:1):

| Par | Claro | Oscuro |
|---|---|---|
| `ink` sobre `canvas` / `surface` | 16,3 / 17,5 ✅ | 15,9 / 14,5 ✅ |
| `ink-2` / `ink-3` sobre `surface` | 6,0 / 5,3 ✅ | 7,3 / 5,3 ✅ |
| `on-brand` sobre `brand` (botón primario) | 13,8 ✅ | 14,8 ✅ |
| `on-pop` sobre `pop` (chip seleccionado) | 5,7 ✅ | 6,9 ✅ |
| `pop` sobre `surface` (enlace/foco) | 5,7 ✅ | 6,3 ✅ |
| `danger` sobre `surface` | 6,9 ✅ | 7,6 ✅ |
| `fav` sobre `surface` (icono) | 3,5 ✅ | 6,1 ✅ |
| `edge` sobre `surface` (borde) | 17,5 ✅ | 14,5 ✅ |

El amarillo `brand` **no se usa nunca como color de texto** (sobre blanco da 1,3:1); solo como relleno con texto `on-brand`.

### Stickers de categoría
Las categorías se identifican con un **sticker**: píldora con relleno pastel, borde de 1,5 px en `edge` y texto `#111213` fijo en ambos modos (todos ≥ 12:1). El nombre siempre va en texto (el color nunca es el único portador de significado).

| Categoría (`code`) | Relleno |
|---|---|
| Identity | `#C7CCFF` |
| Education | `#A8EDEA` |
| Health | `#FFC2BF` |
| Legal | `#FFE0A3` |
| Finance | `#B5F0CD` |
| Vehicles | `#BBD9FF` |
| Housing | `#DCCBFF` |
| Other | `#DADDE0` |

## 3. Tipografía
- **Space Grotesk** para títulos, etiquetas, botones, stickers y marca (da el carácter). **Inter** para el cuerpo y los metadatos (con cifras tabulares).
- Ambas se **empaquetan con la app** (npm: `@fontsource-variable/space-grotesk` y `@fontsource-variable/inter`; licencia libre OFL, verificar al instalarlas); no se cargan de Google. Fallback `system-ui`.

| Estilo | Fuente | Tamaño / interlínea | Peso |
|---|---|---|---|
| `headline-xl` (título de página) | Space Grotesk | 36 / 44 (móvil 28 / 36) | 700 |
| `headline-lg` | Space Grotesk | 28 / 36 | 700 |
| `headline-md` | Space Grotesk | 20 / 28 | 700 |
| `title-sm` (tarjeta) | Space Grotesk | 15-16 / 24 | 700 |
| `body-lg` / `body-md` | Inter | 16 / 26 · 14 / 22 | 400 |
| `body-sm` / metadatos | Inter | 12 / 18 | 400 |
| `label` (botón, chip, sticker) | Space Grotesk | 12-14 / 16-20 | 600-700 |

- **Mínimo 12 px** para cualquier texto legible.

## 4. Forma, profundidad e interacción

| Elemento | En reposo (calma) | Con énfasis (golpe) |
|---|---|---|
| Tarjeta de documento | borde 1 px `line`, radio 12, sin sombra | hover: borde 2 px `edge`, sube 2 px a la izquierda/arriba y sombra dura de 5 px |
| Botón | siempre borde 2 px `edge` + sombra dura 3 px, radio 8 | hover: se desplaza (−2, −2) y sombra 5 px · pulsado: (+3, +3) y sombra 0 |
| Botón primario | relleno `brand`, texto `on-brand` | igual |
| Botón secundario / destructivo | relleno `surface`, texto `ink` / `danger` | igual |
| Input y buscador | borde 1 px `line-strong`, radio 8 | foco: borde 2 px `edge` + sombra dura de 3 px en `pop` |
| Chip de filtro | píldora, borde 1 px | seleccionado: relleno `pop`, borde 2 px `edge`, sombra 2 px |
| Navegación activa | texto `ink-2`, sin fondo | relleno `brand`, borde 2 px `edge`, sombra 3 px |
| Modal y dropzone | — | modal: borde 2 px `edge`, radio 16, sombra 6 px, `scrim` detrás · dropzone: borde discontinuo 2 px |
| Sticker / etiqueta de extensión | — | sticker: pastel + borde 1,5 px · extensión: etiqueta `edge` con texto `canvas`, mayúsculas |

- **Radios:** 8 px (botones, inputs), 12 px (tarjetas), 16 px (modales, dropzone), píldora solo para chips y stickers.
- **Sin sombras difuminadas:** la profundidad es siempre una sombra dura (offset, sin blur) o un escalón de tono.
- **Rejilla:** móvil 4 columnas, margen 16-20 px · tablet 8 columnas, margen 32 px · escritorio 12 columnas, máx. 1280 px, margen 48 px.
- **Foco de teclado:** contorno de 3 px en `pop` con 3 px de separación (`:focus-visible`, global y en `AppButton`), además del efecto de foco del input; con el ratón no se ve.
- **Carga:** `AppButton loading` (anillo girando que reemplaza al icono, `aria-busy`, bloqueado); `LoadingShimmer` para archivos que tardan (destello suave + anillo + «Cargando documento…»). Con «reducir movimiento» no hay destello.
- **Transiciones:** View Transition leve (0,32 s) al abrir y cerrar la pantalla completa de una imagen; sin soporte o con «reducir movimiento», cambio directo.
- **Selección múltiple:** `SelectBox` (casilla de 24 px con borde `edge`, amarilla al marcar), tarjeta/fila marcada con borde `edge` + sombra dura + anillo; `SelectionBar` fija abajo.
- **Movimiento:** las transiciones duran ≤ 120 ms. Con `prefers-reduced-motion` se quita el desplazamiento y solo cambian borde y color.

## 5. Componentes clave

### Logo y favicon
Elegido por el dueño entre 3 propuestas: **«Documento con candado»** (hoja amarilla `brand` con borde y sombra dura `edge`, candado en el centro). Maestro en `frontend/src/assets/brand/logo.svg`; el componente `AppLogo.vue` lo dibuja en la barra lateral, la cabecera móvil y el login. Los iconos que sirve Django (`backend/static/favicon/`: `favicon.svg`, `.ico`, 32 px, `apple-touch-icon` 180 px, 192 y 512 px y `site.webmanifest`) se generan con `frontend/scripts/make_favicons.py` y se enlazan en `backend/templates/index.html`; `/favicon.ico` redirige al estático. Las propuestas descartadas viven en `analisis/favicon/`.

### Botones
Primario (amarillo), secundario (superficie) y destructivo (texto `danger`, nunca relleno rojo). 42 px de alto (mínimo 44 px de zona táctil en móvil). Texto en Space Grotesk 700.

### DocumentCard (listado)
- Tarjeta `surface` (reposo: borde fino).
- Miniatura `thumb` con borde fino; arriba a la izquierda la **etiqueta de extensión** (PDF, JPG, DOCX…) y arriba a la derecha la **estrella de favorito** (`fav` si está marcado).
- Debajo: título (`title-sm`, una línea con elipsis), tamaño · fecha (Inter 12 px, cifras tabulares) y el **sticker** de categoría.
- Etiquetas (tags) como chips pequeños; nota truncada a una línea con ícono.
- Móvil: deslizar a la izquierda revela **Editar** y **Eliminar** (texto `danger`), siempre con confirmación posterior.

### UploadModal / Dropzone
- Escritorio: zona de arrastrar y soltar con borde discontinuo de 2 px; al arrastrar, relleno `brand` suave y sombra dura. Móvil: botones grandes "Tomar foto" / "Elegir archivo".
- Al elegir el archivo la zona muestra su nombre y tamaño (la miniatura se genera en el servidor y se ve en la tarjeta). Formulario compacto: nombre, categoría (stickers como radios), tags (chips con sugerencias), vencimiento y nota (textarea siempre visible). Barra de progreso con relleno `brand` y borde `edge`.
- **Editar** y **Reemplazar archivo** reutilizan los mismos componentes (`EditDocumentModal`, `ReplaceFileModal`, con la zona `FileDropzone` compartida con la subida). **Eliminar** usa `ConfirmDialog`: mensaje con el nombre del documento, «Cancelar» a la izquierda y «Eliminar» (peligro) a la derecha con texto explícito. Los avisos de éxito llevan un check (la estrella queda reservada para favorito).
- Implementado con `<dialog>` nativo (foco atrapado, Esc y capa de fondo del navegador); componentes `AppModal`, `AppChip`, `AppTextarea`, `TagInput`, `CategoryPicker`.

### Ajustes → Organización
- Dos tarjetas (categorías y etiquetas; una columna en móvil). Cada fila: sticker o nombre + número de documentos; todas llevan un **candado** que se puede cerrar (amarillo = bloqueada, no se puede eliminar) o abrir; las base eliminadas se restauran desde su propia tarjeta; editar y eliminar como botones pequeños que bajan a la línea siguiente si no caben. La edición es en la propia fila (nombre + `ColorPicker` de 8 círculos pastel). Eliminar usa `ConfirmDialog`.

### FilterBar
- Buscador siempre visible (foco con efecto morado, botón para borrar). Atajo ⌘K / Ctrl+K lo enfoca. Espera 300 ms tras teclear.
- Chips de categoría («Todas» + cada una, con su puntito de color) y de etiquetas (icono de etiqueta + número): sin seleccionar = fino; **seleccionado = morado con borde grueso**. Van en `ChipScroller`: una fila que se desliza en horizontal **sin barra**, con degradado en los bordes y **flechas redondas animadas** (aparecen con fundido solo si hay más chips en esa dirección; pulsarlas desplaza ~70 % del ancho con animación suave; el chip activo se centra al cargar).
- Fila de controles: chips **Favoritos** y **Por vencer**, lista de etiquetas (con su número de documentos), «Limpiar filtros» (solo con filtros activos) y, a la derecha, el orden y el alternador cuadrícula/lista.
- Contador de resultados («12 documentos» / «2 resultados») bajo el título.
- Vista lista: `DocumentRow`, una fila compacta (icono de archivo, nombre, extensión, tamaño · fecha, sticker, aviso de vencimiento y estrella); **sin miniatura** (solo la cuadrícula las carga). En la cuadrícula las fotos se recortan al centro y las hojas (PDF, Word, Excel) por arriba para ver el principio; sin miniatura (`.doc`/`.xls`) se muestra un icono grande con la extensión.
- Estado sin resultados: tarjeta con lupa, «No encontramos documentos con esos filtros» y botón «Limpiar filtros».

### Notas (Fase 3)
- `Notes/Index`: título con contador («18 notas» / «3 resultados») y botón «Nueva nota»; barra con buscador (⌘K, 300 ms) y orden («Última edición» / «Título A-Z»; en móvil el selector ocupa todo el ancho).
- `NoteCard`: tarjeta con título (una línea), primeras 3 líneas del texto (`whitespace-pre-line`, nunca HTML) y «Editada el …»; todo el recuadro abre la nota. Cuadrícula de 1, 2 y 3 columnas.
- `NoteModal`: el mismo modal para crear y editar (título, contenido con contador `n / 20.000` que se pone rojo al 90 %); al editar, «Eliminar» (con confirmación) a la izquierda; cerrar con cambios sin guardar pregunta «¿Descartar los cambios?». En móvil los botones se apilan.
- Estados: sin notas (icono, texto y botón «Nueva nota») y sin resultados («Borrar búsqueda»).
- Vencimiento y recordatorio (2026-12-06): dos campos opcionales en el modal, lado a lado en escritorio y apilados en móvil, con una línea de ayuda debajo. La tarjeta muestra la etiqueta de vencimiento (la misma `ExpiryBadge` de Documentos) y un chip con campana y la fecha del recordatorio: relleno `pop` si ya llegó, contorno si está por llegar.

### Avisos (spec 03 §11)
- **Campana** en la cabecera, junto al idioma y el tema (cuadro de 40 px con borde y sombra dura, como sus vecinos); relleno `brand` cuando se está en `/reminders/`. El número de pendientes va en una pastilla `pop` arriba a la derecha (99+ como máximo).
- `Reminders/Index`: título «Avisos» y cuatro secciones (solo las que tienen algo), cada una con su contador y una línea de ayuda. Cada fila: icono de nota o documento, título (enlace), tipo y fecha; a la derecha, la etiqueta de vencimiento y, en Recordatorios, «Entendido». En móvil la etiqueta y el botón bajan a su propia línea para no cortar el título. Estado vacío: «Estás al día.».
- **Ajustes → Notificaciones**: una tarjeta con el estado de este dispositivo («Activadas» en `ok` / «Desactivadas»), «Activar» (primario) o «Enviar una prueba» + «Desactivar», y el número de dispositivos con avisos. Mensajes claros cuando el servidor no tiene claves, el navegador no es compatible, las bloqueó, o es un iPhone sin la app en la pantalla de inicio.
- **Papelera** (spec 04): filas como las de Avisos (icono, título, «Documento · PNG · Identidad», «En la papelera desde… · Se elimina para siempre en N días», en rojo si quedan ≤ 3). «Restaurar» (secundario) y «Eliminar definitivamente» (peligro; en móvil «Eliminar»). Vacía: tarjeta centrada con la papelera grande.
- **Ajustes → Actividad**: dos tarjetas (lado a lado en escritorio): dispositivos conectados (insignia «Este dispositivo», «Cerrar sesión» en los demás) e historial (acción + nombre enlazado si sigue existiendo; intento fallido en rojo). El historial va **paginado**: tantas filas como caben en la altura de la pantalla (5–12) con «Anterior · Página N de M · Siguiente», para que la página no se alargue. **Ajustes → Perfil** suma la tarjeta «Instalar la app». Toda acción que borra o cierra sesiones pide confirmación con `ConfirmDialog`.

### Navegación: BottomNav (móvil) / Sidebar (escritorio)
- Documentos, Notas, Papelera, Ajustes. Ítem activo = relleno `brand` con borde y sombra. Marca DocVault arriba con su cuadrito amarillo.
- **Panel lateral reducible (escritorio):** el botón «Reducir el menú» lo deja en una columna de iconos (4,5 rem) con `title` y `aria-label` en cada ítem; «Expandir el menú» lo abre. Se recuerda en este navegador (`docvault.sidebar.collapsed`); sin movimiento si el sistema pide menos animación. En móvil no existe (barra inferior).

### Controles
- Checkbox cuadrado de 20 px con borde `edge`; marcado = relleno `ok`. Switch con la misma lógica (encendido = `brand`). Radio circular.
- Toasts (`FlashMessage`): tarjeta **compacta** (no ocupa todo el ancho) `surface` con borde `edge` de 2 px, sombra dura e icono redondo (check sobre `ok` / alerta sobre `danger`), botón de cerrar y una barra fina que se vacía. **Se cierra sola a los 7 s**; con el ratón encima o el foco dentro se pausa. Abajo a la derecha en escritorio y, en móvil, justo encima de la barra de navegación; entra y sale con un desliz y fundido (sin animación si el sistema pide menos movimiento). Región `aria-live` siempre presente (éxito = `status`, error = `alert`).

### Medidor de almacenamiento (solo si se adopta el plan por espacio)
- Barra de 14 px con borde `edge` y relleno `brand`; texto "34,2 MB de 500 MB usados" y enlace "Gestionar plan".

### Pantallas de acceso (login, olvidé mi contraseña, nueva contraseña)
- Misma tarjeta (`border-2 border-edge`, sombra `xl`, logo y selector de idioma/tema). Enlace «¿Olvidaste tu contraseña?» bajo «Iniciar sesión» (zona táctil de 44 px en móvil).
- «Olvidé mi contraseña»: un campo con validación en línea; tras enviar, tarjeta de confirmación (check `ok`, «¿No lo ves? Revisa la carpeta de spam.») y botón «Volver a iniciar sesión». «Nueva contraseña»: dos campos con ojo y pista «Mínimo 8 caracteres»; si el enlace no vale, tarjeta con alerta y «Pedir un enlace nuevo».

### LanguageSwitcher y alternar tema
- Cuadritos ES / EN y tema con borde `edge` y sombra, en la barra superior, en el login y en Ajustes → Perfil. El idioma se guarda en el perfil (o en cookie sin sesión).

### Empty states
- Mensaje breve + CTA primario ("Aún no tienes documentos. Sube el primero."). Nunca pantallas vacías sin guía.

### Pantallas de error y estados del sistema
- 404 y 500: título grande, mensaje corto, botón primario "Volver a Documentos". Sesión expirada: aviso en el login con el mensaje traducido "Tu sesión expiró".

## 6. Modo oscuro
- **Activación:** el botón de la barra alterna entre Claro y Oscuro; en Ajustes → Perfil hay además **«Automático (sigue a tu dispositivo)»**, que borra la elección y vuelve a seguir al sistema. Por defecto, mientras no se haya elegido, se usa el tema del navegador (`prefers-color-scheme`) y se sigue si cambia. La elección se guarda en `localStorage` (y evita el parpadeo con un script en `index.html`) y, desde Ajustes, en el perfil (`User.dark_mode_preference`).
- **Principio:** escalones de tono; `canvas` (más oscuro) < `surface` < `raised`. Ningún fondo es negro puro ni ningún texto blanco puro (`#111213` y `#ECECEA`).
- **Énfasis invertido:** el borde grueso y la sombra dura pasan a `#ECECEA`; el amarillo `brand` se mantiene (con texto oscuro); el morado se aclara a `#A78BFA`.
- **Modal:** `raised` + borde `edge` + `scrim` negro al 60 % con desenfoque de 8 px.
- **Documentos y miniaturas:** las vistas previas de PDF e imágenes **no se invierten ni se tiñen**; se muestran tal cual dentro de su marco `thumb`.
- Todos los componentes usan tokens semánticos: no hay variantes `dark:` sueltas.
- **Prueba obligatoria:** cada pantalla en claro y oscuro, en español e inglés.

## 7. Patrones móviles nativos (Capacitor, más adelante)
- **Pull-to-refresh:** indicador circular en `pop`. **Swipe actions** con umbral estándar y confirmación al eliminar.
- **Safe areas:** `env(safe-area-inset-*)` aplicado **una sola vez** (hoy está duplicado en `html` y `body`).
- **Feedback táctil:** vibración ligera (Haptics) al confirmar eliminar o completar una subida; el "hundirse" del botón al pulsar se mantiene también en móvil.

## 8. Accesibilidad
- Contraste AA verificado (sección 2). Zona táctil mínima de 44 × 44 px; texto mínimo de 12 px.
- Foco de teclado siempre visible. El color nunca es el único portador de significado.
- Confirmaciones de eliminar siempre explícitas (los documentos son irremplazables).
- Respeta `prefers-reduced-motion`.
- **Ajustes → Apariencia** (solo en este navegador, `localStorage`): tema automático/claro/oscuro, tamaño de letra (`data-font` en `<html>`), alto contraste (`.hc`) y animaciones activadas/desactivadas (`.no-motion`); la entrada escalonada de tarjetas (`.dv-rise`) respeta ambas cosas y `prefers-reduced-motion`.
- **Componentes de interacción (2026-12-09):** menú «⋯» (`ActionMenu`, popover con teclado), aviso con «Deshacer», `EmptyState` ilustrado (documentos, notas, papelera, actividad), progreso de subida con % y Cancelar, «Cambios sin guardar», `DatePicker` propio, etiquetas con sugerencias y colores, validación en línea (`rules`/`hint` en `AppInput`; el error del servidor manda), visor con zoom/giro/miniaturas y transición de la miniatura al detalle.

## 9. Textos e internacionalización
- Todo texto visible es una cadena traducible (`gettext`, archivos `.po` por app); nunca fijo en el componente. En Vue se usa `$_("...")`.
- El español es ~20-30 % más largo que el inglés: no fijar anchos que trunquen botones, chips o pestañas.
- Fechas, números y tamaños de archivo se formatean según el idioma activo.
- Los nombres de las categorías base se traducen al mostrarse mientras no se renombren; los creados o renombrados por el usuario se muestran tal cual.

## 10. Lo que NO se toma de los conceptos originales
- Tailwind por CDN, fuentes de Google/Material Symbols por CDN, imágenes de ejemplo y textos fijos en inglés.
- Funciones y marcas inexistentes en el PRD: "Enclave", "Zero-Knowledge", "Air-Gapped", "Quantum Guard", sincronización por Wi-Fi, hashes visibles, etc.
- Etiquetas de 10 px en mayúsculas y el blanco sobre rosa (no cumplen contraste); gris `#8C9298` como texto.
- Rotaciones de stickers y bordes de 3-4 px en todo: en este híbrido el borde grueso es de 2 px y solo en lo interactivo.

### Formularios: campos que faltan y registro
- Al enviar un formulario con un campo obligatorio vacío (o que no cumple sus reglas) se muestra el aviso «Este campo es obligatorio.» bajo el campo, el campo **tiembla una vez** (`dv-shake`, 0,45 s; sin movimiento con «reducir animaciones») y el foco va al primero. Lo hace un único oyente global (`formGuard.ts`), así que vale en **todos** los formularios; todo `<form>` lleva `novalidate` (una prueba lo vigila; las búsquedas llevan `role="search"`).
- Los placeholders son ejemplos neutros, sin «Ej.», válidos en cualquier idioma y sin traducir: `Carla Gómez`, `carla@example.com`, `Blue#Vault47`.
- Inicio de sesión / registro: panel de marca fijo (amarillo / violeta) + tarjeta que gira lateralmente (`rotateY`, ≈0,95 s, sin giro con «reducir animaciones») con selector Entrar / Crear cuenta; el selector y el registro solo existen si el registro está abierto. Las contraseñas nuevas muestran una barra de 5 tramos y la lista de requisitos (8+, número, mayúscula, minúscula, especial).
