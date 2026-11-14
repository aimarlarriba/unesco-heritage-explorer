#!/usr/bin/env bash
# ==============================================================================
# Script de Despliegue Automatizado en Kubernetes
# Asignatura: Administración de Sistemas (UPV/EHU)
# ==============================================================================

set -e

echo "==> [1/5] Aplicando ConfigMaps y Secrets..."
kubectl apply -f k8s/config/

echo "==> [2/5] Aplicando almacenamiento persistente (PV y PVC)..."
kubectl apply -f k8s/storage/

echo "==> [3/5] Creando servicios de red internos y externos..."
kubectl apply -f k8s/services/

echo "==> [4/5] Desplegando pods y controladores (Deployments)..."
kubectl apply -f k8s/deployments/

echo "==> [5/5] Aplicando funcionalidades avanzadas (HPA, Ingress, NetworkPolicy)..."
kubectl apply -f k8s/advanced/

echo ""
echo "===================================================================="
echo " Despliegue completado con éxito."
echo " Estado de los pods:"
kubectl get pods -l app.kubernetes.io/part-of=unesco-suite --show-labels || kubectl get pods
echo ""
echo " Estado de los servicios:"
kubectl get services
echo "===================================================================="

