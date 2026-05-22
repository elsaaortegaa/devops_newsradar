# API REST

## Descripción

NEWSRADAR expone una API REST documentada con OpenAPI/Swagger. Base URL: `http://localhost:8000/api/v1`

Documentación interactiva disponible en: `http://localhost:8000/docs`

## Autenticación

| Método | Ruta | Descripción |
|---|---|---|
| POST | `/auth/register` | Registrar nuevo usuario. Envía correo de verificación (24h). Body: `{email, first_name, last_name, password, role_ids}` |
| POST | `/auth/login` | Iniciar sesión. Body: `{email, password}`. Devuelve token JWT. |
| GET | `/auth/verify-email` | Verificar cuenta. Query: `?token=<token_recibido_por_correo>` |
| POST | `/auth/forgot-password` | Solicitar recuperación de contraseña. Body: `{email}` |
| POST | `/auth/reset-password/confirm` | Confirmar nueva contraseña. Body: `{token, new_password}` |

## Usuarios

| Método | Ruta | Descripción | Rol requerido |
|---|---|---|---|
| GET | `/usuarios` | Listar todos los usuarios | admin |
| GET | `/usuarios/{id}` | Obtener usuario por ID | admin |
| PUT | `/usuarios/{id}` | Actualizar usuario | admin o propio |
| DELETE | `/usuarios/{id}` | Eliminar usuario | admin |

## Roles

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/roles` | Listar roles disponibles (admin=1, gestor_newsradar=2, lector=3) |

## Alertas

| Método | Ruta | Descripción | Rol requerido |
|---|---|---|---|
| GET | `/alertas` | Listar alertas del usuario actual | gestor, admin |
| POST | `/alertas` | Crear alerta. Body: `{nombre, descriptor, categoria_id, sinonimos?, fuentes_ids?}` | gestor, admin |
| GET | `/alertas/{id}` | Obtener alerta por ID | gestor, admin |
| PUT | `/alertas/{id}` | Actualizar alerta | gestor, admin |
| DELETE | `/alertas/{id}` | Eliminar alerta | gestor, admin |

## Sinónimos (Agente IA)

| Método | Ruta | Descripción |
|---|---|---|
| POST | `/sinonimos` | Generar sinónimos para una palabra clave. Body: `{keyword, category?}`. Usa Claude (Anthropic API) si hay clave configurada, o diccionario local como fallback. |

## Fuentes RSS

| Método | Ruta | Descripción | Rol requerido |
|---|---|---|---|
| GET | `/fuentes` | Listar fuentes RSS disponibles | todos |
| POST | `/fuentes` | Añadir fuente RSS. Body: `{nombre, url, categoria_id?}` | admin |
| DELETE | `/fuentes/{id}` | Eliminar fuente RSS | admin |

## Noticias

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/noticias` | Listar noticias recogidas por las alertas del usuario |
| GET | `/estadisticas` | Estadísticas globales del sistema |

## Categorías IPTC

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/categorias` | Listar las 17 categorías IPTC Media Topics disponibles |

## Notificaciones

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/notificaciones` | Listar notificaciones del usuario |
| PUT | `/notificaciones/{id}/leida` | Marcar notificación como leída |

## Sistema

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/health` | Healthcheck del sistema. Devuelve `{"status": "ok"}` |

## Convenciones

- Todas las respuestas son JSON
- Autenticación mediante token Bearer en cabecera `Authorization`
- Códigos HTTP estándar: 200 OK, 201 Created, 400 Bad Request, 401 Unauthorized, 403 Forbidden, 404 Not Found
- Trazabilidad con requisitos en `traceability.md`

## Variables de entorno necesarias

| Variable | Descripción |
|---|---|
| `SMTP_HOST` | Servidor SMTP (default: `smtp.gmail.com`) |
| `SMTP_PORT` | Puerto SMTP (default: `587`) |
| `SMTP_USER` | Cuenta de correo para envíos |
| `SMTP_PASSWORD` | Contraseña de aplicación del correo |
| `ANTHROPIC_API_KEY` | Clave de la API de Claude para generación de sinónimos (opcional) |
| `FRONTEND_URL` | URL base del frontend para enlaces en correos (default: `http://localhost:3000`) |
