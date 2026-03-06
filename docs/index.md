# NEWSRADAR: Sistema de Monitorización de Noticias
NEWSRADAR es una plataforma avanzada diseñada para la escucha, clasificación y monitorización de canales RSS de medios de comunicación y fuentes oficiales.

1. Descripción
NEWSRADAR permite a los usuarios (Gestores y Lectores) estar al tanto de la actualidad mediante un sistema de alertas personalizadas.

2. Objetivos Principales del Sistema
Objetivo 1: Gestión de Alertas. 
- Definición de descriptores: Capacidad de crear alertas basadas en palabras clave.
- Recomendación de sinónimos: El sistema sugiere términos relacionados para ampliar el espectro de búsqueda.
- Monitorización Continua: Implementación de un proceso (simulado mediante Cron) que revisa periódicamente las fuentes RSS seleccionadas.

Objetivo 2: Clasificación de Información
- Categorización IPTC: Todas las noticias detectadas se clasifican automáticamente siguiendo el estándar IPTC Media Topics.
- Almacenamiento Inteligente: Las noticias que coinciden con los descriptores se guardan en el sistema para su posterior visualización en el Panel de Mando.

3. Guía Rápida de Inicio
Para desplegar el proyecto en un entorno local, sigue estos pasos:

Backend:

Bash
cd backend
pip install -r requirements.txt
python -m uvicorn main:app --reload

Frontend:
Abre el archivo frontend/index.html en cualquier navegador moderno.

Docker (Próximamente):

Bash
docker-compose up --build

Mirar web como pdf
python -m mkdocs serve

4. ¿Qué poner en el campo "Nombre" y "Descriptor"?
Puedes añadir este ejemplo en la documentación:

- Nombre de la Alerta: "Crisis de Semiconductores"

- Descriptor (Keyword): "Chips"

- Sinónimos sugeridos: "Hardware", "TSMC", "Microprocesadores".