from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from database import inicializar_db, guardar_alerta_db
from rss_engine import procesar_rss_y_clasificar
from notifications import enviar_notificacion_simulada
from fastapi.staticfiles import StaticFiles
import os

app = FastAPI()

# 1. Inicializar DB
inicializar_db()

# 2. CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class AlertaSchema(BaseModel):
    nombre: str
    keyword: str
    categoria: str

# --- IMPORTANTE: LAS RUTAS DE LA API VAN ANTES QUE EL MOUNT ---

@app.get("/stats")
def stats():
    return {"status": "online", "mensaje": "Backend operativo"}

@app.post("/alertas")
def crear_alerta(a: AlertaSchema):
    guardar_alerta_db(a.nombre, a.keyword, a.categoria)
    noticias = procesar_rss_y_clasificar(a.keyword, a.categoria)
    enviar_notificacion_simulada(a.nombre, len(noticias))
    return {"status": "ok", "noticias_detectadas": noticias}


# Obtenemos la ruta absoluta de la carpeta frontend
frontend_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))

# Esto solo responderá si ninguna de las rutas de arriba ha coincidido
app.mount("/", StaticFiles(directory=frontend_path, html=True), name="frontend")