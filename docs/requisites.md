# Requisitos del sistema (resumen)

Este documento resume los requisitos principales del proyecto NEWSRADAR a partir del enunciado de la práctica y sirve como visión de alto nivel previa a la especificación detallada.

## 1. Objetivo general

Desarrollar un sistema software capaz de escuchar canales RSS de distintos medios de comunicación y fuentes oficiales, clasificar la información detectada y ofrecer un panel de mando para su consulta y gestión.

## 2. Actores del sistema

### Administrador inicial
- crea o habilita nuevos usuarios
- asigna roles a los usuarios registrados

### Gestor de NEWSRADAR
- crea y gestiona alertas
- añade y gestiona fuentes de información
- consulta la visualización general del sistema

### Lector
- accede a la plataforma en modo lectura
- consulta noticias, estadísticas y notificaciones
- no puede gestionar alertas ni fuentes

## 3. Requisitos funcionales de alto nivel

### RQ-01 Gestión de alertas
El sistema debe permitir definir alertas con:
- nombre
- descriptor o palabra clave
- entre 3 y 10 términos relacionados o sinónimos
- categoría IPTC de primer nivel
- configuración de periodicidad
- configuración de notificación en buzón interno y/o correo electrónico

### RQ-02 Monitorización de noticias
El sistema debe consultar de forma periódica canales RSS y detectar noticias que contengan los descriptores asociados a alertas activas.

### RQ-03 Clasificación de información
Cada noticia detectada debe clasificarse conforme a una categoría IPTC, usando la categoría de la alerta o la del canal RSS cuando proceda.

### RQ-04 Gestión de notificaciones
Cuando se detecten noticias relevantes, el sistema debe generar una notificación interna y enviar un correo electrónico con el resumen de resultados.

### RQ-05 Gestión de fuentes RSS
El sistema debe permitir añadir y mantener fuentes de información y canales RSS asociados a un medio y a una categoría.

### RQ-06 Gestión de usuarios
El sistema debe soportar registro, login, edición de perfil, recuperación de contraseña y verificación por correo electrónico.

### RQ-07 Panel de mando
El sistema debe visualizar:
- noticias relevantes
- métricas globales
- número de fuentes, alertas y noticias
- distribución por categorías
- nubes de palabras globales y por categoría

### RQ-08 API REST
Toda la información de negocio debe estar disponible a través de un API REST documentada mediante OpenAPI.

## 4. Requisitos no funcionales de alto nivel

### RNF-01 Persistencia
El sistema debe persistir datos de usuarios, alertas, fuentes, noticias y notificaciones.

### RNF-02 Modularidad
La solución debe estructurarse al menos en capa de visualización, lógica de negocio, almacenamiento y API.

### RNF-03 Despliegue automatizado
La aplicación debe poder construirse y desplegarse automáticamente en una máquina limpia.

### RNF-04 Contenerización
La solución debe estar preparada para ejecutarse mediante Docker Compose o mecanismo equivalente.

### RNF-05 Automatización DevOps
Se deben automatizar construcción, pruebas, generación de documentación, integración continua y verificación de calidad.

### RNF-06 Trazabilidad
La documentación debe mantener trazabilidad entre requisitos, arquitectura, ADRs, componentes y pruebas.

## 5. Restricciones y reglas relevantes

- las categorías deben pertenecer al primer nivel de IPTC Media Topics
- debe existir un administrador inicial
- el sistema debe contar con un conjunto inicial amplio de canales RSS
- la verificación funcional se realizará mediante API REST y comprobaciones manuales
- la documentación debe estar versionada dentro del repositorio

## 6. Referencias documentales

- `spec.md`: detalle completo de requisitos
- `architecture.md`: impacto arquitectónico de los requisitos
- `traceability.md`: relación entre requisitos, componentes y pruebas
