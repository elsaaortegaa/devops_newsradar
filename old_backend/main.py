from fastapi import FastAPI, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from fastapi.staticfiles import StaticFiles
from fastapi import HTTPException 
from Crypto.Hash import SHA256
from enum import Enum
from database import conectar

import os
import sqlite3

from rss_engine import procesar_rss_y_clasificar
from database import inicializar_db, guardar_alerta_db, guardar_usuario, actualizar_email, actualizar_password, eliminar_usuario, actualizar_usuario_completo, obtener_alertas, obtener_noticias, eliminar_alerta_db, obtener_fuentes_db, guardar_fuente_db
from notifications import enviar_notificacion_simulada

def hash_password(password):
    h = SHA256.new()
    h.update(password.encode())
    return h.hexdigest()

app = FastAPI(
    title="NewsRadar API",
    description="API para el sistema de monitorización de noticias con soporte para Swagger UI",
    version="1.0.0",
    openapi_tags=[
        {"name": "Auth", "description": "Gestión de usuarios y sesiones"},
        {"name": "Alertas", "description": "Configuración de alertas personalizadas"},
        {"name": "Fuentes", "description": "Gestión de canales RSS monitorizados"},
        {"name": "Charts", "description": "Endpoints para visualización de datos y analítica"}
    ]
)

inicializar_db()

# Configuración de CORS para evitar bloqueos del navegador
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class CategoriaIPTC(str, Enum):
    artes_cultura = "Artes, cultura, entretenimiento y medios"
    catastrofes = "Catástrofes y accidentes"
    ciencia_tecnologia = "Ciencia y tecnología"
    conflicto = "Conflicto, guerra y paz"
    deporte = "Deporte"
    crimen = "Crimen, ley y justicia"
    economia = "Economía, negocios y finanzas"
    educacion = "Educación"
    medioambiente = "Medioambiente"
    salud = "Salud"
    interes_humano = "Interés humano"
    trabajo = "Trabajo"
    estilo_vida = "Estilo de vida y ocio"
    politica = "Política"
    religion = "Religión y creencias"
    sociedad = "Sociedad"
    clima = "Clima y tiempo"

class AlertaSchema(BaseModel):
    nombre: str
    keyword: str
    categoria: str
    frecuencia: str = "DIARIA"
    usar_scraping: bool = False
    user: str = "gestor"

class FuenteSchema(BaseModel):
    url: str


class LoginSchema(BaseModel):
    user: str
    password: str

class RegisterSchema(BaseModel):
    user: str
    password: str
    email: str
    rol: str = "gestor"
    nombre: str = ""
    apellidos: str = ""
    organizacion: str = ""

class PerfilUpdateSchema(BaseModel):
    user: str
    nuevo_user: str = ""
    nombre: str = ""
    apellidos: str = ""
    organizacion: str = ""
    email: str = ""

class CambiarEmailSchema(BaseModel):
    user: str
    password: str
    nuevo_email: str

class CambiarPasswordSchema(BaseModel):
    user: str
    password_actual: str
    nueva_password: str

# --- RUTAS DE LA API ---

@app.get("/fuentes", tags=["Fuentes"])
def listar_fuentes():
    f_db = obtener_fuentes_db()
    return {"fuentes": [{"url": f[1], "categoria": f[2]} for f in f_db]}

@app.post("/fuentes", tags=["Fuentes"])
def añadir_fuente(f: FuenteSchema):
    guardar_fuente_db(f.url, "general")
    return {"status": "ok"}

@app.get("/categorias", tags=["Charts"])
def listar_categorias():
    """Devuelve la lista de categorías únicas de las fuentes RSS configuradas."""
    f_db = obtener_fuentes_db()
    unique_categories = sorted(list(set(f[2].upper() for f in f_db)))
    return {"categorias": unique_categories}

@app.get("/alertas", tags=["Alertas"])
def listar_alertas(user: str):
    return {"alertas": obtener_alertas(user)}

@app.delete("/alertas/{alerta_id}", tags=["Alertas"])
def eliminar_alerta(alerta_id: int):
    eliminar_alerta_db(alerta_id)
    return {"message": "Alerta eliminada"}

@app.get("/noticias", tags=["Charts"])
def listar_noticias():
    return {"noticias": obtener_noticias()}

@app.get("/stats", tags=["Charts"])
def stats():
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM fuentes")
    num_fuentes = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM alertas")
    num_alertas = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM noticias")
    num_noticias = cursor.fetchone()[0]
    conn.close()
    return {
        "fuentes": num_fuentes,
        "noticias": num_noticias,
        "alertas": num_alertas
    }

@app.get("/charts/categories-distribution", tags=["Charts"])
def get_categories_distribution():
    conn = conectar()
    cursor = conn.cursor()
    try:
        # Contamos categorías de la tabla noticias
        cursor.execute("""
            SELECT categoria, COUNT(*) as total 
            FROM noticias 
            GROUP BY categoria 
            ORDER BY total DESC
        """)
        data = cursor.fetchall()
        return [{"categoria": row[0].upper(), "count": row[1]} for row in data]
    finally:
        conn.close()

