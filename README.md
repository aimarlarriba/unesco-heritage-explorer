# Entrega Individual - Administración de Sistemas

Proyecto de gestión y orquestación de contenedores y servicios para la asignatura de **Administración de Sistemas (UPV/EHU)**.

---

## 📁 Estructura del Repositorio

La organización del repositorio sigue una arquitectura modular orientada a microservicios e infraestructura como código (IaC):

```text
.
├── .env.example             # Plantilla de variables de entorno para configuración segura
├── .gitignore               # Exclusión de credenciales, volúmenes locales y datos pesados
├── README.md                # Guía y descripción de la estructura del proyecto
├── docker-compose.yml       # Orquestación de servicios en Docker Compose
│
├── services/                # Código fuente y Dockerfiles de los contenedores
│   ├── web/                 # Servicio 1: Aplicación Web accesible por navegador
│   │   └── Dockerfile
│   ├── db/                  # Servicio 2: Servidor de BBDD (no Redis)
│   │   └── init/            # Scripts SQL / NoSQL para carga inicial de datos
│   └── extra-service/       # Servicio 3: Servicio diferenciado de libre elección
│       └── Dockerfile
│
├── data/                    # Dataset público (Kaggle / Open Data) o enlaces de descarga
│
├── k8s/                     # Manifiestos de Kubernetes (Despliegue equivalente)
│   ├── config/              # ConfigMaps y Secrets
│   ├── storage/             # PersistentVolume (PV) y PersistentVolumeClaim (PVC)
│   ├── deployments/         # Objetos Deployment para cada servicio
│   ├── services/            # Objetos Service (ClusterIP, NodePort o LoadBalancer)
│   └── advanced/            # Funcionalidades avanzadas de K8s (HPA, Ingress, etc.)
│
├── scripts/                 # Scripts auxiliares de automatización (build, push, tests)
│
└── docs/                    # Documentación final de la entrega (máximo 12 páginas)
    ├── plantilla-memoria.md # Esquema según los apartados requeridos por el enunciado
    └── diagramas/           # Diagramas de arquitectura y comunicaciones
```

---

## 🚀 Requisitos y Servicios del Sistema

1. **Servicio Web:** Interfaz gráfica accesible desde el navegador.
2. **Servidor de Base de Datos:** Motor persistente con volumen (PostgreSQL, MySQL, MongoDB, etc. Excepto Redis).
3. **Tercer Servicio de Libre Elección:** Servicio con funcionalidad propia que se comunica con la web o la base de datos (e.g., worker de cálculo, procesamiento de datos, microservicio analítico).
4. **Conjunto de Datos:** Repositorio público (Kaggle, Open Data Euskadi, datos.gob.es...). *Temática libre, prohibido Pokémon.*

---

## ⚙️ Pasos Iniciales (Cuando se elija temática)

1. Colocar el dataset descargado en `data/` o el script de descarga en `scripts/`.
2. Definir la tecnología de los servicios en `services/web/` y `services/extra-service/`.
3. Configurar variables en `.env.example` y crear el archivo local `.env`.
4. Construir y probar con Docker Compose:
   ```bash
   docker compose up --build
   ```
5. Desplegar los manifiestos en Kubernetes:
   ```bash
   kubectl apply -f k8s/config/
   kubectl apply -f k8s/storage/
   kubectl apply -f k8s/deployments/
   kubectl apply -f k8s/services/
   ```
