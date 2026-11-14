# UNESCO Heritage Explorer

**Administración de Sistemas - Curso 2026 / 2027**  
*Universidad del País Vasco / Euskal Herriko Unibertsitatea (UPV/EHU)*  
**Autor:** Aimar Larriba  
**Profesor evaluador:** `ulopeznovoa`  

Plataforma web georreferenciada y optimizador de itinerarios turísticos para la exploración del Patrimonio de la Humanidad de la UNESCO, desplegada mediante contenedores Docker, Docker Compose y orquestada en Kubernetes.

---

## 🏛️ Arquitectura del Sistema

La aplicación está diseñada bajo el paradigma de microservicios contenerizados y desacoplados:

1. **Servicio Web (`services/web`):**
   - Backend en Python 3.12 con FastAPI y servidor ASGI Uvicorn.
   - Frontend interactivo en HTML5/CSS3/JavaScript con mapa Leaflet.js, búsqueda inteligente con tildes y mapeo de países español-inglés, y fichas multimedia enriquecidas con la API de Wikipedia.
   - Ejecución segura sin privilegios de root (`appuser`, UID 1000) y comprobación de salud `HEALTHCHECK`.
2. **Servicio de Base de Datos (`services/db`):**
   - Servidor relacional PostgreSQL 16 basado en Alpine Linux.
   - Carga inicial automatizada de 1.155 sitios oficiales del dataset UNESCO tangible (`whc-sites-2021.csv`).
   - Persistencia física garantizada mediante volumen nominal `db-data` (en Docker Compose) y `PersistentVolume` / `PersistentVolumeClaim` (en Kubernetes).
   - Acceso restringido a `127.0.0.1` o red interna del clúster por seguridad.
3. **Servicio Adicional / Worker Geoespacial (`services/extra-service`):**
   - Microservicio worker en segundo plano que procesa peticiones de rutas culturales.
   - Algoritmo de filtrado geográfico por cono de desplazamiento, distancia esférica de Haversine y optimización de paradas intermedias mediante heurística del Problema del Viajante (TSP).

---

## 📁 Estructura del Repositorio

```text
.
├── .env.example                  # Plantilla de variables de entorno y contraseñas seguras
├── .gitignore                    # Exclusión de credenciales (.env), temporales y datos locales
├── docker-compose.yml            # Orquestación multicontenedor con persistencia y redes aisladas
├── README.md                     # Guía principal del proyecto
│
├── services/                     # Código fuente y Dockerfiles independientes
│   ├── web/                      # Microservicio Web FastAPI + Leaflet
│   │   ├── Dockerfile
│   │   ├── requirements.txt
│   │   ├── main.py, db.py
│   │   └── static/               # Frontend (HTML, CSS responsivo, JavaScript)
│   ├── db/                       # Servidor PostgreSQL
│   │   ├── Dockerfile
│   │   └── init/                 # Scripts DDL y carga de datos iniciales
│   └── extra-service/            # Microservicio Worker de cálculo geoespacial
│       ├── Dockerfile
│       ├── requirements.txt
│       └── worker.py
│
├── data/                         # Dataset original de Kaggle y SQLite de desarrollo local
│   └── whc-sites(tangibles)-2021.csv
│
├── k8s/                          # Manifiestos declarativos de Kubernetes (+4 puntos)
│   ├── config/                   # ConfigMaps y Secrets (Base64)
│   ├── storage/                  # PersistentVolume (PV) y PersistentVolumeClaim (PVC)
│   ├── deployments/              # Deployments para web (2 réplicas), db y worker
│   ├── services/                 # Services (db: ClusterIP, web: NodePort 30080)
│   └── advanced/                 # Funcionalidades avanzadas (HPA, Ingress, NetworkPolicy)
│
├── scripts/                      # Automatización de despliegue, limpieza y Docker Hub
│   ├── build-and-push-dockerhub.*# Script para compilar y subir a Docker Hub
│   ├── deploy-k8s.*              # Script de despliegue ordenado en Kubernetes
│   └── cleanup-k8s.*             # Script de desmantelamiento de recursos K8s
│
└── docs/                         # Documentación oficial de la entrega
    ├── plantilla-memoria.md      # Memoria técnica completa (para exportar a PDF)
    └── diagramas/                # Diagramas de flujo y arquitectura
```

---

## 🚀 Despliegue con Docker Compose (Obligatorio)

```bash
# 1. Configurar variables de entorno
cp .env.example .env

# 2. Levantar los 3 servicios en segundo plano
docker compose up -d

# 3. Comprobar que los contenedores están saludables (healthy)
docker compose ps

# 4. Acceder en el navegador
http://localhost:8080

# 5. Detener los servicios manteniendo los datos guardados en el volumen
docker compose down
```

---

## ☸️ Despliegue con Kubernetes (+4 Puntos)

Compatible con **Minikube**, **K3s** y **Google Kubernetes Engine (GKE)**:

```bash
# Opción automática (aplica config, storage, services, deployments y advanced en orden):
./scripts/deploy-k8s.sh          # En Linux / Mac / WSL
.\scripts\deploy-k8s.ps1          # En Windows PowerShell

# Acceso al servicio web (NodePort 30080):
minikube service web-service     # En Minikube
http://localhost:30080           # Directo en navegador
```

---

## 🐳 Imágenes Públicas en Docker Hub

- **Web Service:** [https://hub.docker.com/r/aimarlarriba/web-service](https://hub.docker.com/r/aimarlarriba/web-service)
- **Extra Service:** [https://hub.docker.com/r/aimarlarriba/extra-service](https://hub.docker.com/r/aimarlarriba/extra-service)
- **DB Service:** [https://hub.docker.com/r/aimarlarriba/db-service](https://hub.docker.com/r/aimarlarriba/db-service)
