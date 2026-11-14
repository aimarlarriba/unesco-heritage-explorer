# ==============================================================================
# Script de Construcción y Subida a Docker Hub (PowerShell)
# Asignatura: Administración de Sistemas (UPV/EHU)
# ==============================================================================

param(
    [string]$Username = ""
)

$ErrorActionPreference = "Stop"

if (-not $Username) {
    if (Test-Path ".env") {
        Get-Content ".env" | ForEach-Object {
            if ($_ -match "^\s*DOCKERHUB_USERNAME\s*=\s*(.+)$") {
                $Username = $matches[1].Trim()
            }
        }
    }
}

if (-not $Username -or $Username -eq "tu_usuario_dockerhub") {
    $Username = "aimarlarriba"
}

Write-Host "====================================================================" -ForegroundColor Cyan
Write-Host " Subida de Imágenes a Docker Hub para el usuario: $Username" -ForegroundColor Cyan
Write-Host "====================================================================" -ForegroundColor Cyan

# 1. Login
Write-Host "==> Paso 1: Iniciar sesión en Docker Hub..." -ForegroundColor Yellow
docker login

# 2. Build
Write-Host "`n==> Paso 2: Construyendo imágenes Docker..." -ForegroundColor Yellow
docker build -t "$Username/web-service:latest" ./services/web
docker build -t "$Username/extra-service:latest" ./services/extra-service
docker build -t "$Username/db-service:latest" ./services/db

# 3. Push
Write-Host "`n==> Paso 3: Subiendo imágenes a repositorios públicos..." -ForegroundColor Yellow
docker push "$Username/web-service:latest"
docker push "$Username/extra-service:latest"
docker push "$Username/db-service:latest"

Write-Host "`n====================================================================" -ForegroundColor Green
Write-Host " ¡Imágenes subidas con éxito a Docker Hub!" -ForegroundColor Green
Write-Host " URLs públicas para la documentación / memoria:" -ForegroundColor White
Write-Host "   - Web Service:   https://hub.docker.com/r/$Username/web-service" -ForegroundColor White
Write-Host "   - Extra Service: https://hub.docker.com/r/$Username/extra-service" -ForegroundColor White
Write-Host "   - DB Service:    https://hub.docker.com/r/$Username/db-service" -ForegroundColor White
Write-Host "====================================================================" -ForegroundColor Green

