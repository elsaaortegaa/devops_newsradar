# Estrategia de pruebas

## Objetivo

Garantizar que el sistema cumple los requisitos funcionales principales y que puede verificarse automáticamente antes de la defensa y la competición.

## Niveles de prueba

### Pruebas unitarias
Validan funciones de negocio, utilidades y lógica de clasificación de noticias.

### Pruebas funcionales
Validan endpoints del API REST, restricciones de roles, gestión de alertas, notificaciones y carga básica del sistema.

### Pruebas de integración
Validan la interacción entre backend, worker, almacenamiento en memoria y Elasticsearch.

### Pruebas manuales
Cubren la interfaz y los escenarios exigidos explícitamente en el enunciado.

## Ejecución

```bash
./scripts/test.sh
```

## Casos mínimos a automatizar

- healthcheck del backend
- autenticación básica
- creación y consulta de usuarios
- creación y consulta de alertas
- consulta de fuentes RSS configuradas
- generación de documentación sin errores

## Casos manuales a demostrar

- creación de usuario y verificación por correo
- restricción de permisos del lector
- recepción de notificaciones en buzón
- visualización de nubes de palabras
- visualización de estadísticas globales
- cambio de idioma de la interfaz

## Evidencias esperadas

- salida correcta del pipeline CI
- logs de docker compose
- disponibilidad de Swagger/OpenAPI
- capturas o demo funcional durante la defensa
