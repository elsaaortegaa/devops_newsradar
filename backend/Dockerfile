# Dockerfile – NewsRadar Backend
# Basado en la estructura de la plantilla del profesor (newsradar_api2)
FROM python:3.11-slim

WORKDIR /backend

# Instalamos dependencias primero para aprovechar la caché de Docker
COPY app/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiamos el código fuente
COPY app/ ./app/

EXPOSE 8000

# Arrancamos con uvicorn apuntando al módulo app.main
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
