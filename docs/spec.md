# Requisitos del Sistema: NEWSRADAR

Este documento detalla los requisitos funcionales y no funcionales del proyecto NEWSRADAR, un sistema de recolección y filtrado de noticias basado en fuentes RSS.

## 1. Requisitos Funcionales (RF)

Los requisitos funcionales describen lo que el sistema debe hacer y las características que el usuario podrá utilizar.

* **RF1 - Gestión de Alertas:** El sistema debe permitir al usuario configurar alertas de noticias personalizadas.
    * Cada alerta debe incluir obligatoriamente: un Nombre de la alerta, una Palabra clave (Descriptor) y una Categoría.
* **RF2 - Recolección y Filtrado (Motor RSS):** El sistema debe contar con un motor de búsqueda (`rss_engine.py`) que recolecte noticias automáticamente desde fuentes RSS, como RTVE y El País.
    * El motor debe filtrar las noticias basándose en el "Descriptor" configurado en la alerta y clasificarlas bajo la "Categoría" elegida.
* **RF3 - Visualización en Dashboard:** El sistema debe mostrar un Dashboard (interfaz gráfica) donde las noticias recolectadas se presenten visualmente en formato de "tarjetas".

---

## 2. Requisitos No Funcionales (RNF)

Los requisitos no funcionales definen cómo debe operar el sistema (rendimiento, arquitectura, tecnologías).

* **RNF1 - Persistencia de Datos:** El sistema utilizará SQLite como base de datos para garantizar la persistencia real de las alertas y noticias. No se requerirá un servidor de base de datos externo.
* **RNF2 - Arquitectura Contenerizada:** El entorno de ejecución debe estar orquestado mediante Docker Compose, separando el sistema en al menos dos servicios independientes: `frontend` y `backend`.
* **RNF3 - Interfaz de Programación (API):** El backend debe estar desarrollado en Python y servido mediante Uvicorn en el puerto 8000.
* **RNF4 - Documentación del Proyecto:** La documentación técnica debe estar construida como un sitio estático utilizando MkDocs y el tema `material`.

---

## 3. Criterios de Aceptación / Tests de Validación

Para dar por válido el funcionamiento del sistema, se deben cumplir con éxito los siguientes escenarios de prueba predefinidos:

### Prueba 1: Éxito Seguro (Volumen de datos)
* **Configuración:** Alerta con nombre "Seguimiento Nacional", descriptor "España", categoría "Política".
* **Criterio de aceptación:** El Dashboard debe llenarse de numerosas tarjetas de noticias al ser una palabra muy común en las fuentes RSS (RTVE, El País).

### Prueba 2: Radar Tecnológico (Clasificación)
* **Configuración:** Alerta con nombre "Radar Tecnológico", descriptor "IA" (o Google), categoría "Ciencia y Tecnología".
* **Criterio de aceptación:** Las noticias recolectadas deben estar correctamente clasificadas bajo la categoría de Ciencia y Tecnología.

### Prueba 3: Monitor de Economía (Filtrado específico)
* **Configuración:** Alerta con nombre "Monitor de Vivienda", descriptor "Vivienda", categoría "Economía, negocios y finanzas".
* **Criterio de aceptación:** El sistema debe demostrar su capacidad de filtrar noticias recurrentes sobre un tema económico específico.