# Arquitectura del Sistema: NEWSRADAR

Este documento describe la arquitectura técnica, los componentes principales y las decisiones de diseño (ADR) que fundamentan el proyecto NEWSRADAR.

## 1. Requisitos Arquitectónicamente Significativos (ASR)

Los ASR (Architecturally Significant Requirements) son aquellos requisitos que tienen un impacto profundo en la arquitectura del sistema. Para este proyecto, hemos priorizado los siguientes:

* **Portabilidad y Despliegue Consistente:** El sistema debe poder ejecutarse en cualquier entorno (desarrollo, pruebas, producción) sin problemas de dependencias, independientemente del sistema operativo subyacente.
* **Ligereza y Bajo Consumo de Recursos:** Al ser un motor de recolección de noticias continuado, debe minimizar el consumo de CPU y memoria RAM, evitando infraestructuras pesadas.
* **Persistencia Local Autónoma:** Los datos recogidos (alertas y noticias) deben persistir entre reinicios del sistema sin depender de servicios de bases de datos externos alojados en la nube.

*(Nota: En el documento `spec.md` se detallarán los requisitos funcionales completos).*

## 2. Arquitectura Utilizada

El proyecto implementa una **Arquitectura basada en Microservicios (Contenedores)** con un patrón Cliente-Servidor clásico. 

Todo el entorno está orquestado mediante Docker Compose, el cual levanta dos servicios principales conectados a través de una red interna:
1.  **Frontend:** Un contenedor encargado de servir la interfaz de usuario, exponiendo el servicio en el puerto `8080` de la máquina host.
2.  **Backend:** Un contenedor desarrollado en Python que expone una API en el puerto `8000` (utilizando Uvicorn). Este backend procesa las peticiones del frontend, gestiona la lógica de negocio a través de `rss_engine.py` y se comunica con la base de datos.

## 3. Registros de Decisiones Arquitectónicas (ADR)

### ADR 1: Uso de Docker y Docker Compose
* **Decisión:** Contenerizar los servicios (Frontend y Backend) usando Docker.
* **Justificación:** Facilita el despliegue mediante un único comando (`docker compose up --build`) y aísla las dependencias del sistema operativo del desarrollador.

### ADR 2: Uso de SQLite como Motor de Base de Datos
* **Decisión:** Hemos seleccionado SQLite como motor de gestión de datos.
* **Justificación:** A diferencia de las listas en memoria, SQLite ofrece persistencia real de los datos. 
    * Lo hemos elegido frente a alternativas más robustas como MongoDB o ElasticSearch porque no requiere levantar un contenedor/servidor externo adicional (es un archivo ligero dentro del propio contenedor del backend).
    * Garantiza la portabilidad del proyecto en Docker y minimiza el consumo de recursos.
    * Mantiene la compatibilidad total con el estándar SQL.

## 4. Diagrama de Componentes

El siguiente diagrama ilustra los componentes del sistema y cómo interactúan entre sí, desde el cliente hasta las fuentes externas de noticias (RSS).

```mermaid
graph TD
    Client[Navegador / Usuario] -->|HTTP:8080| Frontend[Contenedor Frontend]
    Frontend -->|Peticiones HTTP:8000| Backend[Contenedor Backend API]
    
    subgraph Backend Container
        Backend --> Uvicorn[Servidor Uvicorn]
        Uvicorn --> API[Aplicación FastAPI/Python]
        API --- DB[(Base de Datos SQLite)]
        API --> RSSEngine[Motor de Búsqueda: rss_engine.py]
    end

    RSSEngine -->|Petición de Feeds| RSS_RTVE[RSS de RTVE]
    RSSEngine -->|Petición de Feeds| RSS_ElPais[RSS de El País]