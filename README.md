🌐 **Language / Idioma:** [English](README.md) • [Español](README.es.md)

# 🏛️ UNESCO Heritage Explorer & Geospatial Route Planner

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.12"/>
  <img src="https://img.shields.io/badge/FastAPI-0.110%2B-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI"/>
  <img src="https://img.shields.io/badge/PostgreSQL-16--Alpine-4169E1?style=for-the-badge&logo=postgresql&logoColor=white" alt="PostgreSQL 16"/>
  <img src="https://img.shields.io/badge/Docker%20Compose-v3.8-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker Compose"/>
  <img src="https://img.shields.io/badge/Kubernetes-Ready-326CE5?style=for-the-badge&logo=kubernetes&logoColor=white" alt="Kubernetes Ready"/>
  <img src="https://img.shields.io/badge/Leaflet-1.9.4-199900?style=for-the-badge&logo=leaflet&logoColor=white" alt="Leaflet Maps"/>
  <img src="https://img.shields.io/badge/UPV%2FEHU-Systems%20Administration-blue?style=for-the-badge" alt="UPV/EHU"/>
  <img src="https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge" alt="MIT License"/>
</p>

> **Distributed multicontainer georeferenced web platform and heuristic route optimization engine operating over the global UNESCO World Heritage catalog, orchestrated via Docker Compose and production-ready Kubernetes.**

---

## 📌 Executive Summary

