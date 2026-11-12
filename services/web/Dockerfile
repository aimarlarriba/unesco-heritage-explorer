# ==============================================================================
# Dockerfile - Servicio Web (FastAPI + Leaflet Frontend)
# Asignatura: Administración de Sistemas (UPV/EHU)
# ==============================================================================

# Imagen base oficial de Python ligera
FROM python:3.12-slim

# Metadatos del contenedor
LABEL maintainer="Estudiante - Administracion de Sistemas"
LABEL description="Servicio Web para exploracion visual de sitios patrimonio de la UNESCO"

# Evitar que Python genere archivos .pyc y forzar salida sin buffer
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Directorio de trabajo en el contenedor
WORKDIR /app

# Instalar dependencias del sistema necesarias para psycopg2 si aplica
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copiar e instalar dependencias de Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar el código fuente de la aplicación
COPY . .

# Crear un usuario sin privilegios por seguridad (buena práctica evaluable)
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# Puerto expuesto por el servicio web
EXPOSE 8080

# Comprobación de salud interna del contenedor
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8080/health || exit 1

# Comando de arranque con uvicorn
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]
