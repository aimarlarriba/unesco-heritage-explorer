🌐 **Language / Idioma:** [English](README.md) • [Español](README.es.md)

# unesco-heritage-explorer: Explorador del Patrimonio UNESCO y Planificador de Rutas

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110%2B-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16--Alpine-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Docker Compose](https://img.shields.io/badge/Docker%20Compose-Ready-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://docs.docker.com/compose/)
[![Kubernetes](https://img.shields.io/badge/Kubernetes-K3s%20%7C%20Minikube-326CE5?style=for-the-badge&logo=kubernetes&logoColor=white)](https://kubernetes.io/)
[![Leaflet](https://img.shields.io/badge/Leaflet-1.9.4-199900?style=for-the-badge&logo=leaflet&logoColor=white)](https://leafletjs.com/)
[![UPV/EHU](https://img.shields.io/badge/UPV%2FEHU-Administraci%C3%B3n%20de%20Sistemas-1e3a8a?style=for-the-badge)](https://www.ehu.eus/)
[![License: MIT](https://img.shields.io/badge/Licencia-MIT-yellow?style=for-the-badge)](LICENSE)

> **Proyecto de Administración de Sistemas / Orquestación de Contenedores (UPV/EHU)**  
> Plataforma web distribuida en tres microservicios con motor asíncrono de planificación de rutas (heurística voraz) sobre los **1.155 bienes tangibles del Patrimonio de la Humanidad (UNESCO)**, orquestada de forma equivalente en **Docker Compose** y **Kubernetes** (**HPA**, **Ingress**, **NetworkPolicy** y persistencia **PV/PVC**).

---

## 📋 Tabla de Contenidos
1. [Descripción General](#-descripción-general)
2. [Arquitectura del Sistema](#-arquitectura-del-sistema)
3. [Estructura del Proyecto](#-estructura-del-proyecto)
4. [Ingeniería de Sistemas y Detalles en Kubernetes](#-ingeniería-de-sistemas-y-detalles-en-kubernetes)
5. [Guía Rápida: Docker Compose](#-guía-rápida-docker-compose)
6. [Despliegue con Kubernetes (K3s / Minikube)](#-despliegue-con-kubernetes-k3s--minikube)
7. [Imágenes Oficiales en Docker Hub](#-imágenes-oficiales-en-docker-hub)
8. [Endpoints Principales de la API REST](#-endpoints-principales-de-la-api-rest)
9. [Contexto Académico y Autoría](#-contexto-académico-y-autoría)
10. [Licencia](#-licencia)

---

## 🔬 Descripción General

**UNESCO Heritage Explorer** permite explorar cartográficamente, filtrar y planificar itinerarios óptimos sobre los **1.155 sitios tangibles** declarados Patrimonio de la Humanidad hasta 2021 (recopilados a partir de datos abiertos oficiales del *UNESCO World Heritage Centre* en [Kaggle](https://www.kaggle.com/datasets/ramjasmaurya/unesco-heritage-sites2021) por Ramjas Maurya):

* **Frontend Cartográfico Interactivo (`services/web`):** Aplicación SPA con **FastAPI** y **Leaflet.js**, agrupación dinámica en clústeres, filtros jerárquicos por continente/país, filtro específico de sitios en peligro (`52` monumentos), buscador insensible a tildes y mayúsculas (admite algunos nombres de países en español) y galería multimedia en directo desde **Wikipedia** y **Wikimedia Commons** con caché en PostgreSQL.
* **Capa de Persistencia Relacional (`services/db`):** **PostgreSQL 16 (Alpine)** para almacenar el catálogo (`heritage_sites`), la cola de itinerarios (`itineraries`) y la caché de imágenes (`site_images`), con índices sobre `country`, `category`, `region`, `date_inscribed` y `danger`.
* **Worker Geoespacial Asíncrono (`services/extra-service`):** Servicio en segundo plano en Python que desacopla el cálculo pesado del servidor web. Sondea solicitudes `PENDING`, calcula distancias esféricas mediante la **fórmula de Haversine**, selecciona paradas intermedias relevantes (*Tourism Score*) y las ordena según su distancia al origen (heurística voraz, sin garantía de ruta óptima).
* **Orquestación Avanzada:** Paridad completa entre **Docker Compose** y **Kubernetes** (`K3s`, `Minikube`), con web y worker sin privilegios de root (`UID 1000`), sincronización de arranque mediante `initContainers`, autoescalado (**HPA**), **Ingress** y aislamiento por **NetworkPolicy**.

---

## 🏗️ Arquitectura del Sistema

```mermaid
flowchart LR
    U["Navegador del Usuario<br/>HTTP :8080 / NodePort :30080"] -->|"API REST + Frontend Leaflet"| W["1. Servicio Web<br/>FastAPI / Uvicorn (UID 1000)"]
    W -->|"Encolar ruta (PENDING)<br/>Leer GeoJSON / Caché Imágenes"| D[("2. PostgreSQL 16 Alpine<br/>Volumen db-data / PV-PVC")]
    K["3. Worker Geoespacial<br/>Daemon Python (UID 1000)"] -->|"Polling Transaccional<br/>PENDING -> COMPLETED"| D
    K -.->|"Haversine + Tourism Score<br/>+ Heurística voraz"| K
    W -.->|"Multimedia en Vivo"| M["API Wikipedia &<br/>Wikimedia Commons"]
```

---

## 📁 Estructura del Proyecto

```text
unesco-heritage-explorer/
│
├── .env.example                       # Plantilla de variables de entorno con valores seguros
├── .gitignore                         # Exclusión de secretos, artefactos locales y memoria
├── docker-compose.yml                 # Orquestación multicontenedor con healthchecks y volumen
├── LICENSE                            # Licencia MIT
├── README.md                          # Documentación principal en inglés
├── README.es.md                       # Documentación en español
│
├── data/
│   └── whc-sites(tangibles)-2021.csv  # Dataset original de Kaggle (1.155 sitios UNESCO)
│
├── services/                          # Microservicios desacoplados con Dockerfile propio
│   ├── web/                           # Servicio Web (FastAPI + Frontend Leaflet SPA)
│   │   ├── Dockerfile                 # python:3.12-slim, usuario appuser, HEALTHCHECK con curl
│   │   ├── requirements.txt           # FastAPI, Uvicorn, psycopg2-binary, Pydantic
│   │   ├── main.py                    # Endpoints REST, sondas /live y /health, Wikipedia
│   │   ├── db.py                      # Capa DAL con reintentos y timeouts configurables
│   │   └── static/                    # Recursos SPA (index.html, css/, js/)
│   ├── db/                            # Base de Datos Relacional (PostgreSQL 16)
│   │   ├── Dockerfile                 # postgres:16-alpine con scripts de carga incluidos
│   │   └── init/                      # Esquema DDL, operadores boolean/int y 1.155 registros
│   │       ├── 01-create-tables.sql
│   │       └── 02-populate-data.sql
│   └── extra-service/                 # 3er Servicio: Worker Geoespacial
│       ├── Dockerfile                 # Imagen ligera python:3.12-slim (appuser UID 1000)
│       ├── requirements.txt           # psycopg2-binary
│       └── worker.py                  # Daemon Haversine + heurística voraz con apagado ordenado
│
└── k8s/                               # Manifiestos declarativos de Kubernetes
    ├── config/
    │   ├── configmap.yaml             # Variables de entorno operativas (unesco-config)
    │   ├── secret.yaml                # Credenciales en Base64 (unesco-secret)
    │   ├── db-init-configmap.yaml     # Esquema DDL inicial (db-init-scripts)
    │   └── db-data-configmap.yaml     # 1.155 sitios UNESCO particionados en 6 ConfigMaps
    ├── storage/
    │   ├── persistent-volume.yaml     # PV hostPath 2Gi Retain (type: DirectoryOrCreate)
    │   └── persistent-volume-claim.yaml # PVC 1Gi ReadWriteOnce enlazado a unesco-db-pv
    ├── deployments/
    │   ├── db-deployment.yaml         # PostgreSQL Recreate + volumen proyectado + tolerancias
    │   ├── web-deployment.yaml        # 2 réplicas, initContainer wait-for-db, sondas, UID 1000
    │   └── worker-deployment.yaml     # Worker en segundo plano, wait-for-db, UID 1000
    ├── services/
    │   ├── db-service.yaml            # ClusterIP interno :5432
    │   ├── web-service.yaml           # NodePort externo :30080 -> :8080
    │   └── worker-service.yaml        # ClusterIP interno :5000
    └── advanced/
        ├── hpa.yaml                   # HorizontalPodAutoscaler (2–5 réplicas al 75% CPU)
        ├── ingress.yaml               # Enrutamiento HTTP para host virtual unesco.local
        └── network-policy.yaml        # Acceso al puerto 5432 restringido a web y worker
```

---

## 🛠️ Ingeniería de Sistemas y Detalles en Kubernetes

### 1. 💾 Almacenamiento Persistente y Carga Declarativa de Datos
* **Docker Compose:** Los monumentos y el historial de rutas persisten en el volumen nominal `db-data`, manteniéndose intactos tras ejecutar `docker compose down`.
* **Almacenamiento en Kubernetes:** Un `PersistentVolume` (`2Gi`, política `Retain`, `hostPath.type: DirectoryOrCreate`) se enlaza con `unesco-db-pvc` (`1Gi`, `ReadWriteOnce`) y se monta en PostgreSQL con estrategia `Recreate`.
* **Particionado de ConfigMaps y Volumen Proyectado:** Como `02-populate-data.sql` supera el límite de anotaciones de `kubectl apply` (`262.144` bytes), los 1.155 registros se dividen en 6 ConfigMaps modulares (`db-data-part1`..`db-data-part6`) y se montan junto con `db-init-scripts` en `/docker-entrypoint-initdb.d/` mediante un único volumen `projected`.

### 2. 🔄 Sincronización de Arranque y Sondas sin Bloqueos
* **Init-Container `wait-for-db`:** Tanto `web-deployment` como `worker-deployment` ejecutan un `initContainer` (`postgres:16-alpine`) que comprueba `pg_isready` contra `db-service:5432` antes de iniciar los contenedores principales.
* **Sondas Desacopladas:** En el servicio web, `startupProbe` (`failureThreshold: 12`) y `livenessProbe` consultan `GET /` para verificar que Uvicorn responde sin reiniciar el pod por latencias puntuales de BD, mientras que `readinessProbe` valida `GET /health` (conectividad real a PostgreSQL) antes de enviar tráfico desde el `Service`.

### 3. 🛡️ Seguridad por Diseño y Menor Privilegio
* **Contenedores sin `root`:** Los servicios web y worker se ejecutan bajo el usuario `appuser` (`UID 1000`), reforzado tanto en los Dockerfiles como en el `securityContext` de Kubernetes (`runAsNonRoot: true`, `runAsUser: 1000`, `fsGroup: 1000`).
* **Aislamiento de Red:** Compose expone PostgreSQL únicamente en `127.0.0.1:5432`. En Kubernetes, `db-network-policy` bloquea todo el tráfico entrante al puerto `5432` que no provenga de pods con etiqueta `app: unesco-web` o `app: unesco-worker`.
* **Gestión de Secretos:** El archivo `.env` queda excluido por `.gitignore`. `.env.example` y `secret.yaml` contienen credenciales de ejemplo (Base64 no es cifrado): cámbialas en un entorno real.

### 4. 📈 Portabilidad Mononodo y Elasticidad
* **Tolerancias de `control-plane`:** Todos los Deployments incluyen tolerancias para `node-role.kubernetes.io/control-plane` y `master` (`NoSchedule`), arrancando directamente en clústeres K3s o Minikube sin tener que des-taintear nodos manualmente.
* **Autoescalado e Ingress:** `web-hpa` escala `web-deployment` de **2 a 5 réplicas** si la CPU media supera el `75%`, junto con `unesco-ingress` para `unesco.local`.

---

## 🚀 Guía Rápida: Docker Compose

1. **Clonar el repositorio y configurar el entorno:**
   ```bash
   git clone https://github.com/aimarlarriba/unesco-heritage-explorer.git
   cd unesco-heritage-explorer
   cp .env.example .env
   ```

2. **Levantar los tres microservicios en segundo plano:**
   ```bash
   docker compose up -d --build
   ```

3. **Comprobar estado y abrir la aplicación:**
   ```bash
   docker compose ps
   # Abrir en el navegador: http://localhost:8080
   ```

4. **Apagado ordenado manteniendo la persistencia:**
   ```bash
   docker compose down
   ```

---

## ☸️ Despliegue con Kubernetes (K3s / Minikube)

El despliegue es 100 % declarativo y está pensado para **K3s** y adaptable a **Minikube**.

1. **Comprobar que el clúster está listo (K3s):**
   ```bash
   sudo systemctl status k3s
   kubectl get nodes
   ```
   *En Minikube:* ejecuta `minikube start --cni=calico` (necesario para la NetworkPolicy), `minikube addons enable ingress` y `minikube addons enable metrics-server`, y cambia `ingressClassName` a `nginx` en `k8s/advanced/ingress.yaml`.

2. **Aplicar los manifiestos en orden de dependencias:**
   ```bash
   kubectl apply -f k8s/config/
   kubectl apply -f k8s/storage/
   kubectl apply -f k8s/services/
   kubectl apply -f k8s/deployments/
   kubectl apply -f k8s/advanced/
   ```

3. **Verificar pods, servicios y autoescalado:**
   ```bash
   kubectl get pods -o wide
   kubectl get services
   kubectl get hpa
   ```

4. **Acceder a la interfaz web:**
   * **NodePort en K3s (`30080`):** `http://localhost:30080` (o `http://<IP-Nodo>:30080`)
   * **Ingress (`unesco.local`):** añadir `127.0.0.1 unesco.local` en `/etc/hosts` (en Minikube, la IP que devuelve `minikube ip`) y abrir `http://unesco.local`
   * **En Minikube:** `minikube service web-service`

5. **Limpieza de recursos** (el PV es `Retain`: los datos siguen en `/data/unesco-db` del nodo):
   ```bash
   kubectl delete -f k8s/advanced/ --ignore-not-found
   kubectl delete -f k8s/deployments/ --ignore-not-found
   kubectl delete -f k8s/services/ --ignore-not-found
   kubectl delete -f k8s/storage/ --ignore-not-found
   kubectl delete -f k8s/config/ --ignore-not-found
   ```

---

## 🐳 Imágenes Oficiales en Docker Hub

| Servicio | Repositorio en Docker Hub | Rol Arquitectónico |
| :--- | :--- | :--- |
| **Servicio Web** | [`aimarlarriba/web-service`](https://hub.docker.com/r/aimarlarriba/web-service) | Backend REST en FastAPI y Frontend Leaflet.js (`UID 1000`) |
| **Servicio Worker** | [`aimarlarriba/extra-service`](https://hub.docker.com/r/aimarlarriba/extra-service) | Motor asíncrono Haversine y planificación voraz de rutas (`UID 1000`) |
| **Base de Datos** | [`aimarlarriba/db-service`](https://hub.docker.com/r/aimarlarriba/db-service) | PostgreSQL 16 Alpine con esquema DDL y 1.155 sitios precargados |

---

## 🌐 Endpoints Principales de la API REST

La documentación interactiva Swagger está disponible en `http://localhost:8080/docs`:

| Método y Ruta | Descripción |
| :--- | :--- |
| `GET /live` | Comprobación ligera de vida del proceso FastAPI (sin dependencias externas) |
| `GET /health` | Estado completo y verificación de conectividad con PostgreSQL (`readinessProbe` / `HEALTHCHECK`) |
| `GET /api/sites` | Consulta filtrada por continente, categoría, país, año, estado de peligro o texto |
| `GET /api/sites/{id}` | Ficha detallada cultural, temporal y geográfica de un monumento |
| `GET /api/sites/{id}/images` | Galería fotográfica en directo de Wikipedia y Wikimedia Commons con caché en BD |
| `GET /api/countries` | Lista de países para los filtros |
| `GET /api/regions` | Lista de regiones para los filtros |
| `GET /api/stats` | Estadísticas agregadas del catálogo (totales, monumentos en peligro, distribución regional) |
| `POST /api/itineraries` | Encola una nueva solicitud de ruta (`PENDING`) para el worker en segundo plano |
| `GET /api/itineraries` | Lista el historial de itinerarios y sus estados (`PENDING`, `PROCESSING`, `COMPLETED`, `FAILED`) |
| `GET /api/itineraries/{id}` | Retorna paradas optimizadas, distancia kilométrica y trazado GeoJSON |
| `PUT /api/itineraries/{id}` | Modifica parámetros de una ruta y la reencola para recálculo automático |
| `DELETE /api/itineraries/{id}` | Elimina permanentemente un itinerario de PostgreSQL |

---

## 👥 Contexto Académico y Autoría

Desarrollado para la asignatura de **Administración de Sistemas** en la **Universidad del País Vasco (UPV/EHU)**, Escuela de Ingeniería de Bilbao, Curso Académico 2026 / 2027.

Diseñado, implementado y mantenido por **[Aimar Larriba](https://github.com/aimarlarriba)**.

---

## ⚖️ Licencia

Distribuido bajo la Licencia **MIT**. Consulta el archivo [LICENSE](LICENSE) para más información.