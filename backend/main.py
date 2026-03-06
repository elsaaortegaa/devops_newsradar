from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from fastapi.staticfiles import StaticFiles
import os

# Importamos la lógica de nuestros módulos
from rss_engine import procesar_rss_y_clasificar, FUENTES
from database import inicializar_db, guardar_alerta_db
from notifications import enviar_notificacion_simulada

app = FastAPI(title="NewsRadar API")

# Inicializar la base de datos SQLite al arrancar
inicializar_db()

# Configuración de CORS para evitar bloqueos del navegador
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

# --- RUTAS DE LA API ---

@app.get("/fuentes")
def listar_fuentes():
    """Devuelve la lista de URLs que el radar está vigilando"""
    return {"fuentes": FUENTES}

@app.post("/fuentes")
def añadir_fuente(f: FuenteSchema):
    """Añade una nueva URL a la monitorización (Figura 10 del proyecto)"""
    if f.url not in FUENTES:
        FUENTES.append(f.url)
        return {"status": "ok"}
    return {"status": "error", "mensaje": "La fuente ya existe"}

@app.post("/alertas")
def crear_alerta(a: AlertaSchema):
    """Procesa la búsqueda usando IA y guarda los resultados"""
    guardar_alerta_db(a.nombre, a.keyword, a.categoria)
    noticias, terminos = procesar_rss_y_clasificar(a.keyword, a.categoria)
    
    # Objetivo 3: Notificaciones
    enviar_notificacion_simulada(a.nombre, len(noticias))
    
    return {
        "status": "ok", 
        "noticias_detectadas": noticias, 
        "terminos_ia": terminos
    }

# --- SERVIDOR DE FRONTEND ---
# Busca la carpeta 'frontend' un nivel arriba
frontend_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))
app.mount("/", StaticFiles(directory=frontend_path, html=True), name="frontend")