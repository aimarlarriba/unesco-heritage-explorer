# ==============================================================================
# Script de Despliegue Automatizado en Kubernetes (PowerShell)
# Asignatura: Administración de Sistemas (UPV/EHU)
# ==============================================================================

$ErrorActionPreference = "Stop"

Write-Host "==> [1/5] Aplicando ConfigMaps y Secrets..." -ForegroundColor Cyan
kubectl apply -f k8s/config/

Write-Host "==> [2/5] Aplicando almacenamiento persistente (PV y PVC)..." -ForegroundColor Cyan
kubectl apply -f k8s/storage/

Write-Host "==> [3/5] Creando servicios de red internos y externos..." -ForegroundColor Cyan
kubectl apply -f k8s/services/

Write-Host "==> [4/5] Desplegando pods y controladores (Deployments)..." -ForegroundColor Cyan
kubectl apply -f k8s/deployments/

Write-Host "==> [5/5] Aplicando funcionalidades avanzadas (HPA, Ingress, NetworkPolicy)..." -ForegroundColor Cyan
kubectl apply -f k8s/advanced/

Write-Host "`n====================================================================" -ForegroundColor Green
Write-Host " Despliegue completado con éxito." -ForegroundColor Green
Write-Host " Estado de los pods:" -ForegroundColor Yellow
kubectl get pods
Write-Host "`n Estado de los servicios:" -ForegroundColor Yellow
kubectl get services
Write-Host "====================================================================" -ForegroundColor Green

