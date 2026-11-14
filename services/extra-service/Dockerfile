# ==============================================================================
# Dockerfile - 3er Servicio Base: Worker Geoespacial de Itinerarios
# Asignatura: Administración de Sistemas (UPV/EHU)
# ==============================================================================

# Imagen base oficial de Python ligera
FROM python:3.12-slim

# Metadatos del contenedor
LABEL maintainer="Estudiante - Administracion de Sistemas"
LABEL description="Microservicio worker de calculo y optimizacion de rutas patrimonio UNESCO"

# Evitar que Python genere archivos .pyc y forzar salida sin buffer
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Directorio de trabajo
WORKDIR /app

# Copiar e instalar dependencias de Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar el código fuente del worker
COPY worker.py .

# Crear un usuario sin privilegios por seguridad (buena práctica evaluable)
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# Comando de arranque del worker en segundo plano
CMD ["python", "worker.py"]
