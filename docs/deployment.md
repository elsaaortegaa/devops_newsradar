# Construcción, despliegue y ejecución

## Requisitos previos

- Docker
- Docker Compose
- acceso a puertos 8000, 8080, 9200 y 5601

## Configuración

1. Crear archivo de entorno:

```bash
cp .env.example .env
```

2. Revisar credenciales y claves si se usan integraciones reales.

## Construcción

```bash
./scripts/build.sh
```

## Ejecución

```bash
./scripts/run.sh
```

## Verificación inicial

```bash
curl http://localhost:8000/api/v1/health
```

Comprobar además:
- `http://localhost:8080`
- `http://localhost:8000/docs`
- `http://localhost:5601`

## Parada y limpieza

```bash
./scripts/deploy.sh down
```

## Despliegue reproducible

El proyecto está orientado a ejecutarse con un único comando en un entorno limpio:

```bash
docker compose up --build -d
```

## Incidencias comunes

- backend no saludable: revisar `docker compose logs backend`
- elasticsearch tarda en arrancar: esperar a healthcheck
- fallos de correo: revisar variables `SMTP_*`
