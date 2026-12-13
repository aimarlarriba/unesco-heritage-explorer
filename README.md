🌐 **Language / Idioma:** [English](README.md) • [Español](README.es.md)

# unesco-heritage-explorer: Distributed UNESCO World Heritage Explorer & Route Planner

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110%2B-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16--Alpine-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Docker Compose](https://img.shields.io/badge/Docker%20Compose-Ready-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://docs.docker.com/compose/)
[![Kubernetes](https://img.shields.io/badge/Kubernetes-K3s%20%7C%20Minikube-326CE5?style=for-the-badge&logo=kubernetes&logoColor=white)](https://kubernetes.io/)
[![Leaflet](https://img.shields.io/badge/Leaflet-1.9.4-199900?style=for-the-badge&logo=leaflet&logoColor=white)](https://leafletjs.com/)
[![UPV/EHU](https://img.shields.io/badge/UPV%2FEHU-Systems%20Administration-1e3a8a?style=for-the-badge)](https://www.ehu.eus/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)](LICENSE)

> **Systems Administration / Container Orchestration Project (UPV/EHU)**  
> Decoupled three-tier georeferenced web platform and asynchronous greedy-heuristic route planning worker operating over the official **1,155-site UNESCO World Heritage** tangible catalog, orchestrated with full parity across **Docker Compose** and **Kubernetes** (**HPA**, **Ingress**, **NetworkPolicy**, persistent **PV/PVC**).

---

## 📋 Table of Contents
1. [Overview](#-overview)
2. [System Architecture](#-system-architecture)
3. [Project Structure](#-project-structure)
4. [Engineering & Kubernetes Highlights](#-engineering--kubernetes-highlights)
5. [Quickstart: Docker Compose](#-quickstart-docker-compose)
6. [Deployment with Kubernetes (K3s / Minikube)](#-deployment-with-kubernetes-k3s--minikube)
7. [Published Docker Hub Images](#-published-docker-hub-images)
8. [Core REST API Specification](#-core-rest-api-specification)
9. [Academic Context & Authorship](#-academic-context--authorship)
10. [License](#-license)

---

## 🔬 Overview

**UNESCO Heritage Explorer** provides interactive cartographic exploration, faceted search, and heuristic multi-stop travel planning across all **1,155 tangible cultural and natural sites** inscribed up to 2021 (compiled from official UNESCO World Heritage Centre open data on [Kaggle](https://www.kaggle.com/datasets/ramjasmaurya/unesco-heritage-sites2021) by Ramjas Maurya):

* **Interactive Cartographic Frontend (`services/web`):** Responsive Single Page Application (SPA) built with **FastAPI** and **Leaflet.js**, featuring dynamic marker clustering, hierarchical continent/country filters, endangered-site filtering (`52` sites), accent-insensitive search (some country names also accepted in Spanish), and on-demand photo galleries fetched from **Wikipedia** and **Wikimedia Commons** with PostgreSQL caching.
* **Relational Persistence Tier (`services/db`):** **PostgreSQL 16 (Alpine)** storing site metadata (`heritage_sites`), asynchronous route jobs (`itineraries`), and cached galleries (`site_images`), indexed across `country`, `category`, `region`, `date_inscribed`, and `danger`.
* **Asynchronous Geospatial Worker (`services/extra-service`):** Background Python daemon that decouples heavy combinatorial computation from HTTP threads. It polls `PENDING` route requests, computes spherical great-circle distances (**Haversine formula**), selects high-value intermediate stops (*Tourism Score*), and orders them by distance from the origin (greedy heuristic, no optimality guarantee).
* **Production-Grade Orchestration:** Full deployment parity between **Docker Compose** and **Kubernetes** (`K3s`, `Minikube`), running web and worker as non-root (`UID 1000`), init-container DB readiness synchronization, automated horizontal scaling (**HPA**), **Ingress** routing, and pod-level firewalling (**NetworkPolicy**).

---

## 🏗️ System Architecture

```mermaid
flowchart LR
    U["User Browser<br/>HTTP :8080 / NodePort :30080"] -->|"REST API + Leaflet SPA"| W["1. Web Service<br/>FastAPI / Uvicorn (UID 1000)"]
    W -->|"Enqueue route (PENDING)<br/>Read GeoJSON / Cached Images"| D[("2. PostgreSQL 16 Alpine<br/>db-data / PV-PVC Storage")]
    K["3. Geospatial Worker<br/>Python Daemon (UID 1000)"] -->|"Transactional Polling<br/>PENDING -> COMPLETED"| D
    K -.->|"Haversine + Tourism Score<br/>+ Greedy Heuristic"| K
    W -.->|"On-Demand Media"| M["Wikipedia &<br/>Wikimedia Commons API"]
```

---

## 📁 Project Structure

```text
unesco-heritage-explorer/
│
├── .env.example                       # Environment variable template with safe defaults
├── .gitignore                         # Exclusions for secrets, local artifacts, and docs
├── docker-compose.yml                 # Multicontainer orchestration with healthchecks & volumes
├── LICENSE                            # MIT License
├── README.md                          # Primary technical documentation (English)
├── README.es.md                       # Spanish documentation (Documentación en español)
│
├── data/
│   └── whc-sites(tangibles)-2021.csv  # Raw Kaggle UNESCO World Heritage catalog (1,155 sites)
│
├── services/                          # Decoupled microservices with dedicated Dockerfiles
│   ├── web/                           # Web Tier (FastAPI + Leaflet SPA Frontend)
│   │   ├── Dockerfile                 # python:3.12-slim, unprivileged appuser, curl HEALTHCHECK
│   │   ├── requirements.txt           # FastAPI, Uvicorn, psycopg2-binary, Pydantic
│   │   ├── main.py                    # REST API routes, health probes, Wikipedia enrichment
│   │   ├── db.py                      # Resilient DAL with configurable retries & timeouts
│   │   └── static/                    # SPA assets (index.html, css/, js/)
│   ├── db/                            # Relational Database Tier (PostgreSQL 16)
│   │   ├── Dockerfile                 # postgres:16-alpine with preloaded seed scripts
│   │   └── init/                      # DDL schema, custom boolean/int operators & 1,155 rows
│   │       ├── 01-create-tables.sql
│   │       └── 02-populate-data.sql
│   └── extra-service/                 # 3rd Base Service: Geospatial Route Worker
│       ├── Dockerfile                 # Lightweight python:3.12-slim worker (appuser UID 1000)
│       ├── requirements.txt           # psycopg2-binary
│       └── worker.py                  # Haversine + greedy heuristic polling daemon with graceful shutdown
│
└── k8s/                               # Declarative Kubernetes Manifests
    ├── config/
    │   ├── configmap.yaml             # Non-sensitive runtime configuration (unesco-config)
    │   ├── secret.yaml                # Base64-encoded DB credentials (unesco-secret)
    │   ├── db-init-configmap.yaml     # Initial DDL schema (db-init-scripts)
    │   └── db-data-configmap.yaml     # 1,155 UNESCO sites partitioned across 6 ConfigMaps
    ├── storage/
    │   ├── persistent-volume.yaml     # 2Gi Retain hostPath PV (type: DirectoryOrCreate)
    │   └── persistent-volume-claim.yaml # 1Gi ReadWriteOnce PVC bound to unesco-db-pv
    ├── deployments/
    │   ├── db-deployment.yaml         # Recreate PostgreSQL + projected init volume + tolerations
    │   ├── web-deployment.yaml        # 2 replicas, wait-for-db initContainer, probes, UID 1000
    │   └── worker-deployment.yaml     # Background worker, wait-for-db initContainer, UID 1000
    ├── services/
    │   ├── db-service.yaml            # Internal ClusterIP :5432
    │   ├── web-service.yaml           # External NodePort :30080 -> :8080
    │   └── worker-service.yaml        # Internal ClusterIP :5000
    └── advanced/
        ├── hpa.yaml                   # HorizontalPodAutoscaler (2–5 replicas @ 75% CPU)
        ├── ingress.yaml               # Virtual host HTTP routing (unesco.local)
        └── network-policy.yaml        # DB ingress restricted to unesco-web & unesco-worker
```

---

## 🛠️ Engineering & Kubernetes Highlights

### 1. 💾 Persistent Storage & Declarative Seed Partitioning
* **Docker Compose:** Relational state and computed itineraries persist inside the named volume `db-data`, surviving `docker compose down` teardowns.
* **Kubernetes Storage:** A declarative `PersistentVolume` (`2Gi`, `Retain`, `hostPath.type: DirectoryOrCreate`) binds to `unesco-db-pvc` (`1Gi`, `ReadWriteOnce`) and mounts under PostgreSQL's `Recreate` deployment strategy.
* **256 KiB Annotation Bypass via Projected Volume:** Because the full `02-populate-data.sql` seed exceeds Kubernetes' `kubectl apply` annotation limit (`262,144` bytes), the 1,155 rows are partitioned across 6 ConfigMaps (`db-data-part1`..`db-data-part6`) and merged with `db-init-scripts` into `/docker-entrypoint-initdb.d/` using a single `projected` volume.

### 2. 🔄 Startup Synchronization & Non-Blocking Health Probes
* **Init-Container DB Readiness:** Both `web-deployment` and `worker-deployment` run a `wait-for-db` `initContainer` (`postgres:16-alpine`) executing `pg_isready` against `db-service:5432` before starting application containers.
* **Decoupled Probes:** On the web tier, `startupProbe` (`failureThreshold: 12`) and `livenessProbe` query `GET /` to verify Uvicorn responsiveness without risking false-positive restarts on transient DB latency, while `readinessProbe` checks `GET /health` (full PostgreSQL connectivity) before routing Service traffic.

### 3. 🛡️ Security by Design & Least Privilege
* **Non-Root Execution:** Web and worker containers run as unprivileged `appuser` (`UID 1000`), enforced both in their Dockerfiles and via Kubernetes `securityContext` (`runAsNonRoot: true`, `runAsUser: 1000`, `fsGroup: 1000`).
* **Network & Port Isolation:** Compose binds PostgreSQL exclusively to `127.0.0.1:5432`. In Kubernetes, `db-network-policy` blocks all ingress to port `5432` except traffic from pods labeled `app: unesco-web` or `app: unesco-worker`.
* **Credential Hygiene:** `.gitignore` excludes `.env`. `.env.example` and `secret.yaml` hold sample credentials (Base64 is not encryption): change them for any real environment.

### 4. 📈 Single-Node Portability & Elasticity
* **Control-Plane Tolerations:** All deployments include tolerations for `node-role.kubernetes.io/control-plane` and `master` (`NoSchedule`), running out-of-the-box on single-node K3s and Minikube clusters without manual `kubectl taint` commands.
* **Autoscaling & Ingress:** `web-hpa` scales `web-deployment` between **2 and 5 replicas** when average CPU utilization exceeds `75%`, paired with `unesco-ingress` for `unesco.local`.

---

## 🚀 Quickstart: Docker Compose

1. **Clone the repository and configure environment variables:**
   ```bash
   git clone https://github.com/aimarlarriba/unesco-heritage-explorer.git
   cd unesco-heritage-explorer
   cp .env.example .env
   ```

2. **Launch all three microservices in detached mode:**
   ```bash
   docker compose up -d --build
   ```

3. **Verify container health and open the web interface:**
   ```bash
   docker compose ps
   # Access in browser: http://localhost:8080
   ```

4. **Stop containers while preserving database persistence:**
   ```bash
   docker compose down
   ```

---

## ☸️ Deployment with Kubernetes (K3s / Minikube)

The deployment is 100% declarative and designed for **K3s** and adaptable to **Minikube**.

1. **Check cluster node readiness (K3s):**
   ```bash
   sudo systemctl status k3s
   kubectl get nodes
   ```
   *On Minikube:* run `minikube start --cni=calico` (needed for the NetworkPolicy), `minikube addons enable ingress` and `minikube addons enable metrics-server`, and set `ingressClassName` to `nginx` in `k8s/advanced/ingress.yaml`.

2. **Apply all manifests in dependency order:**
   ```bash
   kubectl apply -f k8s/config/
   kubectl apply -f k8s/storage/
   kubectl apply -f k8s/services/
   kubectl apply -f k8s/deployments/
   kubectl apply -f k8s/advanced/
   ```

3. **Monitor pods, services, and autoscaler:**
   ```bash
   kubectl get pods -o wide
   kubectl get services
   kubectl get hpa
   ```

4. **Access the web application:**
   * **K3s NodePort (`30080`):** `http://localhost:30080` (or `http://<Node-IP>:30080`)
   * **Ingress (`unesco.local`):** map `127.0.0.1 unesco.local` in `/etc/hosts` (on Minikube, use the address from `minikube ip`) and open `http://unesco.local`
   * **Minikube:** `minikube service web-service`

5. **Teardown** (the PV is `Retain`: data stays in `/data/unesco-db` on the node):
   ```bash
   kubectl delete -f k8s/advanced/ --ignore-not-found
   kubectl delete -f k8s/deployments/ --ignore-not-found
   kubectl delete -f k8s/services/ --ignore-not-found
   kubectl delete -f k8s/storage/ --ignore-not-found
   kubectl delete -f k8s/config/ --ignore-not-found
   ```

---

## 🐳 Published Docker Hub Images

| Service | Docker Hub Repository | Architectural Role |
| :--- | :--- | :--- |
| **Web Service** | [`aimarlarriba/web-service`](https://hub.docker.com/r/aimarlarriba/web-service) | FastAPI REST backend & Leaflet.js interactive frontend (`UID 1000`) |
| **Worker Service** | [`aimarlarriba/extra-service`](https://hub.docker.com/r/aimarlarriba/extra-service) | Asynchronous Haversine distance & greedy route planner (`UID 1000`) |
| **Database Service** | [`aimarlarriba/db-service`](https://hub.docker.com/r/aimarlarriba/db-service) | PostgreSQL 16 Alpine with DDL schema and 1,155 preloaded UNESCO sites |

---

## 🌐 Core REST API Specification

Interactive Swagger documentation is exposed at `http://localhost:8080/docs`:

| Method & Endpoint | Description |
| :--- | :--- |
| `GET /live` | FastAPI process liveness check (zero external dependencies) |
| `GET /health` | Full system & PostgreSQL connectivity health check (`readinessProbe` / `HEALTHCHECK`) |
| `GET /api/sites` | Query UNESCO catalog by continent, category, country, year, endangered status, or text search |
| `GET /api/sites/{id}` | Detailed cultural, temporal, and geographic metadata for a specific site |
| `GET /api/sites/{id}/images` | On-demand Wikipedia & Wikimedia Commons gallery with PostgreSQL caching |
| `GET /api/countries` | Country list for filters |
| `GET /api/regions` | Region list for filters |
| `GET /api/stats` | Global dataset statistics (total sites, endangered count, continental breakdown) |
| `POST /api/itineraries` | Enqueue an optimized route request (`PENDING`) for background worker computation |
| `GET /api/itineraries` | List itinerary jobs and states (`PENDING`, `PROCESSING`, `COMPLETED`, `FAILED`) |
| `GET /api/itineraries/{id}` | Retrieve computed stops, distance metrics, and GeoJSON polyline |
| `PUT /api/itineraries/{id}` | Update route parameters and re-enqueue for background recalculation |
| `DELETE /api/itineraries/{id}` | Permanently remove an itinerary record from PostgreSQL |

---

## 👥 Academic Context & Authorship

Developed for the **Systems Administration** (*Administración de Sistemas*) course at the **University of the Basque Country (UPV/EHU)**, Bilbao School of Engineering, Academic Year 2026 / 2027.

Designed, implemented, and maintained by **[Aimar Larriba](https://github.com/aimarlarriba)**.

---

## ⚖️ License

Distributed under the **MIT** License. See [LICENSE](LICENSE) for full details.