def tarea_procesar_noticias_fondo(nombre: str, keyword: str, categoria: str, usar_scraping: bool, frecuencia: str, user: str):
    noticias, _ = procesar_rss_y_clasificar(keyword, categoria, usar_scraping, frecuencia)
    enviar_notificacion_simulada(nombre, len(noticias), usuario=user)

@app.post("/alertas")
def crear_alerta(a: AlertaSchema, background_tasks: BackgroundTasks):
    guardar_alerta_db(a.nombre, a.keyword, a.categoria, a.user, a.frecuencia)
    background_tasks.add_task(tarea_procesar_noticias_fondo, a.nombre, a.keyword, a.categoria, a.usar_scraping, a.frecuencia, a.user)
    return {
        "status": "ok",
        "mensaje": "Alerta creada con éxito. Las noticias aparecerán en unos momentos."
    }

@app.post("/auth/login")
def login(data: LoginSchema):
    conn = conectar()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT rol, nombre FROM usuarios WHERE user=? AND password=?",
        (data.user, hash_password(data.password))
    )

    result = cursor.fetchone()
    conn.close()

    if result:
        return {
            "access_token": "fake-token",
            "role": result[0],
            "user": data.user,
            "nombre": result[1] or data.user
        }

    return {"error": "Credenciales incorrectas"}

@app.get("/auth/profile/{username}")
def get_profile(username: str):
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("SELECT user, email, rol, nombre, apellidos, organizacion FROM usuarios WHERE user=?", (username,))
    result = cursor.fetchone()
    conn.close()
    if result:
        return {
            "user": result[0],
            "email": result[1] or "",
            "rol": result[2],
            "nombre": result[3] or "",
            "apellidos": result[4] or "",
            "organizacion": result[5] or ""
        }
    raise HTTPException(status_code=404, detail="Usuario no encontrado")

@app.put("/auth/profile")
def update_profile(data: PerfilUpdateSchema):
    nuevo_username = data.nuevo_user if data.nuevo_user else data.user
    actualizar_usuario_completo(data.user, nuevo_username, data.nombre, data.apellidos, data.organizacion, data.email)
    return {
        "message": "Perfil actualizado correctamente",
        "nuevo_user": nuevo_username
    }

@app.post("/auth/register")
def register(data: RegisterSchema):
    conn = conectar()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM usuarios WHERE user=?", (data.user,))
    existe = cursor.fetchone()
    conn.close()
    
    if existe:
        raise HTTPException(status_code=400, detail="El usuario ya existe")

    guardar_usuario(data.user, hash_password(data.password), data.rol, data.email, data.nombre, data.apellidos, data.organizacion)
    return {"message": "Usuario creado correctamente"}

@app.post("/auth/reset-password")
def reset_password(data: LoginSchema):
    conn = conectar()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM usuarios WHERE user=?", (data.user,))
    user = cursor.fetchone()

    if not user:
        conn.close()
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    nueva_hash = hash_password(data.password)

    cursor.execute(
        "UPDATE usuarios SET password=? WHERE user=?",
        (nueva_hash, data.user)
    )

    conn.commit()
    conn.close()

    return {"message": "Contraseña actualizada"}


@app.patch("/auth/change-email")
def change_email(data: CambiarEmailSchema):
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT user FROM usuarios WHERE user=? AND password=?",
        (data.user, hash_password(data.password))
    )
    if not cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=401, detail="Credenciales incorrectas")
    conn.close()
    actualizar_email(data.user, data.nuevo_email)
    return {"message": "Email actualizado correctamente"}

@app.patch("/auth/change-password")
def change_password(data: CambiarPasswordSchema):
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT user FROM usuarios WHERE user=? AND password=?",
        (data.user, hash_password(data.password_actual))
    )
    if not cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=401, detail="Contraseña actual incorrecta")
    conn.close()
    actualizar_password(data.user, hash_password(data.nueva_password))
    return {"message": "Contraseña actualizada correctamente"}

@app.delete("/auth/delete-account")
def delete_account(data: LoginSchema):
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT user FROM usuarios WHERE user=? AND password=?",
        (data.user, hash_password(data.password))
    )
    if not cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=401, detail="Credenciales incorrectas")
    conn.close()
    eliminar_usuario(data.user)
    return {"message": "Cuenta eliminada correctamente"}

@app.get("/notificaciones/{user}")
def obtener_notificaciones(user: str):
    conn = conectar()
    cursor = conn.cursor()
    print(f"API: El usuario '{user}' está solicitando sus notificaciones.", flush=True)
    cursor.execute("SELECT asunto, cuerpo, fecha FROM notificaciones WHERE user=? ORDER BY fecha DESC", (user,))
    res = cursor.fetchall()
    conn.close()
    print(f"API: Se han encontrado {len(res)} notificaciones en la DB para el usuario '{user}'", flush=True)
    return [{"asunto": r[0], "cuerpo": r[1], "fecha": r[2]} for r in res]

frontend_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))
app.mount("/", StaticFiles(directory=frontend_path, html=True), name="frontend")