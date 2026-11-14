# Memoria del Proyecto - Administración de Sistemas

**Curso Académico:** 2026 / 2027  
**Asignatura:** Administración de Sistemas  
**Universidad:** Universidad del País Vasco / Euskal Herriko Unibertsitatea (UPV/EHU)  
**Estudiante:** Aimar Larriba  
**Repositorio GitHub (Privado):** [https://github.com/aimarlarriba/unesco-heritage-explorer](https://github.com/aimarlarriba/unesco-heritage-explorer) *(Acceso de colaborador otorgado a `ulopeznovoa`)*  

---

## 1. Descripción y motivación

### Descripción general de la aplicación
**UNESCO Heritage Explorer** es una plataforma web integral, interactiva y georreferenciada diseñada para la divulgación, exploración visual y planificación turística sostenible del patrimonio cultural y natural de la humanidad reconocido por la UNESCO. La aplicación se estructura bajo una arquitectura de microservicios contenerizada compuesta por tres capas principales: un servicio web interactivo con backend en FastAPI y frontend en HTML5/CSS3/JavaScript asistido por mapas Leaflet.js, un servidor de base de datos relacional PostgreSQL 16 con persistencia física en volumen de datos, y un tercer microservicio desacoplado consistente en un motor geoespacial de cálculo, filtrado y optimización de itinerarios turísticos.

El usuario puede explorar más de 1.150 monumentos y parajes protegidos a nivel global mediante un mapa mundial dinámico con agrupación de marcadores (*marker clustering*), filtrado jerárquico por región continental y país, búsqueda en tiempo real con normalización fonética y de acentos (eliminación de diacríticos y mapeo de sinónimos español-inglés), inspección detallada de fichas patrimoniales con imágenes dinámicas sincronizadas mediante la API multimedia de Wikipedia/Wikimedia Commons, y un módulo analítico con estadísticas globales sobre el estado de conservación y sitios clasificados en peligro de extinción (*In Danger*).

Como funcionalidad avanzada diferenciada, la plataforma incorpora un planificador de itinerarios culturales que permite seleccionar un origen y un destino, junto con un número configurable de paradas intermedias. Las peticiones de ruta son encoladas en PostgreSQL y procesadas en segundo plano por el servicio worker mediante algoritmos de optimización de rutas (problema del viajante de comercio - TSP aproximado) ponderados según el valor histórico, área territorial y distancia esférica de Haversine, trazando sobre el mapa el recorrido óptimo y calculando la distancia kilométrica total sin congelar la experiencia del usuario.

### Motivación del trabajo
La elección de esta temática surge del interés por aplicar los principios de ingeniería de sistemas y orquestación de contenedores a un problema real de gestión de datos abiertos con impacto cultural y medioambiental. El Patrimonio de la Humanidad de la UNESCO representa el legado común más valioso de nuestra civilización, enfrentándose en la actualidad a riesgos crecientes derivados del cambio climático, desastres naturales, conflictos armados y turismo masivo no regulado.

Tradicionalmente, la información oficial de la UNESCO se presenta en formatos tabulares o documentos dispersos de difícil asimilación para el ciudadano medio. El desarrollo de esta aplicación busca democratizar el acceso a este conocimiento histórico mediante herramientas geoespaciales modernas, al tiempo que proporciona un caso de estudio idóneo para contrastar el ciclo de vida de aplicaciones complejas tanto en Docker Compose como en Kubernetes. La naturaleza de este dominio exige modelar relaciones espaciales, gestionar persistencia de datos relacionales heterogéneos y coordinar procesos en segundo plano de computación intensiva, lo cual encaja a la perfección con los objetivos pedagógicos y técnicos de la asignatura de Administración de Sistemas.

---

## 2. Fuente de datos

- **Nombre del dataset:** UNESCO World Heritage Sites (tangibles) 2021
- **Fuente original y enlace público:** Kaggle Open Datasets ([https://www.kaggle.com/datasets/arashnic/world-heritage-sites-unesco](https://www.kaggle.com/datasets/arashnic/world-heritage-sites-unesco)) y portal oficial de datos abiertos UNESCO World Heritage Centre ([https://whc.unesco.org/en/list/](https://whc.unesco.org/en/list/)).
- **Descripción de los datos:** El conjunto de datos consta de 1.155 registros tangibles geocodificados. Cada registro contiene 14 atributos clave: identificador unívoco, nombre oficial del sitio, descripción textual sintética, año de inscripción (`date_inscribed`), estado de riesgo (`danger`), año de salida de peligro (`date_end`), coordenadas geográficas (`latitude`, `longitude`), extensión territorial en hectáreas (`area_hectares`), tipología de patrimonio (`category`: Cultural, Natural o Mixto), país soberano (`country`), región continental (`region`: África, Estados Árabes, Asia y el Pacífico, Europa y Norteamérica, América Latina y el Caribe), código ISO alfa-2 (`iso_code`) y bandera de patrimonio transfronterizo (`transboundary`).
- **Procesamiento e importación:** Los datos fueron estructurados en sentencias SQL DDL y DML estándar e indexados en PostgreSQL dentro de la carpeta `services/db/init/` (`01-create-tables.sql` y `02-populate-data.sql`) para garantizar que cualquier contenedor inicialice la base de datos de manera automática e idéntica.

---

## 3. Listado de tareas realizadas

| Tarea | Realizada (Sí / No) | Observaciones |
| :--- | :---: | :--- |
| **Obligatorias (Requisitos mínimos para un 5.0)** | | |
| Aplicación web funcional accesible desde navegador web actual | **Sí** | FastAPI + Leaflet interactivo en puerto 8080 con filtros y búsqueda. |
| Imágenes Docker propias creadas y subidas a Docker Hub | **Sí** | Imágenes públicas para `web-service`, `extra-service` y `db-service`. |
| Entorno Docker Compose funcional con persistencia de BBDD | **Sí** | `docker-compose.yml` con volumen nominal `db-data` y redes aisladas. |
| **Tareas Adicionales (Puntos extra)** | | |
| Despliegue equivalente en Kubernetes con Deployments (+3 pts) | **Sí** | Manifiestos completos en `k8s/` con persistencia PV/PVC verificada. |
| Persistencia gestionada correctamente en Kubernetes | **Sí** | `PersistentVolume` y `PersistentVolumeClaim` vinculados a PostgreSQL. |
| Servicio adicional funcional y comunicado (+1 pto) | **Sí** | 3er servicio: Worker geoespacial de cálculo de rutas en segundo plano. |
| Funcionalidades Kubernetes avanzadas no vistas en clase (+1 pto) | **Sí** | HorizontalPodAutoscaler (HPA), Ingress y NetworkPolicies de seguridad. |

---

## 4. Arquitectura de la aplicación

### Diagrama de componentes y flujos de red
```
                 +---------------------------------------------+
                 |            Navegador del Usuario           |
                 +---------------------------------------------+
                                        | (HTTP: 8080 / 30080)
                                        v
                 +---------------------------------------------+
                 |       1. Servicio Web (FastAPI / Uvicorn)   |
                 |      - Endpoints REST (/api/sites, etc.)    |
                 |      - Frontend Leaflet.js + Dashboard      |
                 +---------------------------------------------+
                        |                               ^
        (Escritura ruta |                               | (Lectura estado
         status=PENDING)|                               |  y ruta calculada)
                        v                               |
+---------------------------------------------------------------+
|             2. Servidor de Base de Datos (PostgreSQL 16)      |
|  - Tablas: heritage_sites, itineraries, site_images           |
|  - Almacenamiento: Volumen persistente (db-data / PV-PVC)     |
+---------------------------------------------------------------+
                        ^
                        | (Polling transaccional: jobs PENDING /
                        |  Cálculo TSP y actualización a COMPLETED)
                        v
+---------------------------------------------------------------+
|         3. Servicio Adicional (Worker Geoespacial Python)     |
|  - Algoritmo de distancia esférica Haversine                  |
|  - Selección heurística de paradas por relevancia cultural    |
|  - Optimización TSP de orden de visita                        |
+---------------------------------------------------------------+
```

### Descripción de los servicios
1. **Servicio Web (`services/web`):** Microservicio web desarrollado en Python 3.12 con FastAPI y Uvicorn. Actúa como capa de presentación y API REST pública. Expone endpoints para el catálogo de patrimonios, filtros combinados, integración con la API de Wikimedia Commons y gestión de rutas (creación, edición, selección y eliminación). Se ejecuta bajo el usuario no privilegiado `appuser` (UID 1000).
2. **Servicio de Base de Datos (`services/db`):** Servidor relacional PostgreSQL 16 basado en Alpine Linux. Aloja el catálogo completo de monumentos, el histórico de rutas solicitadas y la caché de metadatos de imágenes. Cuenta con un volumen persistente que garantiza la preservación de los datos ante destrucciones y reinicios de contenedores. Su puerto solo escucha en `127.0.0.1` o en la red interna del clúster por seguridad.
3. **Tercer Servicio Adicional (`services/extra-service`):** Proceso desacoplado que actúa como worker en segundo plano. Monitoriza la tabla `itineraries` buscando peticiones con estado `PENDING`. Cuando detecta una solicitud, computa las distancias ortodrómicas mediante la fórmula de Haversine, selecciona las paradas patrimoniales intermedias más relevantes dentro del cono geográfico de desplazamiento y resuelve el orden óptimo de viaje aplicando una heurística del problema del viajante (TSP), guardando la geometría en formato GeoJSON/JSONB y marcando el itinerario como `COMPLETED`.

---

## 5. Implementación con Docker y Docker Compose

### Imágenes en Docker Hub
Las imágenes públicas del proyecto están disponibles en los siguientes repositorios:
- **Servicio Web:** [https://hub.docker.com/r/aimarlarriba/web-service](https://hub.docker.com/r/aimarlarriba/web-service)
- **Servicio Worker:** [https://hub.docker.com/r/aimarlarriba/extra-service](https://hub.docker.com/r/aimarlarriba/extra-service)
- **Servicio Base de Datos:** [https://hub.docker.com/r/aimarlarriba/db-service](https://hub.docker.com/r/aimarlarriba/db-service)

### Descripción de los Dockerfile creados
- **`services/web/Dockerfile`:** Basado en `python:3.12-slim`. Implementa optimizaciones multicapa: copia primero `requirements.txt` para aprovechar la caché de capas de Docker, instala dependencias con `--no-cache-dir`, instala `curl` con `--no-install-recommends` para la verificación de salud, crea y conmuta al usuario sin privilegios `appuser` (UID 1000) por motivos de seguridad, define directivas `HEALTHCHECK` consultando `/health` y arranca con comando en formato exec.
- **`services/extra-service/Dockerfile`:** Construye un contenedor ligero autónomo (`python:3.12-slim`) para el worker de itinerarios. Instala `psycopg2-binary`, conmuta al usuario seguro `appuser` y ejecuta el bucle de procesamiento continuo `worker.py`.
- **`services/db/Dockerfile`:** Extiende `postgres:16-alpine` e incorpora los scripts SQL en `/docker-entrypoint-initdb.d/`, permitiendo generar una imagen portable y autocontenida que puebla automáticamente el esquema y los datos iniciales sin requerir montajes externos de ficheros en el host.

### Descripción del archivo `docker-compose.yml`
El archivo define la orquestación multicontenedor bajo la versión 3.8:
- **Redes (`networks`):** Define `app-network` con controlador tipo `bridge`, aislando el tráfico de los microservicios en un segmento de red privado donde la resolución de nombres DNS se realiza internamente por nombre de servicio (`web`, `db`, `extra-service`).
- **Volúmenes (`volumes`):** Configura el volumen nominal persistente `db-data` montado en `/var/lib/postgresql/data`, desacoplando el almacenamiento de datos del ciclo de vida del contenedor de BBDD.
- **Dependencias y sincronización:** Utiliza directivas `depends_on` con `condition: service_healthy` vinculadas a un `healthcheck` basado en `pg_isready -U ${DB_USER} -d ${DB_NAME}`. Esto evita condiciones de carrera, garantizando que ni el servidor web ni el worker intenten conectarse a PostgreSQL hasta que el motor esté listo para recibir peticiones.
- **Seguridad:** El puerto de PostgreSQL está fijado a `127.0.0.1:${DB_PORT:-5432}:5432`, impidiendo que la base de datos quede expuesta públicamente en la interfaz de red externa de la máquina virtual evaluadora.

---

## 6. Implementación con Kubernetes

### Plataforma utilizada y justificación
Se ha diseñado el despliegue con manifiestos declarativos estándar de Kubernetes compatibles tanto con entornos locales autogestionados (**Minikube** y **K3s**) como con entornos gestionados en la nube (**Google Kubernetes Engine - GKE**). Se ha priorizado Minikube/K3s en local por su bajo consumo de recursos y agilidad de pruebas, utilizando recursos del API oficial v1 y apps/v1 para máxima portabilidad.

### Objetos Kubernetes utilizados
- **Configuración (`k8s/config/`):**
  - `ConfigMap` (`unesco-config` y `db-init-scripts`): Gestiona parámetros no sensibles (`DB_HOST`, nombres de base de datos, puertos) y scripts DDL.
  - `Secret` (`unesco-secret`): Almacena las contraseñas de la base de datos codificadas en Base64, evitando credenciales en texto plano en los manifiestos de despliegue.
- **Almacenamiento persistente (`k8s/storage/`):**
  - `PersistentVolume` (`unesco-db-pv`): Declara 2Gi de almacenamiento con modo de acceso `ReadWriteOnce` y política de retención `Retain`.
  - `PersistentVolumeClaim` (`unesco-db-pvc`): Solicita 1Gi vinculado al volumen persistente para PostgreSQL, garantizando la persistencia total de la base de datos.
- **Controladores y Cargas de trabajo (`k8s/deployments/`):**
  - `db-deployment.yaml`: Objeto `Deployment` con 1 réplica, estrategia `Recreate`, sondas `livenessProbe` y `readinessProbe` mediante `pg_isready` y montaje del PVC en `/var/lib/postgresql/data`.
  - `web-deployment.yaml`: Objeto `Deployment` con **2 réplicas** en alta disponibilidad, estrategia `RollingUpdate` (cero tiempo de inactividad), contexto de seguridad `runAsNonRoot: true` con UID 1000 y sondas HTTP en `/health`.
  - `worker-deployment.yaml`: Objeto `Deployment` que ejecuta el worker geoespacial con contexto de seguridad estricto.
- **Servicios de Red (`k8s/services/`):**
  - `db-service`: Servicio interno `ClusterIP` en puerto 5432.
  - `web-service`: Servicio `NodePort` mapeado al puerto `30080` para acceso directo desde el navegador del host.
  - `worker-service`: Servicio `ClusterIP` para comunicación entre microservicios.
- **Funcionalidades avanzadas no vistas en clase (+1 pto) (`k8s/advanced/`):**
  - `hpa.yaml`: **HorizontalPodAutoscaler** (`autoscaling/v2`) configurado para escalar el frontend web de 2 a 5 réplicas cuando el uso medio de CPU supere el 75%.
  - `ingress.yaml`: Regla Ingress basada en host (`unesco.local`) y balanceo HTTP.
  - `network-policy.yaml`: Directiva **NetworkPolicy** que restringe el tráfico hacia el pod de PostgreSQL, permitiendo únicamente conexiones entrantes desde pods etiquetados con `app: unesco-web` o `app: unesco-worker`, bloqueando cualquier otro origen.

---

## 7. Breve manual de configuración, despliegue e instalación

### Despliegue con Docker Compose
1. Clonar el repositorio y acceder a la carpeta:
   ```bash
   git clone https://github.com/aimarlarriba/unesco-heritage-explorer.git
   cd unesco-heritage-explorer
   ```
2. Crear el fichero de variables de entorno a partir de la plantilla:
   ```bash
   cp .env.example .env
   ```
3. Iniciar todos los contenedores en segundo plano:
   ```bash
   docker compose up -d
   ```
4. Comprobar el estado y salud de los contenedores:
   ```bash
   docker compose ps
   ```
5. Abrir la aplicación en el navegador web:
   ```
   http://localhost:8080
   ```
6. Detener los contenedores (manteniendo el volumen persistente intacto):
   ```bash
   docker compose down
   ```

### Despliegue con Kubernetes
1. Asegurarse de tener un clúster activo (ej. Minikube o K3s) y `kubectl` configurado:
   ```bash
   minikube start
   ```
2. Ejecutar el script automatizado de despliegue en orden de dependencias:
   ```bash
   # En Linux / Mac / WSL:
   chmod +x ./scripts/deploy-k8s.sh
   ./scripts/deploy-k8s.sh

   # O en Windows (PowerShell):
   .\scripts\deploy-k8s.ps1
   ```
   *(Alternativamente, de forma manual: `kubectl apply -f k8s/config/`, `kubectl apply -f k8s/storage/`, `kubectl apply -f k8s/services/`, `kubectl apply -f k8s/deployments/` y `kubectl apply -f k8s/advanced/`)*.
3. Verificar que todos los pods están en estado `Running`:
   ```bash
   kubectl get pods -o wide
   ```
4. Acceder a la aplicación web:
   - Si se usa Minikube:
     ```bash
     minikube service web-service
     ```
   - O directamente accediendo a: `http://localhost:30080` (o IP del nodo en el puerto `30080`).
5. Para desmantelar el clúster limpiamente:
   ```bash
   ./scripts/cleanup-k8s.sh
   ```

---

## 8. Breve manual de uso de la aplicación

- **Acceso inicial:** Abrir `http://localhost:8080` (en Docker Compose) o `http://<IP>:30080` (en Kubernetes).
- **Mapa interactivo:** La pantalla principal carga el mapa mundial con agrupación inteligente de chinchetas. Al hacer clic en un clúster se hace zoom sobre la zona. Al pulsar sobre cualquier marcador individual, se despliega una tarjeta resumen con categoría, país y estado de conservación.
- **Buscador y filtros:** 
  - La barra superior permite escribir nombres en español o inglés con o sin tildes (ej. "Alhambra", "Piramides", "Japón", "Egipto"). Un desplegable de autocompletado en vivo sugiere resultados instantáneos.
  - En la barra lateral es posible filtrar en cascada por **Región** (ej. "Europe and North America") y a continuación por **País**, o seleccionar únicamente sitios clasificados **En Peligro**.
- **Ficha detallada con multimedia:** Al pulsar sobre "Ver Detalles", se abre un modal con la descripción histórica oficial completa y una galería de fotografías sincronizada en tiempo real mediante la API de Wikipedia.
- **Planificador y optimizador de rutas:**
  1. En la pestaña lateral "Rutas", escribir el sitio de origen y el de destino (con sugerencias automáticas).
  2. Ajustar el deslizador del número máximo de paradas intermedias deseadas (1 a 8).
  3. Pulsar en **"Calcular Itinerario Óptimo"**. La petición quedará encolada y el microservicio worker calculará la ruta óptima en segundo plano.
  4. La ruta calculada se dibuja en el mapa con polilíneas de color y marcadores numerados del 1 al N. En la lista de rutas es posible seleccionar/deseleccionar para ver u ocultar recorridos en el mapa, editarlas con nuevo origen/destino o eliminarlas.
- **Panel analítico:** La pestaña "Estadísticas" muestra métricas globales sobre la distribución de patrimonios culturales vs naturales y los países con mayor concentración patrimonial.

---

## 9. Preguntas técnicas

### 9.1. Describe un problema concreto que tuviste al construir una de las imágenes Docker y cómo lo resolviste.
Durante la construcción de la imagen del servicio web (`services/web/Dockerfile`) surgió un problema de permisos al implementar las buenas prácticas de seguridad requeridas por el enunciado. Al compilar la imagen basada en `python:3.12-slim`, inicialmente el código se copiaba como usuario root y posteriormente se definía la directiva `USER appuser`. Al arrancar el contenedor, FastAPI y Uvicorn fallaban al intentar escribir archivos de caché temporal (`__pycache__`) y sockets en `/app`, lanzando errores de tipo `PermissionDenied (errno 13)`. Asimismo, la comprobación de salud mediante `HEALTHCHECK` no podía ejecutar `curl` porque la imagen slim de Debian no incluye dicha herramienta por defecto.

Para resolver ambos problemas de forma limpia y eficiente, modifiqué el Dockerfile introduciendo en la etapa de compilación la instalación de `curl` mediante `apt-get install -y --no-install-recommends` seguida inmediatamente de `rm -rf /var/lib/apt/lists/*` para mantener la imagen mínima. Seguidamente, configuré la creación explícita del usuario y grupo del sistema con UID fijo (`useradd -m -u 1000 appuser`), forzando el cambio recursivo de propietario de todo el directorio de la aplicación (`chown -R appuser:appuser /app`) antes de cambiar al contexto `USER appuser`. De este modo, la imagen se ejecuta con privilegios mínimos garantizando el principio de menor privilegio, pasando el healthcheck correctamente y cumpliendo los estándares de seguridad.

### 9.2. Explica cómo se comunican los contenedores entre sí, y qué configuraciones han sido necesarias.
En el despliegue con **Docker Compose**, la comunicación se realiza mediante una red puente personalizada definida por el usuario (`app-network`). Docker integra un servidor DNS embebido en dicha red que resuelve automáticamente los nombres de servicio declarados en el archivo YAML en sus correspondientes direcciones IP virtuales internas. Así, tanto el microservicio web como el worker se conectan a PostgreSQL resolviendo el host `db` en el puerto estándar `5432`. Para asegurar un arranque ordenado, se configuró `depends_on` con la condición `service_healthy`, impidiendo que los servicios dependientes intenten conectarse antes de que PostgreSQL supere la prueba de disponibilidad `pg_isready`.

En **Kubernetes**, la comunicación interna se desacopla mediante objetos `Service` y el sistema DNS interno del clúster (CoreDNS). Se creó un servicio de tipo `ClusterIP` denominado `db-service` que proporciona una IP virtual estable y el registro DNS `db-service.default.svc.cluster.local`. Los despliegues `web-deployment` y `worker-deployment` consumen este nombre de host mediante un `ConfigMap` (`unesco-config`) y las credenciales desde un `Secret` (`unesco-secret`). Además, se implementó una `NetworkPolicy` avanzada (`db-network-policy`) que añade una capa de cortafuegos dentro del clúster: sólo los pods con las etiquetas `app: unesco-web` y `app: unesco-worker` tienen autorización para enviar paquetes TCP al puerto 5432 del pod `unesco-db`, bloqueando el acceso a cualquier otro pod del clúster.

### 9.3. ¿Qué pasos has seguido para verificar el funcionamiento de la aplicación, antes de entregarla? Describe las pruebas de despliegue y acceso a la aplicación que hayas realizado.
Antes de dar por finalizada la entrega, se aplicó una metodología rigurosa de pruebas en tres niveles:
1. **Pruebas de persistencia y volumen:** Se desplegó el entorno con `docker compose up -d`, se accedió a la interfaz web y se crearon nuevos itinerarios y registros en la base de datos. A continuación, se detuvo y eliminó por completo el contenedor de PostgreSQL con `docker compose down`. Tras volver a levantarlo (`docker compose up -d`), se comprobó que los itinerarios creados, las tablas y las secuencias persistían intactos gracias al volumen `db-data`. Se repitió la misma verificación en Kubernetes eliminando el pod de la base de datos (`kubectl delete pod -l app=unesco-db`) y comprobando que el nuevo pod autogenerado por el `Deployment` remontaba el `PersistentVolumeClaim` conservando todos los datos.
2. **Pruebas de integración asíncrona entre servicios:** Se verificó el flujo completo del tercer microservicio mediante el navegador y la consola. Al solicitar un nuevo cálculo de ruta desde el frontend (`POST /api/itineraries`), se monitorizó cómo la fila quedaba en estado `PENDING`, el worker detectaba el cambio en su siguiente ciclo de sondeo, realizaba el cómputo del TSP con Haversine y actualizaba el estado a `COMPLETED` con la geometría GeoJSON, reflejándose inmediatamente en el mapa sin necesidad de recargar la página.
3. **Pruebas de acceso web, compatibilidad y resiliencia:** Se verificaron las consultas en navegadores modernos (Google Chrome, Firefox y Edge) testeando la búsqueda de sitios con caracteres multilingües, la navegación por facetas y el renderizado responsivo. En Kubernetes, se probó el acceso a través del servicio `NodePort` en el puerto `30080` y se simuló una sobrecarga de peticiones para comprobar que el autoescalador `web-hpa` reaccionaba levantando réplicas adicionales del servicio web.

### 9.4. ¿Cómo has organizado el repositorio para facilitar la comprensión del proyecto? ¿Has seguido alguna guía o convención?
El repositorio sigue la convención estándar de la industria para arquitecturas desacopladas de microservicios orientadas a DevOps y Cloud-Native:
- **Estructura modular por responsabilidades:** En lugar de mezclar dependencias, cada servicio reside en su propio directorio independiente bajo `services/` (`services/web`, `services/db`, `services/extra-service`), conteniendo cada uno su propio `Dockerfile`, manifiesto de dependencias (`requirements.txt`), scripts de arranque y código fuente. Esto garantiza un desacoplamiento estricto y permite compilar o escalar cada componente de forma aislada.
- **Separación de manifiestos Kubernetes (`k8s/`):** Los archivos YAML de orquestación se han categorizado por tipo de recurso en subdirectorios temáticos (`k8s/config/`, `k8s/storage/`, `k8s/deployments/`, `k8s/services/`, `k8s/advanced/`), permitiendo un despliegue progresivo y facilitando al evaluador la inspección de cada tecnología.
- **Gestión segura de configuración:** Se mantiene un archivo `.env.example` en la raíz con valores de muestra seguros y documentados, protegiendo las credenciales reales mediante `.gitignore` para evitar fugas de información en el historial de control de versiones.
- **Automatización y documentación:** Se han incorporado scripts ejecutables en `scripts/` (`deploy-k8s.*`, `cleanup-k8s.*`, `build-and-push-dockerhub.*`) compatibles con entornos Unix y Windows, junto con una memoria técnica completa en `docs/plantilla-memoria.md` para facilitar la reproducción inmediata del entorno de evaluación.