**UNESCO Heritage Explorer** is a decoupled, cloud-native distributed application engineered for the interactive visualization, faceted query exploration, and heuristic itinerary planning across all **1,155 tangible sites** inscribed in the official UNESCO World Heritage list (official UNESCO World Heritage Centre data compiled on [Kaggle](https://www.kaggle.com/datasets/ramjasmaurya/unesco-heritage-sites2021) by Ramjas Maurya).

The platform is designed around **Clean Microservices Architecture**, strict **Separation of Concerns (SoC)**, and high-availability operational resilience:
* **Interactive Cartographic Frontend:** Responsive Single Page Application (SPA) driven by Leaflet.js with dynamic marker clustering, accent-insensitive and bilingual (English/Spanish) fuzzy search capabilities, and on-demand real-time multimedia enrichment fetched directly from the **Wikipedia** and **Wikimedia Commons** official APIs.
* **Asynchronous Routing Daemon (TSP Worker):** Dedicated background compute microservice that eliminates computational latency from the web thread. It executes spherical great-circle distance computations (**Haversine formula**), selects intermediate cultural landmarks via an attraction-to-detour ratio (*Tourism Score*), and approximates the optimal visiting sequence using the **Traveling Salesperson Problem (TSP)** heuristic.
* **Orchestration & Physical Persistence:** Full deployment parity across **Docker Compose** and **Kubernetes** clusters (tested on Minikube, K3s, and GKE), incorporating persistent volume claims, automated horizontal elasticity (**HPA**), pod-level ingress traffic filtering (**NetworkPolicy**), and reverse-proxy ingress routing (**Ingress**).

---

## 🏗️ System Architecture & Data Flow

```text
                 +---------------------------------------------+
                 |                 User Browser                |
                 +---------------------------------------------+
                                        │ (HTTP: 8080 / NodePort: 30080)
                                        ▼
                 +---------------------------------------------+
                 │      1. Web Service (FastAPI / Uvicorn)     │
                 │    - REST Endpoints (/api/sites, /stats...) │
                 │    - Leaflet.js SPA Frontend & Dashboard    │
                 │    - Unprivileged System User (UID 1000)    │
                 +---------------------------------------------+
                         │                             ▲
         (Enqueues route │                             │ (Reads calculated
          status=PENDING)│                             │  GeoJSON route)
                         ▼                             │
+---------------------------------------------------------------+
│           2. Relational Database Server (PostgreSQL 16)       │
│  - Schemas: heritage_sites, itineraries, site_images          │
│  - Persistence: Named volume db-data / Local PV-PVC storage   │
│  - Security: Localhost-bound exposure (127.0.0.1:5432)        │
+---------------------------------------------------------------+
                         ▲
                         │ (Transactional polling: PENDING jobs /
                         │  TSP calculation and update to COMPLETED)
                         ▼
+---------------------------------------------------------------+
│       3. Additional Service (Geospatial Python Worker)        │
│  - Haversine great-circle spherical distance metric           │
│  - Landmark selection heuristic based on UNESCO significance  │
│  - Heuristic Traveling Salesperson Problem (TSP) solver       │
│  - Structured GeoJSON payload written back to PostgreSQL      │
+---------------------------------------------------------------+
```

---

## 🛠️ Key Systems Engineering Highlights

### 1. 🔄 Microservices Decoupling & Asynchronous Task Processing
The architecture avoids HTTP thread blocking during compute-intensive cross-continental route generation. When a user requests an optimized itinerary, the FastAPI web layer validates parameters and enqueues an entry in PostgreSQL flagged as `PENDING`. The **Geospatial Worker** (`services/extra-service`) polls the queue transactionally, resolves candidate filtering and TSP ordering, and marks the task as `COMPLETED` alongside the calculated GeoJSON polyline. The client-side dashboard polls this state asynchronously and renders the sequential waypoints on the Leaflet map.

### 2. 💾 Persistent Storage & Automated Schema Initialization (DDL)
* **Docker Compose:** Relational data and dynamic routing histories reside within the named volume `db-data`, ensuring state survivability across container teardowns and restarts (`docker compose down`).
* **Kubernetes:** Implemented via a declarative `PersistentVolume` (2Gi, `Retain` reclaim policy) bound to a `PersistentVolumeClaim` (1Gi, `ReadWriteOnce`), mounted directly onto the PostgreSQL storage directory using the `Recreate` deployment strategy. The PV uses `hostPath.type: DirectoryOrCreate` to ensure seamless provisioning on any host node.
* **Declarative Dataset Seeding & Projected Volume:** In Kubernetes, to circumvent the strict 256 KiB annotation size limit (`kubectl.kubernetes.io/last-applied-configuration`), the 1,155-record catalog is partitioned into 6 modular ConfigMaps (`db-data-part1` through `db-data-part6`) injected alongside `db-init-scripts` via a single `projected` volume into `/docker-entrypoint-initdb.d/`, guaranteeing unattended data population.
* **Control-Plane Taint Tolerations:** All three deployment manifests declare explicit tolerations for `node-role.kubernetes.io/control-plane` and `master` (`NoSchedule`), enabling immediate out-of-the-box execution on single-node K3s and Minikube clusters.

### 3. 🛡️ Security by Design & Least Privilege Principle
* **Non-Root Container Hardening:** Both web and worker containers provision and switch to a dedicated system user `appuser` (UID 1000). This non-privileged execution model is enforced both at the Dockerfile layer and in the Kubernetes `securityContext` (`runAsNonRoot: true`, `runAsUser: 1000`).
* **Port Isolation:** In Docker Compose, the PostgreSQL host port maps strictly to `127.0.0.1:5432`, preventing unauthorized exposure across public external interfaces in remote evaluation virtual machines.
* **Kubernetes NetworkPolicy:** A dedicated declarative firewall rule (`k8s/advanced/network-policy.yaml`) blocks all inbound ingress traffic to port 5432 of the database pod unless originated by pods bearing the labels `app: unesco-web` or `app: unesco-worker`.
* **Zero-Leakage Secret Management:** Operational secrets and database credentials reside exclusively in `.env.example` templates and are deployed via Base64-encoded Kubernetes `Secret` resources, strictly ignored from Git tracking (`.gitignore`).

### 4. 📈 Advanced Orchestration & Self-Healing in Kubernetes
* **Horizontal Pod Autoscaler (HPA):** Dynamically scales the web frontend deployment between **2 and 5 replicas** based on real-time average CPU utilization ($\ge 75\%$).
* **Health Probes:** Synchronized `livenessProbe` and `readinessProbe` definitions (HTTP GET on `/health` for the web tier and `pg_isready` for PostgreSQL) ensure Zero-Downtime RollingUpdates and prevent traffic routing during cold initialization.
* **Ingress Controller:** Production-grade HTTP ingress rule mapping host-based virtual routing for domain `unesco.local`.

---

## 📁 Repository Structure

```text
.
├── .env.example                       # Environment variable template with secure defaults
├── .gitignore                         # Exclusions for secrets, build artifacts, and local docs
├── docker-compose.yml                 # Multicontainer orchestration with healthchecks & volumes
├── README.md                          # Primary technical documentation (English)
├── README.es.md                       # Spanish documentation (Documentación en español)
│
├── services/                          # Decoupled microservices with dedicated Dockerfiles
│   ├── web/                           # Web Tier (FastAPI + Leaflet SPA Frontend)
│   │   ├── Dockerfile                 # Slim Python image, unprivileged appuser, HEALTHCHECK
│   │   ├── requirements.txt           # Production dependencies (FastAPI, Uvicorn, psycopg2)
│   │   ├── main.py                    # REST API routes, Wikipedia integration, image cache
│   │   ├── db.py                      # Resilient DAL with connection retry logic
│   │   └── static/                    # Frontend assets (HTML5, responsive CSS, Leaflet JS)
│   ├── db/                            # Relational Database Tier (PostgreSQL 16)
│   │   ├── Dockerfile                 # Custom image based on postgres:16-alpine with seed data
│   │   └── init/                      # DDL schema scripts and 1,155-site UNESCO dataset
│   │       ├── 01-create-tables.sql
│   │       └── 02-populate-data.sql
│   └── extra-service/                 # 3rd Base Service: Geospatial TSP Route Worker
│       ├── Dockerfile                 # Dedicated lightweight worker image
│       ├── requirements.txt           # Database drivers (psycopg2-binary)
│       └── worker.py                  # Background daemon with Haversine, TSP, graceful shutdown
│
├── k8s/                               # Declarative Kubernetes Manifests
│   ├── config/                        # ConfigMaps and Base64-encoded Secrets
│   │   ├── configmap.yaml             # Centralized environment variables
│   │   ├── secret.yaml                # Base64-encoded credentials
│   │   ├── db-init-configmap.yaml     # Initial DDL schema (01-create-tables.sql)
│   │   └── db-data-configmap.yaml     # 1,155 UNESCO sites partitioned across 6 ConfigMaps
│   ├── storage/                       # Storage provisioning (PV DirectoryOrCreate and PVC 1Gi)
│   │   ├── persistent-volume.yaml
│   │   └── persistent-volume-claim.yaml
│   ├── deployments/                   # Deployments with control-plane tolerations (web, db, worker)
│   ├── services/                      # Services (db: ClusterIP, web: NodePort 30080, worker)
│   └── advanced/                      # Advanced primitives (HPA, Ingress, NetworkPolicy)
│
└── data/                              # Raw Kaggle UNESCO CSV and local development SQLite
    ├── whc-sites(tangibles)-2021.csv
    └── unesco_dev.db
```

---

## 🚀 Deployment with Docker Compose (Required)

### 1. Clone the repository and navigate into the project
```bash
git clone https://github.com/aimarlarriba/unesco-heritage-explorer.git
cd unesco-heritage-explorer
```

### 2. Configure environment variables
Create `.env` using the provided template (preconfigured with robust default credentials):
```bash
cp .env.example .env
```

### 3. Spin up all three microservices in detached mode
```bash
docker compose up -d
```
> *Note:* Docker Compose automatically builds local container layers or pulls cached images, binds the bridge network `app-network`, and provisions the persistent volume `db-data`.

### 4. Verify container health status
```bash
docker compose ps
```
All containers should display an `Up` status, with `unesco-db` and `unesco-web` reporting `healthy`.

### 5. Access the web application
Navigate in your browser to:
```text
http://localhost:8080
```

### 6. Graceful shutdown preserving data
To stop and remove containers while keeping the database volume and computed itineraries intact:
```bash
docker compose down
```

---

## ☸️ Deployment with Kubernetes (K3s, Minikube...)

The deployment is architected 100% declaratively and optimized for lightweight evaluation environments using **K3s** (CNCF-certified, < 512 MiB RAM footprint), guaranteeing complete portability with Minikube and managed cloud clusters (GKE).

### 1. Prepare the cluster (Reference environment: K3s)
If evaluating on a virtual machine or test node running K3s:
```bash
# 1. Verify the K3s systemd service is active
sudo systemctl status k3s

# 2. Confirm the node is operational and in Ready state
kubectl get nodes
```
*(Alternative for Minikube: `minikube start`)*

### 2. Apply manifests in hierarchical order
Thanks to declarative `control-plane` taint tolerations, `DirectoryOrCreate` volume provisioning, and projected ConfigMap data modularity, deployment is entirely unattended:
```bash
# 1. Environment configuration, variables, and base64 secrets
kubectl apply -f k8s/config/

# 2. Storage provisioning (PV DirectoryOrCreate and PVC 1Gi)
kubectl apply -f k8s/storage/

# 3. Internal ClusterIP and external NodePort services
kubectl apply -f k8s/services/

# 4. Microservice application deployments with tolerations and health probes
kubectl apply -f k8s/deployments/

# 5. Advanced primitives (HPA, Ingress, NetworkPolicy)
kubectl apply -f k8s/advanced/
```

### 3. Inspect Pods, Services, and Autoscaler status
```bash
kubectl get pods -o wide
kubectl get services
kubectl get hpa
```

### 4. Access the web frontend
* **Direct native K3s access via NodePort (30080):**
  ```text
  http://localhost:30080  (or http://<K3s-Node-IP>:30080)
  ```
* **Ingress virtual host access (`unesco.local`):**
  Add `127.0.0.1 unesco.local` to `/etc/hosts` and open:
  ```text
  http://unesco.local
  ```
* **If evaluating on Minikube:**
  ```bash
  minikube service web-service
  ```

### 5. Clean teardown of resources
```bash
kubectl delete -f k8s/advanced/ --ignore-not-found
kubectl delete -f k8s/services/ --ignore-not-found
kubectl delete -f k8s/deployments/ --ignore-not-found
kubectl delete -f k8s/config/ --ignore-not-found
kubectl delete -f k8s/storage/ --ignore-not-found
```

---

## 🐳 Published Docker Hub Images

Precompiled public container images for all three services are hosted on Docker Hub:

| Service | Docker Hub Repository | Architectural Role |
| :--- | :--- | :--- |
| **Web Service** | [`aimarlarriba/web-service`](https://hub.docker.com/r/aimarlarriba/web-service) | FastAPI backend, REST API, Leaflet.js interactive frontend |
| **Worker Service** | [`aimarlarriba/extra-service`](https://hub.docker.com/r/aimarlarriba/extra-service) | Background geospatial Haversine compute and TSP solver |
| **Database Service** | [`aimarlarriba/db-service`](https://hub.docker.com/r/aimarlarriba/db-service) | PostgreSQL 16 Alpine with DDL schema and 1,155 preloaded sites |

---

## 🌐 Core REST API Specification

Interactive Swagger UI documentation is available at `http://localhost:8080/docs`:

* `GET /health`: Comprehensive health check and database connectivity verification (consumed by Docker `HEALTHCHECK` and Kubernetes probes).
* `GET /api/sites`: Query the UNESCO catalog with multifaceted filtering by continent, category, country, inscription year, and diacritic-insensitive fuzzy search.
* `GET /api/sites/{id}`: Detailed cultural and geographical metadata for a specific heritage site.
* `GET /api/sites/{id}/images`: High-resolution photo gallery retrieved on-demand from Wikipedia/Wikimedia Commons with relational database caching.
* `GET /api/stats`: Aggregated global analytical statistics (total sites, endangered status, continental distributions).
* `POST /api/itineraries`: Enqueue an optimized cultural travel route between two sites for background processing.
* `GET /api/itineraries`: List computed itinerary history and execution states (`PENDING`, `PROCESSING`, `COMPLETED`).
* `GET /api/itineraries/{id}`: Retrieve completed route waypoints, intermediate stops, and GeoJSON trajectory metrics.
* `PUT /api/itineraries/{id}`: Modify route parameters and re-enqueue for automated background re-calculation.
* `DELETE /api/itineraries/{id}`: Permanently remove an itinerary record from PostgreSQL.

---

## 👥 Academic Context & Authorship

Developed for the **Systems Administration** (*Administración de Sistemas*) course at the **University of the Basque Country (UPV/EHU)**, Bilbao School of Engineering, Academic Year 2026 / 2027.

Designed, implemented, and maintained by **[Aimar Larriba](https://github.com/aimarlarriba)**.

---

## ⚖️ License

Distributed under the **MIT** License. See [LICENSE](LICENSE) for more details.
