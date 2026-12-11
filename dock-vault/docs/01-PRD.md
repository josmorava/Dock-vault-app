# PRD — DocVault
Product Requirements Document

## 1. Resumen
DocVault es una aplicación personal para almacenar, organizar y consultar documentos importantes (cédula, pasaporte, permiso de trabajo, documentos médicos, títulos académicos, etc.) junto con notas asociadas. Complementa esto con un módulo simple de notas generales. Uso personal, sin dominio dedicado, pensado para escalar a un pequeño número de usuarios (familia).

## 2. Problema a resolver
Documentos importantes están dispersos entre email, WhatsApp, fotos del teléfono y carpetas locales, sin organización ni forma rápida de encontrarlos cuando se necesitan (trámites, citas médicas, renovaciones).

## 3. Alcance y usuarios
- **Alcance actual: personal.** Primero la app debe funcionar sin problemas para uso propio (y de un pequeño grupo, p. ej. familia). Cuando esté estable en local se evaluará convertirla en un producto comercial; por eso no se construye todavía registro público, planes ni cobro (ver `06-Futuras-Mejoras.md`).
- **Fase 1:** un solo usuario (el de pruebas, creado con `createsuperuser`), uso de prueba.
- **Fase 2:** multiusuario, cada cuenta ve únicamente sus propios documentos y notas (aislamiento total por usuario, sin compartición cross-usuario en esta fase).

## 4. Alcance funcional (Fase 1)

### 4.1 Autenticación y cuenta
- Login con email + contraseña.
- Expiración de sesión por inactividad (default 30 min; cada usuario lo cambia en Ajustes → Seguridad, entre 5 y 480 min) con el aviso «Tu sesión expiró» al volver a entrar.
- **Restablecer la contraseña por correo** (2026-12-09): «¿Olvidaste tu contraseña?» en el login envía un enlace de un solo uso que caduca en 15 min; la respuesta es la misma exista o no la cuenta y hay un límite de solicitudes por hora.
- Panel de ajustes:
  - Cambiar email.
  - Cambiar contraseña.
  - Crear nuevo usuario (admin puede invitar/crear cuentas).
  - Ver/editar perfil básico (nombre). El nombre se usa en los correos («Hola, Ana,»). **Es obligatorio** al crear una cuenta (Ajustes → Usuarios) y no se puede dejar vacío en el perfil.
  - Elegir el **tema** de la interfaz (**Automático, Claro u Oscuro**), también desde un botón en la barra superior que alterna entre claro y oscuro. «Automático» sigue al dispositivo.
  - **Apariencia** (pestaña propia, se guarda solo en el navegador): tamaño de letra (normal, grande, muy grande), alto contraste y animaciones activadas o desactivadas.
  - Elegir el **idioma de la interfaz** (Español / English). Se guarda en el perfil y se aplica en todas las pantallas, incluido el login (que también ofrece selector).

### 4.2 Módulo Documentos
- Subir documento (imagen JPG/PNG/HEIC, PDF, Word/Excel).
- Al subir: seleccionar **categoría** (de una lista predefinida, gestionable) y opcionalmente **tags** libres.
- Agregar una **nota** asociada al documento (texto libre, ej: "Título universitario 2016 - pendiente por firma 2026").
- **Fecha de vencimiento** opcional por documento (se muestra, avisa cuando está próxima o vencida y permite ordenar; los recordatorios automáticos quedan para después).
- **Favoritos:** marcar documentos con estrella y filtrarlos.
- Listado de documentos con:
  - Búsqueda por nombre/nota/tags (sin distinguir mayúsculas ni acentos).
  - Filtro por categoría, por tag, por favoritos y por "por vencer".
  - Orden (recientes, nombre, vencimiento) y vista cuadrícula/lista.
  - 15 documentos por carga con botón «Cargar más» (se evalúa en la ronda de mejoras).
- **Organizar:** categorías (8 predefinidas + las que cree el usuario) y etiquetas libres, con su pantalla de gestión.
- Ver documento (preview en el caso de imágenes/PDF).
- Descargar documento original.
- Actualizar: reemplazar archivo, editar categoría/tags/nota.
- Eliminar documento (con confirmación).

### 4.3 Módulo Notas
- CRUD simple de notas independientes (título + contenido + fecha).
- Notas por documento (ya cubiertas en 4.2) coexisten como funcionalidad separada del CRUD general de notas.

### 4.4 Categorías predefinidas (editable a futuro)
Se guardan con un código estable y su nombre fuente en inglés; el nombre mostrado sale del catálogo de traducciones (`.po`):

| Código | Inglés (msgid) | Español |
|---|---|---|
| `identity` | Identity | Identidad |
| `education` | Education | Educación |
| `health` | Health | Salud |
| `legal` | Legal | Legal |
| `finance` | Finance | Finanzas |
| `vehicles` | Vehicles | Vehículos |
| `housing` | Housing | Vivienda |
| `other` | Other | Otros |

**Decisión (2026-11-24):** los documentos se organizan con **categorías + etiquetas**. No hay carpetas ni subcarpetas en el MVP (queda como idea futura en `06-Futuras-Mejoras.md`).

### 4.5 Experiencia de uso (spec 04, 2026-12-09)
- **Selección y acciones:** selección múltiple en Documentos, Notas y Papelera (Mayús+clic elige un rango), menú «⋯» por tarjeta (abrir, favorito, editar, papelera) y aviso con **«Deshacer»** al mover a la papelera.
- **Carga y estados vacíos:** esqueletos al filtrar y cargar, estados vacíos ilustrados, progreso de subida con porcentaje y «Cancelar», aviso de «Cambios sin guardar» en los formularios.
- **Visor:** zoom (pellizco, rueda, doble toque), girar, miniaturas del frente y el reverso, y barra con descargar, compartir y cerrar.
- **Formularios:** calendario propio para fechas, etiquetas sugeridas con colores y validación en línea bajo cada campo.
- **Accesibilidad:** zonas táctiles de 44 px, foco visible, alto contraste, tamaño de letra y animaciones que se pueden apagar (además de «reducir movimiento» del sistema).

## 5. Requisitos no funcionales
- **Multi-idioma:** interfaz en español (por defecto) e inglés, mediante archivos de traducción `.po` de Django (`gettext`); añadir idiomas no requiere cambiar código. Ningún texto visible queda fijo en el código. Detalle en `02-TRD.md` §6.
- **Responsive** — mobile-first, ya que se usará empaquetado con Capacitor como app de teléfono (la compilación móvil se hará después de cerrar la arquitectura base).
- **Seguridad:** HTTPS obligatorio, expiración de sesión por inactividad. (2FA y cifrado en reposo quedan como mejoras futuras, ver `06-Futuras-Mejoras.md`).
- **Privacidad:** los archivos contienen datos de identidad — nunca se exponen vía URLs públicas no firmadas; todo acceso a archivos pasa por el backend autenticado (URLs firmadas de corta duración si se usa storage tipo S3).
- **Disponibilidad:** app de uso personal, no requiere SLA alto, pero sí backups periódicos de DB y archivos.

## 6. Fuera de alcance (Fase 1)
- Compartir documentos con terceros vía link.
- OCR / extracción automática de datos.
- Recordatorios de vencimiento.
- 2FA.
- Cifrado de archivos en reposo a nivel de aplicación.

## 7. Métricas de éxito (uso personal)
- Poder subir y encontrar cualquier documento en menos de 30 segundos desde el teléfono.
- Cero pérdida de datos (backups funcionando).
