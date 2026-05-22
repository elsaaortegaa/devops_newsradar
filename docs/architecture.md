# Arquitectura del sistema: NEWSRADAR

Este documento describe la arquitectura técnica del sistema, sus componentes principales y las decisiones arquitectónicas adoptadas.

## 1. Drivers arquitectónicos

Los requisitos con mayor impacto en la arquitectura son:

- ejecución reproducible en entorno limpio
- persistencia de datos de negocio
- desacoplamiento entre interfaz, API y procesamiento periódico
- integración con fuentes externas RSS
- documentación y automatización CI/CD
- exposición de API REST compatible con verificación automática

## 2. Vista general

La solución sigue una arquitectura por componentes desplegada en contenedores:

- **frontend**: interfaz web para gestión y visualización
- **backend**: API REST, lógica de negocio, autenticación y acceso a datos
- **worker**: procesamiento periódico de feeds RSS y tareas asíncronas
- **backend (almacenamiento en memoria)**: las entidades del sistema (usuarios, alertas, noticias, notificaciones) se gestionan en estructuras de datos en memoria dentro del proceso backend durante la sesión activa
- **elasticsearch**: indexación y búsqueda avanzada de noticias
- **kibana**: soporte de visualización e inspección de índices

## 3. Responsabilidades por componente

### Frontend
- autenticación y navegación del usuario
- visualización del dashboard
- formularios de alertas, fuentes y perfil
- interacción con la API REST

### Backend
- exposición de endpoints REST
- validación de reglas de negocio
- gestión de usuarios, roles, alertas, fuentes, noticias y notificaciones
- almacenamiento en estructuras de datos en memoria (diccionarios Python) durante la sesión activa
- integración con Elasticsearch cuando aplique

### Worker
- lectura periódica de canales RSS
- filtrado por descriptores de alertas
- clasificación de noticias
- generación de notificaciones
- actualización del almacenamiento e índices

### Almacenamiento en memoria (backend)
- usuarios, roles, alertas, fuentes, noticias y notificaciones se mantienen como diccionarios Python dentro del proceso backend
- los datos se inicializan con valores por defecto al arrancar (17 categorías IPTC, roles predefinidos)

### Elasticsearch
- indexación de noticias para búsquedas y analítica

### Kibana
- exploración y soporte visual de la información indexada

## 4. Flujo principal de procesamiento

1. Un gestor crea una alerta.
2. La alerta se guarda con descriptor, términos relacionados, categoría y preferencias de notificación.
3. El worker consulta periódicamente los RSS configurados.
4. Las noticias candidatas se filtran por descriptor y términos relacionados.
5. Las noticias relevantes se clasifican y almacenan.
6. El sistema genera notificaciones internas y, si corresponde, correo electrónico.
7. El frontend consulta la API y muestra métricas, noticias y nubes de palabras.

## 5. Decisiones arquitectónicas destacadas

### ADR-001 Uso de Docker Compose
Se utiliza Docker Compose para orquestar todos los servicios y facilitar despliegue reproducible.

### ADR-002 Uso de FastAPI en backend
Se adopta FastAPI por su rapidez de desarrollo, soporte de validación y generación automática de OpenAPI.

### ADR-003 Almacenamiento en memoria en el backend
Se utiliza almacenamiento en memoria (diccionarios Python) como solución de persistencia ligera para el entorno académico. Los datos se inicializan al arrancar el servicio con categorías IPTC y roles predefinidos. Esta decisión prioriza la simplicidad y el despliegue sin dependencias externas de base de datos.

### ADR-004 Uso de worker separado
Se separa el procesamiento periódico del backend para no bloquear peticiones interactivas.

### ADR-005 Uso de Elasticsearch para búsqueda y analítica
Se añade un índice orientado a consulta y exploración de noticias cuando se necesite búsqueda avanzada.

## 6. Diagrama de contenedores

```mermaid
graph TD
    U[Usuario] --> F[Frontend]
    F --> B[Backend FastAPI]
    B --> M[(Memoria en proceso)]
    B --> E[(Elasticsearch)]
    W[Worker] --> B
    W --> M
    W --> E
    W --> R[Fuentes RSS externas]
    K[Kibana] --> E
```

## 7. Riesgos y mitigaciones

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Fallo de fuentes RSS | Pérdida temporal de datos | reintentos, logs y validación de feeds |
| Bloqueo del backend por tareas largas | degradación de la API | separación de worker |
| Configuración sensible expuesta | riesgo de seguridad | uso de variables de entorno y `.env` |
| Inconsistencia documental | penalización en evaluación | trazabilidad explícita entre docs y pruebas |

## 8. Relación con otros documentos

- ADRs detallados en `docs/adr/`
- requisitos en `spec.md`
- despliegue en `deployment.md`
- trazabilidad en `traceability.md`
