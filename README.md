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

Cada computadora crea el suyo; **no se sube al repositorio**.

```bash
cp .env.example .env
```

Ábrelo y rellena, con tus propios valores:

```ini
DJANGO_SECRET_KEY=
DJANGO_ADMIN_URL_PATH=
DJANGO_SUPERUSER_EMAIL=
DJANGO_SUPERUSER_USERNAME=
DJANGO_SUPERUSER_PASSWORD=
```

> [!TIP]
> 🕵️ `DJANGO_ADMIN_URL_PATH` es la **URL secreta del panel de administración**: una cadena hexadecimal que te inventas (`python -c "import secrets; print(secrets.token_hex(16))"`). El panel queda en `http://localhost:8010/<esa cadena>/` y `/admin/` da 404. En producción es obligatoria.

> [!WARNING]
> 🔒 Nunca subas el `.env` ni pongas contraseñas reales en otros archivos del repositorio.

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
