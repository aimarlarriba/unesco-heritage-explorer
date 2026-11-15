🌐 **Language / Idioma:** [English](README.md) • [Español](README.es.md)

# 🏛️ UNESCO Heritage Explorer

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.12"/>
  <img src="https://img.shields.io/badge/FastAPI-0.110%2B-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI"/>
  <img src="https://img.shields.io/badge/PostgreSQL-16--Alpine-4169E1?style=for-the-badge&logo=postgresql&logoColor=white" alt="PostgreSQL 16"/>
  <img src="https://img.shields.io/badge/Docker%20Compose-v3.8-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker Compose"/>
  <img src="https://img.shields.io/badge/Kubernetes-Ready-326CE5?style=for-the-badge&logo=kubernetes&logoColor=white" alt="Kubernetes Ready"/>
  <img src="https://img.shields.io/badge/Leaflet-1.9.4-199900?style=for-the-badge&logo=leaflet&logoColor=white" alt="Leaflet Maps"/>
  <img src="https://img.shields.io/badge/UPV%2FEHU-Administraci%C3%B3n%20de%20Sistemas-blue?style=for-the-badge" alt="UPV/EHU"/>
  <img src="https://img.shields.io/badge/Licencia-MIT-yellow?style=for-the-badge" alt="Licencia MIT"/>
</p>

> **Plataforma web georreferenciada multicontenedor y planificador heurístico de rutas sobre el catálogo mundial de bienes de la UNESCO, orquestada mediante Docker Compose y clúster de Kubernetes.**

---

## 📌 Resumen Ejecutivo

