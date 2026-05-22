# NEWSRADAR

NEWSRADAR es una plataforma de monitorización de noticias que escucha canales RSS de medios de comunicación y fuentes oficiales, identifica noticias relevantes a partir de alertas definidas por los usuarios y las presenta en un panel de mando.

## Propósito

El sistema ha sido diseñado para:

- monitorizar publicaciones de múltiples canales RSS
- clasificar noticias según categorías IPTC Media Topics
- gestionar alertas basadas en descriptores y términos relacionados
- notificar al usuario cuando aparecen noticias relevantes
- ofrecer visualización y gestión de la información a través de un interfaz web

## Alcance funcional

El alcance del sistema incluye:

- gestión de usuarios con roles
- gestión de alertas
- gestión de fuentes de información y canales RSS
- clasificación y almacenamiento de noticias
- notificaciones internas y por correo electrónico
- panel de visualización con estadísticas y nubes de palabras
- API REST documentada con OpenAPI

## Lectura recomendada de la documentación

- `requisites.md`: resumen de requisitos y restricciones
- `spec.md`: especificación detallada del sistema
- `architecture.md`: arquitectura y decisiones de diseño
- `docs/adr/`: decisiones arquitectónicas registradas
- `testing.md`: estrategia y ejecución de pruebas
- `deployment.md`: construcción, despliegue y operación
- `traceability.md`: relación entre requisitos, componentes y pruebas

## Criterio de entrega

La documentación de este repositorio está preparada para que un evaluador pueda:

- entender el alcance del sistema
- identificar sus requisitos y restricciones
- construir y ejecutar la aplicación
- verificar sus pruebas y automatizaciones
- revisar la trazabilidad entre especificación, arquitectura e implementación
