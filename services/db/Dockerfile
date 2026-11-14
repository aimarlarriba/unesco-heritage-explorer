# ==============================================================================
# Dockerfile - Servidor de Base de Datos PostgreSQL 16 (UNESCO)
# Asignatura: Administración de Sistemas (UPV/EHU)
# ==============================================================================

FROM postgres:16-alpine

LABEL maintainer="aimarlarriba"
LABEL description="PostgreSQL 16 con esquema DDL y dataset de sitios UNESCO pre-cargado"

# Copiar scripts de inicialización DDL y datos en el punto de entrada oficial de PostgreSQL
# Al iniciar con un volumen vacío, PostgreSQL ejecuta automáticamente todos los scripts .sql en orden alfabético
COPY ./init/01-create-tables.sql /docker-entrypoint-initdb.d/01-create-tables.sql
COPY ./init/02-populate-data.sql /docker-entrypoint-initdb.d/02-populate-data.sql

# Exponer puerto estándar de PostgreSQL
EXPOSE 5432