**UNESCO Heritage Explorer** es una aplicación distribuida orientada a la visualización, consulta y optimización de itinerarios culturales sobre los **1.155 bienes tangibles** declarados Patrimonio de la Humanidad por la UNESCO (datos oficiales del UNESCO World Heritage Centre recopilados en [Kaggle](https://www.kaggle.com/datasets/ramjasmaurya/unesco-heritage-sites2021)) por Ramjas Maurya.

El proyecto está diseñado bajo una arquitectura de **microservicios desacoplados** orientada a la alta disponibilidad y la resiliencia operativa:
* **Exploración Cartográfica Dinámica:** Visualizador interactivo con Leaflet.js, agrupamiento de marcadores en clústeres geoespaciales, búsqueda flexible insensible a tildes con soporte bilingüe (español/inglés) y carga bajo demanda de descripciones y galerías fotográficas en tiempo real desde las APIs oficiales de **Wikipedia** y **Wikimedia Commons**.
* **Motor Asíncrono de Rutas (Worker TSP):** Servicio de computación en segundo plano que desacopla la carga analítica del servidor web, calculando distancias esféricas de círculo máximo (**Fórmula de Haversine**), filtrando sitios de paso mediante un cono de desvío compensado por relevancia histórica y aproximando la secuencia de visita más corta mediante la heurística del **Problema del Viajante (TSP)**.
* **Orquestación y Persistencia Física:** Despliegue multicontenedor homologado en **Docker Compose** y clúster **Kubernetes** (compatible con Minikube, K3s y GKE) con almacenamiento en volúmenes persistentes, autoescalado elástico (**HPA**), aislamiento de red (**NetworkPolicy**) y enrutamiento perimetral (**Ingress**).

---

## 🏗️ Arquitectura del Sistema & Flujo de Datos

```text
                 +---------------------------------------------+
                 |            Navegador del Usuario            |
                 +---------------------------------------------+
                                        │ (HTTP: 8080 / NodePort: 30080)
                                        ▼
                 +---------------------------------------------+
                 │    1. Servicio Web (FastAPI / Uvicorn)      │
                 │    - Endpoints REST (/api/sites, /stats...) │
                 │    - Frontend SPA Leaflet.js + Dashboard    │
                 │    - Usuario no-root (appuser, UID 1000)    │
                 +---------------------------------------------+
                         │                             ▲
         (Escritura ruta │                             │ (Lectura estado
          status=PENDING)│                             │  y ruta calculada)
                         ▼                             │
+---------------------------------------------------------------+
│           2. Servidor de Base de Datos (PostgreSQL 16)        │
│  - Tablas: heritage_sites, itineraries, site_images           │
│  - Persistencia: Volumen nominal db-data / PV-PVC local       │
│  - Seguridad: Escucha exclusiva en localhost (127.0.0.1:5432) │
+---------------------------------------------------------------+
                         ▲
                         │ (Polling transaccional: jobs PENDING /
                         │  Cálculo TSP y actualización a COMPLETED)
                         ▼
+---------------------------------------------------------------+
│      3. Servicio Adicional (Worker Geoespacial Python)        │
│  - Algoritmo de distancia esférica Haversine                  │
│  - Selección heurística de paradas por Tourism Score          │
│  - Optimización de secuencia de viaje (Aproximación TSP)      │
│  - Salida estructurada GeoJSON persistida en PostgreSQL      │
+---------------------------------------------------------------+
```

---

## 🛠️ Aspectos Clave de Ingeniería de Sistemas

### 1. 🔄 Desacoplamiento de Microservicios & Procesamiento Asíncrono
La aplicación no bloquea el hilo HTTP principal al solicitar itinerarios transcontinentales complejos. El servidor web valida la solicitud y crea un registro con estado `PENDING` en PostgreSQL. El **Worker Geoespacial** (`services/extra-service`) monitoriza transaccionalmente la cola de trabajo, ejecuta el algoritmo de cálculo intensivo y actualiza el resultado a `COMPLETED` junto con el GeoJSON resultante. El frontend consulta periódicamente el estado y renderiza la polilínea y los hitos secuenciales en el mapa.

### 2. 💾 Persistencia de Datos y Carga Automatizada (DDL)
* **Docker Compose:** Los datos y rutas calculadas se almacenan en el volumen nominal `db-data`, preservando toda la información tras la destrucción y recreación de contenedores (`docker compose down`).
* **Kubernetes:** Se implementa un par declarativo `PersistentVolume` (2Gi con política `Retain`) y `PersistentVolumeClaim` (1Gi con modo `ReadWriteOnce`), montado en el subdirectorio de datos del pod PostgreSQL con estrategia de despliegue `Recreate`. El PV cuenta con `hostPath.type: DirectoryOrCreate` para asegurar la provisión autónoma sin intervención manual.
* **Carga Declarativa y Volumen Proyectado:** En Kubernetes, para eludir el límite estricto de anotaciones de 256 KiB (`kubectl.kubernetes.io/last-applied-configuration`), el catálogo de 1.155 registros se divide en 6 ConfigMaps modulares (`db-data-part1` a `db-data-part6`) inyectados junto con los scripts DDL mediante un volumen proyectado (`projected volume`) en `/docker-entrypoint-initdb.d/`, garantizando una inicialización desatendida.
* **Tolerancias de Nodo y Control-Plane:** Los tres Deployments declaran `tolerations` nativas para `node-role.kubernetes.io/control-plane` y `master` (`NoSchedule`), permitiendo su ejecución inmediata en clústeres mononodo como K3s o Minikube sin des-taintear nodos manualmente.

### 3. 🛡️ Seguridad Proactiva & Principio de Menor Privilegio (Least Privilege)
* **Contenedores sin privilegios:** Los contenedores de aplicación web y worker crean y conmutan explícitamente a un usuario de sistema dedicado `appuser` (UID 1000), garantizando tanto en Dockerfile como en el `securityContext` de Kubernetes (`runAsNonRoot: true`, `runAsUser: 1000`) que ningún proceso se ejecute con privilegios de root.
* **Aislamiento de Puertos:** En Docker Compose, el puerto de PostgreSQL se mapea a `127.0.0.1:5432`, evitando su exposición involuntaria a redes externas en máquinas virtuales remotas de evaluación.
* **NetworkPolicy en Kubernetes:** Se define una política de red estricta (`k8s/advanced/network-policy.yaml`) que bloquea el tráfico entrante al puerto 5432 de PostgreSQL desde cualquier origen que no contenga las etiquetas `app: unesco-web` o `app: unesco-worker`.
* **Gestión Segura de Secretos:** Las credenciales operativas se distribuyen mediante variables de entorno en `.env.example` y se codifican en Base64 en objetos `Secret` de Kubernetes, manteniendo las claves sensibles fuera del control de versiones (`.gitignore`).

### 4. 📈 Orquestación Avanzada & Resiliencia en Kubernetes
* **Horizontal Pod Autoscaler (HPA):** Autoescalado dinámico del Deployment web de **2 a 5 réplicas** en función del consumo medio de CPU ($\ge 75\%$).
* **Sondas de Salud (Probes):** Sondas `livenessProbe` y `readinessProbe` configuradas en todos los Deployments (HTTP GET en `/health` para la web y `pg_isready` para PostgreSQL) permitiendo arranques sincronizados y actualizaciones sin caída de servicio (*Zero-Downtime RollingUpdate*).
* **Ingress Controller:** Regla de entrada HTTP lista para producción asociada al host virtual `unesco.local`.

---

## 📁 Estructura del Repositorio

```text
.
├── .env.example                       # Plantilla de variables de entorno (credenciales seguras)
├── .gitignore                         # Exclusión de credenciales, temporales y documentación
├── docker-compose.yml                 # Orquestación multicontenedor con persistencia y redes
├── README.md                          # Documentación principal en inglés (Primary documentation)
├── README.es.md                       # Documentación en español (Spanish documentation)
│
├── services/                          # Microservicios con Dockerfiles independientes
│   ├── web/                           # Servicio Web (FastAPI + Leaflet Frontend)
│   │   ├── Dockerfile                 # Imagen ligera (python:3.12-slim, appuser, HEALTHCHECK)
│   │   ├── requirements.txt           # Dependencias de producción
│   │   ├── main.py                    # Endpoints REST, integración Wikipedia y caché
│   │   ├── db.py                      # Capa DAL resiliente con reintentos
│   │   └── static/                    # Frontend (HTML5, CSS3 responsivo, Leaflet JS)
│   ├── db/                            # Servidor Relacional PostgreSQL
│   │   ├── Dockerfile                 # Imagen basada en postgres:16-alpine con datos precargados
│   │   └── init/                      # Scripts DDL de inicialización y catálogo de 1.155 sitios
│   │       ├── 01-create-tables.sql
│   │       └── 02-populate-data.sql
│   └── extra-service/                 # Worker Geoespacial de Rutas (3er Servicio)
│       ├── Dockerfile                 # Imagen de computación ligera
│       ├── requirements.txt           # Driver psycopg2-binary
│       └── worker.py                  # Daemon con Haversine, heurística TSP y apagado graceful
│
├── k8s/                               # Manifiestos declarativos de Kubernetes
│   ├── config/                        # ConfigMaps y Secrets (credenciales en Base64)
│   │   ├── configmap.yaml             # Variables de entorno operativas
│   │   ├── secret.yaml                # Credenciales codificadas en Base64
│   │   ├── db-init-configmap.yaml     # Esquema DDL inicial (01-create-tables.sql)
│   │   └── db-data-configmap.yaml     # 1.155 registros UNESCO particionados en 6 ConfigMaps
│   ├── storage/                       # Almacenamiento persistente (PV DirectoryOrCreate y PVC 1Gi)
│   │   ├── persistent-volume.yaml
│   │   └── persistent-volume-claim.yaml
│   ├── deployments/                   # Deployments con tolerancias a control-plane (web, db, worker)
│   ├── services/                      # Services (db: ClusterIP, web: NodePort 30080, worker)
│   └── advanced/                      # Recursos avanzados (HPA, Ingress y NetworkPolicy)
│
└── data/                              # Dataset original de Kaggle y SQLite de desarrollo local
    ├── whc-sites(tangibles)-2021.csv
    └── unesco_dev.db
```

---

## 🚀 Despliegue con Docker Compose (Obligatorio)

### 1. Clonar el repositorio y acceder al directorio
```bash
git clone https://github.com/aimarlarriba/unesco-heritage-explorer.git
cd unesco-heritage-explorer
```

### 2. Configurar las variables de entorno
Copia el archivo de plantilla a `.env` (las variables vienen preconfiguradas con contraseñas robustas):
```bash
cp .env.example .env
```

### 3. Levantar los tres servicios en segundo plano
```bash
docker compose up -d
```
> *Nota:* Docker Compose descargará las imágenes o las construirá localmente según sea necesario, levantará la red puente `app-network` y creará el volumen persistente `db-data`.

### 4. Verificar el estado de salud de los contenedores
```bash
docker compose ps
```
Todos los servicios deben encontrarse en estado `Up` y `unesco-db` / `unesco-web` en estado `healthy`.

### 5. Acceso a la aplicación
Abre tu navegador web en:
```text
http://localhost:8080
```

### 6. Detención preservando los datos
Para detener los contenedores manteniendo los registros y rutas intactos en el volumen persistente:
```bash
docker compose down
```

---

## ☸️ Despliegue con Kubernetes (K3s, Minikube...)

El despliegue está diseñado de forma 100 % declarativa y optimizado para entornos de evaluación ligera utilizando **K3s** (distribución certificada por la CNCF con consumo de memoria inferior a 512 MiB de RAM), garantizando total portabilidad con Minikube o clústeres cloud gestionados (GKE).

### 1. Preparar el clúster (Entorno de referencia: K3s)
Si se ejecuta sobre un nodo o máquina virtual con K3s instalado:
```bash
# 1. Comprobar que el servicio K3s está activo
sudo systemctl status k3s

# 2. Verificar que el nodo está disponible y en estado Ready
kubectl get nodes
```
*(Si se prefiere evaluar en Minikube: `minikube start`)*

### 2. Aplicar los manifiestos en orden jerárquico
Gracias a las tolerancias declarativas a taints de `control-plane`, el aprovisionamiento de volumen con `DirectoryOrCreate` y la carga modular de datos en ConfigMaps proyectados, el despliegue es completamente desatendido:
```bash
# 1. Configuración, variables y credenciales en base64
kubectl apply -f k8s/config/

# 2. Almacenamiento persistente (PV DirectoryOrCreate y PVC 1Gi)
kubectl apply -f k8s/storage/

# 3. Servicios internos (ClusterIP) y punto de acceso externo (NodePort)
kubectl apply -f k8s/services/

# 4. Despliegues de microservicios con tolerancias y sondas de salud
kubectl apply -f k8s/deployments/

# 5. Funcionalidades avanzadas (HPA, Ingress y NetworkPolicy)
kubectl apply -f k8s/advanced/
```

### 3. Verificar el estado de los Pods y Servicios
```bash
kubectl get pods -o wide
kubectl get services
kubectl get hpa
```

### 4. Acceder al servicio web
* **Acceso directo en K3s mediante NodePort (30080):**
  ```text
  http://localhost:30080  (o http://<IP-Nodo-K3s>:30080)
  ```
* **Acceso mediante Ingress (`unesco.local`):**
  Añadir la resolución local a `/etc/hosts` (`127.0.0.1 unesco.local`) y abrir en el navegador:
  ```text
  http://unesco.local
  ```
* **En Minikube:**
  ```bash
  minikube service web-service
  ```

### 5. Limpieza ordenada de recursos
```bash
kubectl delete -f k8s/advanced/ --ignore-not-found
kubectl delete -f k8s/services/ --ignore-not-found
kubectl delete -f k8s/deployments/ --ignore-not-found
kubectl delete -f k8s/config/ --ignore-not-found
kubectl delete -f k8s/storage/ --ignore-not-found
```

---

## 🐳 Imágenes Oficiales en Docker Hub

Las imágenes públicas precompiladas de los tres microservicios se encuentran disponibles en Docker Hub:

| Servicio | Repositorio Docker Hub | Propósito Arquitectónico |
| :--- | :--- | :--- |
| **Servicio Web** | [`aimarlarriba/web-service`](https://hub.docker.com/r/aimarlarriba/web-service) | Servidor FastAPI, API REST y Frontend interactivo Leaflet.js |
| **Servicio Worker** | [`aimarlarriba/extra-service`](https://hub.docker.com/r/aimarlarriba/extra-service) | Motor asíncrono de cálculo geoespacial y optimización TSP |
| **Servicio Base de Datos** | [`aimarlarriba/db-service`](https://hub.docker.com/r/aimarlarriba/db-service) | PostgreSQL 16 con esquema DDL y 1.155 patrimonios UNESCO precargados |

---

## 🌐 Endpoints Principales de la API REST

La documentación Swagger interactiva completa está accesible en `http://localhost:8080/docs`:

* `GET /health`: Comprobación de salud y conectividad con la base de datos (utilizado por `HEALTHCHECK` y sondas de K8s).
* `GET /api/sites`: Consulta del catálogo con filtros jerárquicos por región, categoría, país, año de inscripción y búsqueda por texto insensible a tildes/mayúsculas.
* `GET /api/sites/{id}`: Ficha descriptiva técnica y geográfica del bien cultural o natural.
* `GET /api/sites/{id}/images`: Galería fotográfica oficial recuperada dinámicamente de Wikipedia / Wikimedia Commons con almacenamiento en caché persistente.
* `GET /api/stats`: Agregaciones analíticas globales (totales, monumentos en peligro, distribución continental).
* `POST /api/itineraries`: Encola una solicitud de ruta turística entre dos patrimonios para procesamiento por el worker.
* `GET /api/itineraries`: Lista el historial de itinerarios y su estado (`PENDING`, `PROCESSING`, `COMPLETED`).
* `GET /api/itineraries/{id}`: Retorna el itinerario procesado con coordenadas de las paradas y métricas kilométricas GeoJSON.
* `PUT /api/itineraries/{id}`: Modifica paradas o extremos de una ruta existente (reencola automáticamente al worker).
* `DELETE /api/itineraries/{id}`: Elimina permanentemente un itinerario de la base de datos.

---

## 👥 Contexto Académico y Autoría

Desarrollado para la asignatura de **Administración de Sistemas** en la **Universidad del País Vasco (UPV/EHU)**, Escuela de Ingeniería de Bilbao, Curso Académico 2026 / 2027.

Diseñado, implementado y mantenido por **[Aimar Larriba](https://github.com/aimarlarriba)**.

---

## ⚖️ Licencia

Distribuido bajo la Licencia **MIT**. Consulta el archivo [LICENSE](LICENSE) para más información.
