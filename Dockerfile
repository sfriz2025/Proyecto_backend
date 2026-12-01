FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Instala las dependencias antes de copiar el código para reutilizar esa capa al reconstruir.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

# Aplica las migraciones antes de servir FastAPI en el puerto 8000.
CMD ["sh", "-c", "python -m alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]

# ----------------------------------------
# ANOTACIONES | para Cata
# ----------------------------------------
# Cata, acá se arma la imagen que ejecuta la API, con Python 3.12 y las dependencias de requirements.txt.
# => Cuando arranca el contenedor, Alembic actualiza el esquema.
# => Si la migración termina bien, Uvicorn inicia FastAPI y /docs queda disponible en el puerto 8000.
