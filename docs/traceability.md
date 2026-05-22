# Trazabilidad

## Matriz de trazabilidad

| Requisito | Descripción | Archivo principal | Endpoints / Funciones | Prueba asociada |
|---|---|---|---|---|
| RF-01 | Gestión de alertas | `backend/app/main.py` | `POST /api/v1/alertas`, `GET /api/v1/alertas`, `DELETE /api/v1/alertas/{id}` | testing.md §VM-03 |
| RF-02 | Recomendación de sinónimos (agente IA) | `backend/app/main.py`, `backend/app/rss_engine.py` | `POST /api/v1/sinonimos` → `generar_sinonimos()`, `_fallback_sinonimos_local()` | testing.md |
| RF-03 | Monitorización RSS | `backend/app/rss_engine.py` | `_run_rss_processing()`, `GET /api/v1/fuentes` | testing.md |
| RF-04 | Clasificación IPTC | `backend/app/rss_engine.py` | `clasificar_noticia_iptc()`, `GET /api/v1/categorias` | testing.md §VM-01 |
| RF-05 | Notificaciones | `backend/app/main.py` | `GET /api/v1/notificaciones`, `PUT /api/v1/notificaciones/{id}/leida` | testing.md §VM-04 |
| RF-06 | Gestión de fuentes RSS | `backend/app/main.py` | `GET /api/v1/fuentes`, `POST /api/v1/fuentes`, `DELETE /api/v1/fuentes/{id}` | testing.md |
| RF-07 | Gestión de usuarios y roles | `backend/app/main.py` | `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `GET /api/v1/usuarios`, `PUT /api/v1/usuarios/{id}` | testing.md §VM-02, §VM-03 |
| RF-08 | Dashboard y visualización | `frontend/index.html`, `frontend/script.js` | `GET /api/v1/noticias`, `GET /api/v1/estadisticas` | testing.md §VM-05, §VM-06 |
| RF-09 | Interfaz multilingüe | `frontend/index.html`, `frontend/script.js` | función `cambiarIdioma()` en `script.js` | testing.md §VM-07 |
| RF-10 | API REST documentada | `backend/app/main.py` | `GET /docs` (Swagger UI), `GET /api/v1/health` | testing.md |
| RF-11 | Verificación de correo al registrar | `backend/app/main.py` | `POST /api/v1/auth/register` → `send_verification_email()` (BackgroundTask), `GET /api/v1/auth/verify-email?token=…` | testing.md §VM-02 |
| RF-12 | Recuperación de contraseña | `backend/app/main.py`, `frontend/index.html` | `POST /api/v1/auth/forgot-password`, `POST /api/v1/auth/reset-password/confirm` | testing.md |
| RNF-03 | Portabilidad | `docker-compose.yml` | `docker compose up --build` | `scripts/build.sh`, `scripts/run.sh` |
| RNF-06 | Automatización CI/CD | `.github/workflows/` | pipeline de GitHub Actions | `scripts/test.sh` |

## Relación con ADRs

- **ADR-001**: despliegue reproducible con Docker Compose → `docker-compose.yml`
- **ADR-002**: backend FastAPI y OpenAPI → `backend/app/main.py` (FastAPI app, decoradores de ruta, OpenAPI auto-generado)
- **ADR-003**: almacenamiento en memoria en backend → `backend/app/main.py` (stores: `users_db`, `alerts_db`, `notifications_db`, `verification_tokens`, `password_reset_tokens`)
- **ADR-004**: desacoplamiento del worker → `backend/app/rss_engine.py`, servicio `worker` en `docker-compose.yml`
- **ADR-005**: indexación y analítica con Elasticsearch → servicio `elasticsearch` y `kibana` en `docker-compose.yml`

## Roles del sistema

| ID | Nombre | Permisos |
|---|---|---|
| 1 | admin | gestión completa de usuarios, roles, fuentes y sistema |
| 2 | gestor_newsradar | crear y gestionar alertas propias, ver noticias |
| 3 | lector | solo lectura de noticias y alertas |

## Credenciales y datos iniciales

Al arrancar el sistema se inicializan automáticamente:
- 17 categorías IPTC Media Topics (`backend/app/main.py` → `seed_categories()`)
- Roles predefinidos: admin (id:1), gestor_newsradar (id:2), lector (id:3)
- Fuentes RSS por defecto (>100 feeds, definidos en `backend/app/rss_engine.py` → `FUENTES_DEFAULT`)

Usuario inicial de prueba recomendado — registrar vía `POST /api/v1/auth/register`:
- `email`: cualquier email válido con buzón real (necesario para verificación)
- `role_ids`: `[1]` para admin, `[2]` para gestor, `[3]` para lector
