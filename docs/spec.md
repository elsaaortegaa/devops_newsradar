# Especificación del sistema: NEWSRADAR

Este documento define los requisitos funcionales, no funcionales, criterios de aceptación y reglas de verificación del sistema NEWSRADAR.

## 1. Requisitos funcionales

### RF-01 Gestión de alertas
El sistema debe permitir al gestor crear, editar, listar y eliminar alertas.

Cada alerta debe incluir:
- nombre
- descriptor principal
- entre 3 y 10 palabras relacionadas, sinónimos o extensiones sugeridas
- categoría IPTC Media Topics de primer nivel
- conjunto de fuentes o canales RSS seleccionados, o selección automática por categoría
- configuración de periodicidad basada en cron
- preferencias de notificación

#### Criterios de aceptación
- no se pueden crear más de 20 alertas por gestor
- una alerta debe quedar persistida tras reiniciar el sistema
- el lector no puede crear ni editar alertas

### RF-02 Recomendación de descriptores
El sistema debe proponer términos relacionados con el descriptor principal para ampliar el alcance de la monitorización.

#### Criterios de aceptación
- el sistema genera entre 3 y 10 términos sugeridos
- el usuario puede aceptar o descartar sugerencias antes de guardar la alerta

### RF-03 Monitorización periódica de RSS
El sistema debe consultar periódicamente fuentes RSS y detectar noticias que coincidan con los descriptores activos.

#### Criterios de aceptación
- el proceso de monitorización puede ejecutarse de forma continua o programada
- las noticias detectadas se almacenan para su consulta posterior

### RF-04 Clasificación de noticias
El sistema debe clasificar las noticias detectadas en una categoría IPTC.

#### Criterios de aceptación
- solo se usan categorías IPTC de primer nivel
- la clasificación puede basarse en la categoría de la alerta o en la de la fuente

### RF-05 Gestión de notificaciones
El sistema debe enviar una notificación interna y una notificación por correo electrónico cuando se detecten noticias relevantes para una alerta.

#### Criterios de aceptación
- el título del correo sigue el patrón `Actualización de <alerta> en <día/hora>`
- la notificación contiene origen, fecha y hora, título y resumen de la noticia
- las notificaciones quedan registradas en el buzón de la aplicación

### RF-06 Gestión de fuentes y canales RSS
El sistema debe permitir al gestor registrar medios y sus canales RSS asociados.

#### Criterios de aceptación
- cada fuente queda asociada a un medio y a una categoría IPTC
- el sistema debe partir de un conjunto inicial amplio de canales RSS y medios distintos

### RF-07 Gestión de usuarios y roles
El sistema debe permitir registro, autenticación y gestión de perfil.

#### Criterios de aceptación
- cada usuario queda identificado por correo, nombre, apellidos y organización
- el sistema envía un correo de verificación al registrar un usuario
- el enlace o código de verificación caduca a las 24 horas
- debe existir un usuario administrador inicial capaz de asignar roles
- deben existir al menos los roles gestor y lector

### RF-08 Panel de mando y visualización
El sistema debe ofrecer un interfaz web para visualizar y gestionar la información.

#### Criterios de aceptación
- el panel muestra métricas globales de noticias, fuentes y alertas
- el panel muestra nubes de palabras globales y por categoría
- el panel permite la gestión de alertas y fuentes según permisos
- el perfil de usuario permite edición de datos y recuperación de contraseña

### RF-09 Soporte multilingüe de interfaz
El sistema podrá mostrar la interfaz en español e inglés.

#### Criterios de aceptación
- el cambio de idioma afecta a la interfaz, no necesariamente al contenido RSS

### RF-10 API REST documentada
El sistema debe exponer un API REST para la gestión de información.

#### Criterios de aceptación
- el API está documentada con OpenAPI
- la verificación funcional automatizada puede realizarse contra esta API

## 2. Requisitos no funcionales

### RNF-01 Persistencia
Los datos del sistema deben persistir entre reinicios.

### RNF-02 Rendimiento razonable
La consulta de feeds y la carga de paneles deben completarse en tiempos adecuados para un entorno académico y de demostración.

### RNF-03 Portabilidad
La solución debe poder ejecutarse en diferentes equipos sin reconfiguración manual compleja.

### RNF-04 Contenerización
La aplicación debe ejecutarse mediante Docker y Docker Compose.

### RNF-05 Observabilidad básica
El sistema debe proporcionar logs, healthcheck y métricas mínimas de disponibilidad del backend.

### RNF-06 Automatización
Se deben automatizar build, test, documentación y despliegue reproducible.

### RNF-07 Calidad del código
El proyecto debe estar preparado para incorporar verificación de calidad y cobertura de código en el pipeline.

### RNF-08 Seguridad básica
La configuración sensible debe externalizarse mediante variables de entorno y no debe quedar fijada en la documentación operativa.

## 3. Escenarios de validación manual

### VM-01 Clasificación IPTC
Solo se podrán crear categorías pertenecientes a IPTC Media Topics de primer nivel.

### VM-02 Verificación de cuenta
Se debe enviar un correo de verificación tras crear una cuenta.

### VM-03 Restricción de permisos del lector
El lector no puede gestionar alertas.

### VM-04 Notificación de indexación
Se envía un correo y un mensaje al buzón con resultados de una indexación.

### VM-05 Nube de palabras
Se visualizan temas candentes mediante nubes de palabras por categoría.

### VM-06 Estadísticas globales
Se visualizan estadísticas de extracción: número de fuentes, noticias, noticias por categoría, alertas y alertas por categoría.

### VM-07 Internacionalización
Se puede cambiar el idioma de la interfaz entre español e inglés.

## 4. Casos de prueba de demostración

### CP-01 Éxito seguro
- alerta: `Seguimiento Nacional`
- descriptor: `España`
- categoría: `Política`
- esperado: gran volumen de noticias relevantes

### CP-02 Radar tecnológico
- alerta: `Radar Tecnológico`
- descriptor: `IA`
- categoría: `Ciencia y Tecnología`
- esperado: noticias correctamente clasificadas

### CP-03 Monitor de vivienda
- alerta: `Monitor de Vivienda`
- descriptor: `Vivienda`
- categoría: `Economía, negocios y finanzas`
- esperado: filtrado de noticias de tema económico específico
