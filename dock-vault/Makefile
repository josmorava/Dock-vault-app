# Atajos para el día a día (se ejecutan desde dock-vault/). `make help` lista los comandos.
COMPOSE = docker compose
BACK = $(COMPOSE) exec backend
FRONT = $(COMPOSE) exec frontend

.DEFAULT_GOAL := help
.PHONY: backup restore purge help up down build logs migrate superuser check test lint fmt translations messages reminders expiry-emails scheduler shell reset prod-check

help: ## Muestra esta ayuda
	@grep -E '^[a-z_-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  \033[1m%-14s\033[0m %s\n", $$1, $$2}'

up: ## Construye y levanta todo (app en http://localhost:8010)
	$(COMPOSE) up --build -d --renew-anon-volumes

down: ## Apaga los contenedores (conserva la base de datos)
	$(COMPOSE) down

build: ## Reconstruye las imágenes
	$(COMPOSE) build

logs: ## Ver los logs en vivo
	$(COMPOSE) logs -f

migrate: ## Aplica las migraciones
	$(BACK) python manage.py migrate

superuser: ## Crea el usuario de pruebas con las variables DJANGO_SUPERUSER_*
	$(BACK) python manage.py createsuperuser --noinput

check: ## Comprobaciones: Django, migraciones, tipos y lint
	$(BACK) python manage.py check
	$(BACK) python manage.py makemigrations --check --dry-run
	$(FRONT) npx vue-tsc --noEmit
	$(FRONT) npm run lint
	$(BACK) ruff check .

test: ## Pruebas del backend y del frontend
	$(BACK) pytest
	$(FRONT) npm test

lint: ## Revisa el código (ruff en el backend, ESLint en el frontend)
	$(BACK) ruff check .
	$(BACK) ruff format --check .
	$(FRONT) npm run lint

fmt: ## Formatea y corrige el código (ruff y ESLint --fix)
	$(BACK) ruff check --fix .
	$(BACK) ruff format .
	$(FRONT) npm run lint:fix

translations: ## Compila las traducciones y genera el catálogo JS
	$(BACK) python manage.py compilemessages -l es
	$(BACK) python manage.py generate_i18n_js static/js/translation

messages: ## Extrae los textos nuevos a los .po de cada app
	$(BACK) python manage.py extract_translations

expiry-emails: ## Envía el correo de vencimientos pendientes (en producción lo hace el planificador, a diario a las 08:00)
	$(BACK) python manage.py send_expiry_emails

reminders: ## Envía los avisos push pendientes (en producción lo hace un cron cada 15 min)
	$(BACK) python manage.py send_reminders

backup: ## Copia de seguridad de la base de datos (a R2 si hay BACKUP_BUCKET_NAME); con FILES=1 copia también los archivos
	$(BACK) python manage.py backup_db $(if $(FILES),--files,)

restore: ## Restaura la base desde la última copia (o SRC=clave/ruta). BORRA los datos actuales
	$(BACK) python manage.py restore_db $(or $(SRC),latest) --yes

purge: ## Vacía lo que lleva más de 30 días en la papelera y la actividad antigua (en producción, cron diario)
	$(BACK) python manage.py purge_trash

shell: ## Shell de Django
	$(BACK) python manage.py shell

reset: ## Borra TODO (incluida la base de datos) y vuelve a empezar
	$(COMPOSE) down -v

scheduler: ## Arranca el planificador de tareas (avisos cada 15 min, papelera 03:00, copia 03:30); una sola copia
	$(COMPOSE) --profile scheduler up -d scheduler

prod-check: ## Prueba local en modo producción (DEBUG=False) en http://localhost:8011; Ctrl+C para parar
	$(FRONT) npm run build
	$(COMPOSE) run --rm --no-deps -p 8011:8011 -e DEBUG=False -e SECURE_SSL_REDIRECT=False -e DJANGO_SECRET_KEY=$$(python3 -c "import secrets; print(secrets.token_urlsafe(48))") backend sh -c "python manage.py collectstatic --noinput && gunicorn config.wsgi:application -b 0.0.0.0:8011 --access-logfile -"
