from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from fastapi.staticfiles import StaticFiles
import os

# Importamos la lógica de otros archivos
from rss_engine import procesar_rss_y_clasificar, FUENTES
from database import inicializar_db, guardar_alerta_db
from notifications import enviar_notificacion_simulada

app = FastAPI()

# Inicializar base de datos
inicializar_db()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class AlertaSchema(BaseModel):
    nombre: str
    keyword: str
    categoria: str

class FuenteSchema(BaseModel):
    url: str

@app.post("/alertas")
def crear_alerta(a: AlertaSchema):
    # Objetivo 1 y 2: Búsqueda con IA y persistencia
    guardar_alerta_db(a.nombre, a.keyword, a.categoria)
    noticias, terminos = procesar_rss_y_clasificar(a.keyword, a.categoria)
    
    # Objetivo 3: Notificaciones
    enviar_notificacion_simulada(a.nombre, len(noticias))
    
    return {
        "status": "ok", 
        "noticias_detectadas": noticias, 
        "terminos_ia": terminos
    }

@app.post("/fuentes")
def añadir_fuente(f: FuenteSchema):
    # Gestión de Canales RSS (Figura 10)
    if f.url not in FUENTES:
        FUENTES.append(f.url)
        return {"status": "ok"}
    return {"status": "error", "mensaje": "La fuente ya existe"}

# IMPORTANTE: Servir el frontend al final
frontend_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))
app.mount("/", StaticFiles(directory=frontend_path, html=True), name="frontend")