
# Arquitectura Técnica
El sistema utiliza una arquitectura de microservicios:
- **Frontend**: HTML5 + Tailwind + JS.
- **Backend**: FastAPI (Python).
- **Gestor de Datos**: SQLite para la persistencia de alertas y noticias.


## Sistema de Gestión de Datos
Se ha implementado un gestor de persistencia basado en **SQLite**. 

### Atributos de Calidad Justificados:
- **Persistencia (Integridad):** Los datos de alertas y noticias sobreviven a reinicios del contenedor gracias al almacenamiento en el archivo `newsradar.db`.
- **Portabilidad:** Al ser una base de datos basada en archivos, facilita el despliegue mediante Docker sin dependencias externas complejas.
- **Escalabilidad x20:** Para soportar un crecimiento masivo, el sistema permite la migración directa a **PostgreSQL** mediante un cambio de driver en el Backend, manteniendo la misma estructura de modelos.