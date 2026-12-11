FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

# libpq-dev/gcc: psycopg2 · libmagic1: validación de tipo real de archivos · gettext: traducciones (.po)
# fonts-dejavu-core: letra con tildes y ñ para las miniaturas de Word/Excel (la de Pillow solo trae ASCII)
# libreoffice-*-nogui: miniatura fiel de Word y Excel, también .doc/.xls (spec 02 R16; ~500 MB, aceptado).
# fonts-liberation2 / crosextra: letras con las mismas medidas que Arial, Times, Calibri y Cambria
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev gcc libmagic1 gettext fonts-dejavu-core \
    libreoffice-writer-nogui libreoffice-calc-nogui \
    fonts-liberation2 fonts-crosextra-carlito fonts-crosextra-caladea \
    && rm -rf /var/lib/apt/lists/*

# Cliente de PostgreSQL 16 (pg_dump / pg_restore) para las copias de seguridad: debe coincidir con la versión del
# servidor, y la de Debian es más vieja. Capa aparte para no rehacer la de LibreOffice.
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates gnupg lsb-release \
    && curl -fsSL https://www.postgresql.org/media/keys/ACCC4CF8.asc | gpg --dearmor -o /usr/share/keyrings/pgdg.gpg \
    && echo "deb [signed-by=/usr/share/keyrings/pgdg.gpg] http://apt.postgresql.org/pub/repos/apt $(lsb_release -cs)-pgdg main" > /etc/apt/sources.list.d/pgdg.list \
    && apt-get update && apt-get install -y --no-install-recommends postgresql-client-16 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8010

CMD ["python", "manage.py", "runserver", "0.0.0.0:8010"]
