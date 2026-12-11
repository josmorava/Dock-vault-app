<div align="center">

# 🗄️ DocVault

**📂 Tus documentos importantes, siempre a la mano**

![Estado](https://img.shields.io/badge/estado-en%20desarrollo-orange?style=for-the-badge&logo=hammer&logoColor=white)
![Django](https://img.shields.io/badge/Django-092E20?style=for-the-badge&logo=django&logoColor=white)
![Vue](https://img.shields.io/badge/Vue_3-4FC08D?style=for-the-badge&logo=vuedotjs&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)

</div>

---

## 🚧 ¿Qué es?

> [!IMPORTANT]
> 🛠️ **DocVault está en desarrollo.** Las funciones y el diseño van a cambiar.

**DocVault** es una aplicación para **📥 guardar**, **🗂️ organizar** y **🔎 consultar** documentos importantes (🪪 cédula, 🛂 pasaporte, 📜 permisos, 🩺 documentos médicos…) con **📝 notas** asociadas. Está pensada para **💻 escritorio** y **📱 móvil**.

---

## 🧰 Requisitos

| | Herramienta | |
|---|---|---|
| 🌿 | [**Git**](https://git-scm.com/downloads) | Para bajar el código |
| 🐳 | [**Docker Desktop**](https://www.docker.com/products/docker-desktop) | Abierto y en marcha ✅ |

> [!TIP]
> ✨ No hace falta instalar Python, Node ni PostgreSQL: todo corre dentro de contenedores.

---

## 🚀 Cómo montarla

### 1️⃣ 📥 Clona el repositorio

```bash
git clone -b develop https://github.com/josmorava/Dock-vault-app.git
cd Dock-vault-app/dock-vault
```

### 2️⃣ 🔐 Crea tu archivo `.env`

Para usar `docker compose` necesitas un archivo llamado **`.env`** dentro de la carpeta `dock-vault/` (junto a `docker-compose.yml`). El repositorio **no lo incluye ni trae plantilla**: cada computadora tiene el suyo.

- **Si ya tienes el `.env` principal**, cópialo tal cual a `dock-vault/.env` y ya está.
- **Si empiezas de cero**, crea ese archivo y añade tus propios valores:

```ini
# Obligatorias para arrancar
DJANGO_SECRET_KEY=
DJANGO_ADMIN_URL_PATH=
DJANGO_SUPERUSER_EMAIL=
DJANGO_SUPERUSER_USERNAME=
DJANGO_SUPERUSER_PASSWORD=
```

Estas otras son opcionales (sin ellas la app funciona en local; cada grupo activa una función):

| Grupo | Variables |
|---|---|
| Archivos en Cloudflare R2 | `USE_S3_STORAGE`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_STORAGE_BUCKET_NAME`, `AWS_S3_ENDPOINT_URL` |
| Copias de seguridad | `BACKUP_BUCKET_NAME`, `BACKUP_ACCESS_KEY_ID`, `BACKUP_SECRET_ACCESS_KEY`, `BACKUP_RETENTION_DAYS` |
| Correo (restablecer contraseña) | `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `DEFAULT_FROM_EMAIL`, `SITE_URL` |
| Avisos push | `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`, `VAPID_SUBJECT` |
| Producción | `DEBUG`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `SECURE_SSL_REDIRECT`, `DATABASE_URL`, `SENTRY_DSN`, `ALLOW_ADMIN_PASSWORD_RESET` |

> [!TIP]
> 🕵️ `DJANGO_ADMIN_URL_PATH` es la **URL secreta del panel de administración**: una cadena hexadecimal que te inventas (`python -c "import secrets; print(secrets.token_hex(16))"`). El panel queda en `http://localhost:8010/<esa cadena>/` y `/admin/` da 404. En producción es obligatoria.

> [!WARNING]
> 🔒 El `.env` **no debe subirse al repositorio**. Aunque Git ya lo ignora, recuerda no incluirlo en tus commits ni pegar contraseñas reales en otros archivos, para no exponer información sensible.

### 3️⃣ 🐳 Levanta los contenedores

```bash
docker compose up --build -d
```

> ⏳ La primera vez tarda unos minutos.

### 4️⃣ 🗃️ Crea la base de datos y el usuario de pruebas

```bash
docker compose exec backend python manage.py migrate
docker compose exec backend python manage.py createsuperuser --noinput
```

### 5️⃣ 🎉 ¡Abre la app!

👉 **http://localhost:8010**

Entra con el email y la contraseña que pusiste en el `.env`.

> [!NOTE]
> 👥 **Más usuarios:** entra con ese usuario administrador y ve a **Ajustes → Usuarios** (email, nombre y una contraseña temporal). Cada usuario ve solo sus propios documentos.

---

## ⏹️ Para apagarla

```bash
docker compose down
```

<details>
<summary>🩺 <b>¿Algo no funciona?</b> (haz clic)</summary>

<br>

- 🔌 **Puerto ocupado:** cierra el programa que use el `8010`, el `5173` o el `5432`.
- 📄 **`env file .env not found`:** falta el paso 2️⃣.
- 🎨 **Página sin estilos:** mira `docker compose logs frontend` y abre `http://localhost:8010`.
- ⛔ **Login bloqueado:** `docker compose exec backend python manage.py axes_reset`.
- 🧱 **El frontend no arranca tras actualizar el código:** `docker compose up --build -d --renew-anon-volumes`.
- 🧹 **Empezar de cero:** `docker compose down -v` y repite desde el paso 3️⃣.

</details>

---

## 📚 Documentación

Requisitos, arquitectura y plan del proyecto: 👉 [`dock-vault/.docs/`](dock-vault/.docs/)

<div align="center">

🛠️ Hecho con ☕ y mucho 🐳

</div>
