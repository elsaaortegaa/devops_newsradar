# ADR-0003: Almacenamiento en memoria en el backend

## Estado
Aceptado

## Contexto
El proyecto requiere persistencia de entidades (usuarios, alertas, fuentes, noticias, notificaciones) en un entorno académico donde la sencillez y la portabilidad son prioritarias. Se valoraron SQLite y estructuras de datos en memoria.

## Decisión
Usar diccionarios y listas Python en memoria dentro del proceso backend como almacenamiento principal durante la sesión activa. El sistema se inicializa al arrancar con datos por defecto: 17 categorías IPTC, roles predefinidos (admin, gestor_newsradar, lector) y fuentes RSS predeterminadas.

## Consecuencias
- despliegue sin dependencias externas de base de datos
- máxima portabilidad dentro del contenedor
- inicialización rápida con datos semilla al arrancar
- los datos no persisten entre reinicios del contenedor (aceptable para entorno académico de demostración)
