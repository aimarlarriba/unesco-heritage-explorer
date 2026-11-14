#!/usr/bin/env bash
# ==============================================================================
# Script de Limpieza de Recursos en Kubernetes
# Asignatura: Administración de Sistemas (UPV/EHU)
# ==============================================================================

echo "==> Eliminando recursos de Kubernetes..."
kubectl delete -f k8s/advanced/ --ignore-not-found
kubectl delete -f k8s/deployments/ --ignore-not-found
kubectl delete -f k8s/services/ --ignore-not-found
kubectl delete -f k8s/storage/ --ignore-not-found
kubectl delete -f k8s/config/ --ignore-not-found

echo "==> Limpieza finalizada."

