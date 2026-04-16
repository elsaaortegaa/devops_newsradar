from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from fastapi.staticfiles import StaticFiles
from fastapi import HTTPException 
from Crypto.Hash import SHA256
from enum import Enum
from database import conectar

import os
import sqlite3

from rss_engine import procesar_rss_y_clasificar, FUENTES
from database import inicializar_db, guardar_alerta_db, guardar_usuario, actualizar_email, actualizar_password, eliminar_usuario, hash_password
from notifications import enviar_notificacion_simulada

def hash_password(password):
    h = SHA256.new()
    h.update(password.encode())
    return h.hexdigest()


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
    usar_scraping: bool = False

class FuenteSchema(BaseModel):
    url: str


class LoginSchema(BaseModel):
    user: str
    password: str

class RegisterSchema(BaseModel):
    user: str
    password: str
    email: str

class CambiarEmailSchema(BaseModel):
    user: str
    password: str
    nuevo_email: str

class CambiarPasswordSchema(BaseModel):
    user: str
    password_actual: str
    nueva_password: str

class ResetPasswordSchema(BaseModel):
    user: str
    email: str
    nueva_password: str

# --- RUTAS DE LA API ---

@app.get("/fuentes")
def listar_fuentes():
    """Devuelve la lista de URLs que el radar está vigilando"""
    return {"fuentes": FUENTES}

@app.post("/fuentes")
def añadir_fuente(f: FuenteSchema):
    """Añade una nueva URL a la monitorización (Figura 10 del proyecto)"""
    if not any(fuente["url"] == f.url for fuente in FUENTES):
        FUENTES.append({"url": f.url, "categoria": "general"})
        return {"status": "ok"}
    return {"status": "error", "mensaje": "La fuente ya existe"}
#hola
@app.post("/alertas")
def crear_alerta(a: AlertaSchema):
    """Procesa la búsqueda usando IA y guarda los resultados"""
    creada = guardar_alerta_db(a.nombre, a.keyword, a.categoria)
    noticias, terminos = procesar_rss_y_clasificar(a.keyword, a.categoria, a.usar_scraping  )
    
    # Objetivo 3: Notificaciones
    enviar_notificacion_simulada(a.nombre, len(noticias))
    
    return {
        "status": "ok", 
        "ya_existia": not creada,
        "noticias_detectadas": noticias, 
        "terminos_ia": terminos
    }

@app.get("/usuarios")
def ver_usuarios():
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM usuarios")
    data = cursor.fetchall()
    conn.close()
    return {"usuarios": data}

@app.post("/auth/login")
def login(data: LoginSchema):
    conn = conectar()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT rol FROM usuarios WHERE user=? AND password=?",
        (data.user, hash_password(data.password))
    )

    result = cursor.fetchone()
    conn.close()

    if result:
        return {
            "access_token": "fake-token",
            "role": result[0]
        }

    return {"error": "Credenciales incorrectas"}

@app.post("/auth/register")
def register(data: RegisterSchema):
    conn = conectar()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM usuarios WHERE user=? OR email=?", (data.user, data.email))
    existe = cursor.fetchone()
    
    if existe:
        conn.close()
        raise HTTPException(status_code=400, detail="El usuario o email ya existen")

    conn.close()

    guardar_usuario(data.user, hash_password(data.password), "usuario", data.email)

    return {"message": "Usuario creado correctamente"}

@app.post("/auth/reset-password")
def reset_password(data: ResetPasswordSchema):
    conn = conectar()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM usuarios WHERE user=? AND email=?", (data.user, data.email))
    user = cursor.fetchone()

    if not user:
        conn.close()
        return {"error": "Usuario o email no encontrado"}

    # Guardar nueva contraseña hasheada
    nueva_hash = hash_password(data.nueva_password)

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

# -------------------------Alertas y notificaciones-------------------------
@app.get("/alertas")
def obtener_alertas():
    conn = conectar()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM alertas")
    alertas = cursor.fetchall()

    conn.close()

    return {"alertas": alertas}

@app.delete("/alertas/{alerta_id}")
def eliminar_alerta(alerta_id: int):
    conn = conectar()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM alertas WHERE id=?", (alerta_id,))
    conn.commit()

    conn.close()

    return {"message": "Alerta eliminada correctamente"}

# --- SERVIDOR DE FRONTEND ---
# Busca la carpeta 'frontend' un nivel arriba
frontend_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))
app.mount("/", StaticFiles(directory=frontend_path, html=True), name="frontend")
# --- Prueba ---

