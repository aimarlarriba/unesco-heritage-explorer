# Memoria del Proyecto - Administración de Sistemas

> **Nota:** La documentación final debe convertirse a PDF (máximo 12 páginas, sin contar portada e índice) y subirse a eGela.

---

## 1. Descripción y motivación
*(Debe constar de al menos 300 palabras e incluir la motivación del trabajo: por qué se ha elegido la temática de la aplicación).*

- **Descripción general:** [Completar aquí]
- **Motivación de la temática:** [Completar aquí]
- **Enlace al repositorio privado de GitHub:** `https://github.com/tu-usuario/tu-repositorio` *(Dar acceso al profesor: `ulopeznovoa`)*

---

## 2. Fuente de datos
- **Nombre del dataset / origen:** [Completar aquí]
- **Enlace público:** [https://www.kaggle.com/... o Open Data Euskadi / datos.gob.es]
- **Descripción de los datos:** [Breve descripción de los campos, formato CSV/JSON y utilidad en la app]

---

## 3. Listado de tareas realizadas

| Tarea | Realizada (Sí / No) | Observaciones |
| :--- | :---: | :--- |
| **Obligatorias (Aprobado / 5.0)** | | |
| Aplicación web funcional accesible por navegador | [Sí/No] | |
| Imágenes Docker propias creadas y subidas a Docker Hub | [Sí/No] | URLs: ... |
| Entorno y despliegue funcional con Docker Compose | [Sí/No] | Persistencia en volumen de BBDD |
| **Tareas Opcionales (Hasta 5 puntos adicionales)** | | |
| Despliegue equivalente en Kubernetes con Deployments y persistencia (hasta 3 pts) | [Sí/No] | Minikube / K3s / GKE |
| Servicio adicional 1 integrado y comunicado (+1 pto) | [Sí/No] | |
| Servicio adicional 2 integrado y comunicado (+1 pto) | [Sí/No] | |
| Funcionalidades Kubernetes avanzadas no vistas en clase (+1 pto) | [Sí/No] | HPA / Ingress / NetworkPolicies |

---

## 4. Arquitectura de la aplicación
- **Diagrama de servicios:** *(Insertar diagrama de componentes y conexiones)*
- **Servicios:**
  1. **Servicio Web:** [Propósito y tecnología]
  2. **Servidor BBDD:** [Motor utilizado, esquema y configuración de volumen persistente]
  3. **Tercer Servicio (Libre elección):** [Funcionalidad diferenciada y cómo se comunica]
  4. *(Opcionales):* [Servicios adicionales]

---

## 5. Implementación con Docker y Docker Compose
- **Imágenes en Docker Hub:**
  - Web: `https://hub.docker.com/r/...`
  - Servicio adicional: `https://hub.docker.com/r/...`
- **Descripción de los Dockerfile creados:** [Explicación general y decisiones clave]
- **Descripción del archivo `docker-compose.yml`:** [Redes, volúmenes persistentes, variables de entorno y dependencias]

---

## 6. Implementación con Kubernetes (si procede)
- **Plataforma utilizada y justificación:** [Minikube / K3s / GKE]
- **Objetos Kubernetes utilizados:**
  - `Deployments`
  - `Services` (ClusterIP, NodePort, LoadBalancer)
  - `PersistentVolume` y `PersistentVolumeClaim` (Persistencia de BBDD)
  - `ConfigMaps` y `Secrets`
  - *(Extras):* Ingress, HPA, etc.

---

## 7. Breve manual de configuración, despliegue e instalación
### Despliegue con Docker Compose
```bash
cp .env.example .env
# Modificar contraseñas si es necesario
docker compose up -d
```

### Despliegue con Kubernetes (si procede)
```bash
kubectl apply -f k8s/config/
kubectl apply -f k8s/storage/
kubectl apply -f k8s/deployments/
kubectl apply -f k8s/services/
```

---

## 8. Breve manual de uso de la aplicación
- URL de acceso en navegador: `http://localhost:8080`
- Funcionalidades principales y casos de uso con capturas de pantalla.

---

## 9. Preguntas técnicas
*(Máximo 2 párrafos directos y concisos por respuesta).*

### 9.1. Describe un problema concreto que tuviste al construir una de las imágenes Docker y cómo lo resolviste.
[Tu respuesta aquí]

### 9.2. Explica cómo se comunican los contenedores entre sí, y qué configuraciones han sido necesarias.
[Tu respuesta aquí: Red tipo bridge en Docker Compose / DNS interno de Kubernetes con Services]

### 9.3. ¿Qué pasos has seguido para verificar el funcionamiento de la aplicación, antes de entregarla?
[Tu respuesta aquí: Pruebas de persistencia borrando contenedores, acceso web, logs, comprobación en máquina limpia/remota]

### 9.4. ¿Cómo has organizado el repositorio para facilitar la comprensión del proyecto? ¿Has seguido alguna guía o convención?
[Tu respuesta aquí: Estructura modular separando `services/`, `k8s/`, `docs/`, `scripts/`, uso de `.env.example`, etc.]
