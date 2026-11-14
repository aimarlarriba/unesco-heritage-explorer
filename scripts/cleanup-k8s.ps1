# ==============================================================================
# Script de Limpieza de Recursos en Kubernetes (PowerShell)
# Asignatura: Administración de Sistemas (UPV/EHU)
# ==============================================================================

Write-Host "==> Eliminando recursos de Kubernetes..." -ForegroundColor Yellow
kubectl delete -f k8s/advanced/ --ignore-not-found
kubectl delete -f k8s/deployments/ --ignore-not-found
kubectl delete -f k8s/services/ --ignore-not-found
kubectl delete -f k8s/storage/ --ignore-not-found
kubectl delete -f k8s/config/ --ignore-not-found

Write-Host "==> Limpieza finalizada con éxito." -ForegroundColor Green

