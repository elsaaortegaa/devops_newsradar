# NewsRadar - Plataforma Inteligente de Noticias

## Arquitectura del Proyecto
El sistema está compuesto por los siguientes módulos:

*   **Backend (FastAPI):** API REST que gestiona la lógica de negocio, autenticación, usuarios, alertas y persistencia.
*   **Frontend:** Interfaz web intuitiva para que los usuarios gestionen sus alertas y visualicen noticias y estadísticas.
*   **Worker:** Procesador en segundo plano encargado de la lectura periódica de feeds RSS y la ejecución de reglas de filtrado.
*   **Almacenamiento:** Gestión de datos mediante SQLite (persistente en volumen) y soporte para indexación avanzada con Elasticsearch.


---

## Guía de Inicio Rápido con Docker

La forma recomendada de ejecutar NewsRadar es utilizando Docker Compose para garantizar un entorno idéntico al de producción.

### Instalación de dependencias

```bash
pip install mkdocs mkdocs-material
pip install requests

cd .\backend\app\
pip install -r requirements.txt
```

### Levantar el sistema completo

```bash
# Construir imágenes y levantar servicios en segundo plano
docker compose up --build -d
```

### Detener el sistema
```bash
# Detener contenedores
docker compose down

# Detener y eliminar volúmenes (limpia la base de datos)
docker compose down --volumes
```

### Ver logs de ejecución
```bash
docker compose logs -f backend
```

---

## Desarrollo Local

Si prefieres ejecutar el backend sin Docker para desarrollo rápido:

1. Accede a la carpeta del backend: `cd backend`
2. Crea un entorno virtual e instala dependencias:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # En Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. Lanza el servidor con recarga automática:
   ```bash
   python -m uvicorn app.main:app --reload --port 8000
   ```

---

## Pruebas (Tests)

### Pruebas Unitarias (UTs)
Para ejecutar los tests unitarios del backend:
```bash
pip install fastapi uvicorn "pydantic[email]" pytest pytest-cov httpx requests anyio
python -m pytest tests/ -v
```

---

## Documentación
El proyecto utiliza **MkDocs** para la documentación técnica:
```bash
pip install mkdocs mkdocs-material
mkdocs serve
```