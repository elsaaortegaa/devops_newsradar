# ADR-0001: Uso de Docker Compose

## Estado
Aceptado

## Contexto
Se necesita desplegar un entorno reproducible con varios servicios.

## Decisión
Usar Docker Compose para coordinar frontend, backend, worker, Elasticsearch y Kibana.

## Consecuencias
- despliegue simple con un único comando
- mayor facilidad para CI y demostraciones
