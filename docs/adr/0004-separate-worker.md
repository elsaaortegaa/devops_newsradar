# ADR-0004: Separación del worker

## Estado
Aceptado

## Contexto
La lectura continua de RSS no debe bloquear la API web.

## Decisión
Separar el procesamiento periódico en un worker independiente.

## Consecuencias
- mejor aislamiento de responsabilidades
- despliegue ligeramente más complejo
