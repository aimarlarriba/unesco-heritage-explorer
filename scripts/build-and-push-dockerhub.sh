#!/usr/bin/env bash
# ==============================================================================
# Script de Construcción y Subida a Docker Hub (Bash)
# Asignatura: Administración de Sistemas (UPV/EHU)
# ==============================================================================

set -e

# Cargar usuario de .env o usar el primer argumento, o fallback a 'aimarlarriba'
if [ -f .env ]; then
  export $(grep -v '^#' .env | xargs)
fi

USERNAME="${1:-${DOCKERHUB_USERNAME:-aimarlarriba}}"

echo "===================================================================="
echo " Subida de Imágenes a Docker Hub para el usuario: $USERNAME"
echo "===================================================================="

# 1. Inicio de sesión
echo "==> Paso 1: Verificando inicio de sesión en Docker Hub..."
docker login

# 2. Construcción de imágenes
echo "==> Paso 2: Construyendo imágenes Docker..."
docker build -t "$USERNAME/web-service:latest" ./services/web
docker build -t "$USERNAME/extra-service:latest" ./services/extra-service
docker build -t "$USERNAME/db-service:latest" ./services/db

# 3. Subida a Docker Hub
echo "==> Paso 3: Subiendo imágenes a repositorios públicos..."
docker push "$USERNAME/web-service:latest"
docker push "$USERNAME/extra-service:latest"
docker push "$USERNAME/db-service:latest"

echo ""
echo "===================================================================="
echo " ¡Imágenes subidas con éxito a Docker Hub!"
echo " URLs públicas para la documentación / memoria:"
echo "   - Web Service:   https://hub.docker.com/r/$USERNAME/web-service"
echo "   - Extra Service: https://hub.docker.com/r/$USERNAME/extra-service"
echo "   - DB Service:    https://hub.docker.com/r/$USERNAME/db-service"
echo "===================================================================="

