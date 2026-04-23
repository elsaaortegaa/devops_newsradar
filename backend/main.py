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

#-- mail verificación
import uuid
import smtplib
from email.mime.text import MIMEText
reset_tokens = {}

def enviar_email(destinatario, link):
    remitente = "tucuenta@gmail.com"
    password = "Copia tu password generado en el siguiente enlace"#https://myaccount.google.com/apppasswords

    mensaje = MIMEText(f"Pulsa aquí para confirmar el cambio de contraseña:\n{link}")
    mensaje["Subject"] = "Cambio de contraseña NEWSRADAR"
    mensaje["From"] = remitente
    mensaje["To"] = destinatario

    servidor = smtplib.SMTP("smtp.gmail.com", 587)
    servidor.starttls()
    servidor.login(remitente, password)
    servidor.send_message(mensaje)
    servidor.quit()
#-- mail verificación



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

<<<<<<< HEAD
from enum import Enum

=======
>>>>>>> conexion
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
<<<<<<< HEAD
    categoria: CategoriaIPTC  #  validado
=======
    categoria: str
<<<<<<< HEAD
    user: str 
    usar_scraping: bool = False
>>>>>>> conexion
=======
    frecuencia: str = "DIARIA"
    usar_scraping: bool = False
    user: str = "gestor"
>>>>>>> conexion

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

class ResetPasswordSchema(BaseModel):
    user: str
    email: str
    nueva_password: str

# --- RUTAS DE LA API ---

@app.get("/fuentes")
def listar_fuentes():
    """Devuelve la lista de URLs que el radar está vigilando"""
    f_db = obtener_fuentes_db()
    return {"fuentes": [{"url": f[1], "categoria": f[2]} for f in f_db]}

@app.post("/fuentes")
def añadir_fuente(f: FuenteSchema):
    """Añade una nueva URL a la monitorización (Figura 10 del proyecto)"""
    guardar_fuente_db(f.url, "general")
    return {"status": "ok"}

@app.get("/categorias")
def listar_categorias():
    """Devuelve la lista de categorías únicas de las fuentes RSS configuradas."""
    f_db = obtener_fuentes_db()
    unique_categories = sorted(list(set(f[2].upper() for f in f_db)))
    return {"categorias": unique_categories}

@app.get("/alertas")
def listar_alertas(user: str):
    return {"alertas": obtener_alertas(user)}

@app.delete("/alertas/{alerta_id}")
def eliminar_alerta(alerta_id: int):
    eliminar_alerta_db(alerta_id)
    return {"message": "Alerta eliminada"}

@app.get("/noticias")
def listar_noticias():
    return {"noticias": obtener_noticias()}

@app.get("/stats")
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

def tarea_procesar_noticias_fondo(nombre: str, keyword: str, categoria: str, usar_scraping: bool, frecuencia: str): # Añadimos frecuencia
    """Función para procesar RSS en segundo plano sin bloquear la API"""
    noticias, _ = procesar_rss_y_clasificar(keyword, categoria, usar_scraping, frecuencia) # Pasamos frecuencia
    enviar_notificacion_simulada(nombre, len(noticias))

@app.post("/alertas")
<<<<<<< HEAD
def crear_alerta(a: AlertaSchema):
    """Procesa la búsqueda usando IA y guarda los resultados"""
    creada = guardar_alerta_db(a.nombre, a.keyword, a.categoria, a.user)
    noticias, terminos = procesar_rss_y_clasificar(a.keyword, a.categoria, a.usar_scraping  )
    
    # Objetivo 3: Notificaciones
    enviar_notificacion_simulada(a.nombre, len(noticias))
    
    return {
        "status": "ok", 
        "ya_existia": not creada,
        "noticias_detectadas": noticias, 
        "terminos_ia": terminos
=======
def crear_alerta(a: AlertaSchema, background_tasks: BackgroundTasks):
    """Guarda la alerta y delega la búsqueda pesada a una tarea de fondo"""
    guardar_alerta_db(a.nombre, a.keyword, a.categoria, a.user, a.frecuencia) # Guardamos frecuencia

    # Añadimos la tarea pesada al background
    background_tasks.add_task(tarea_procesar_noticias_fondo, a.nombre, a.keyword, a.categoria, a.usar_scraping, a.frecuencia) # Pasamos frecuencia
    
    return {
        "status": "ok",
        "mensaje": "Alerta creada con éxito. Las noticias aparecerán en unos momentos."
>>>>>>> conexion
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

@app.get("/auth/perfil/{username}") # Alias para compatibilidad con el log del frontend
@app.get("/auth/profile/{username}")
def get_profile(username: str):
    """Devuelve la información completa de un usuario para su perfil"""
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
    """Actualiza los datos del perfil del usuario"""
    # Si nuevo_user está vacío, mantenemos el actual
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
<<<<<<< HEAD

    cursor.execute("SELECT * FROM usuarios WHERE user=? OR email=?", (data.user, data.email))
    existe = cursor.fetchone()
    
    if existe:
        conn.close()
        raise HTTPException(status_code=400, detail="El usuario o email ya existen")
=======
    
    cursor.execute("SELECT * FROM usuarios WHERE user=?", (data.user,))
    existe = cursor.fetchone()
    conn.close()
    
    if existe:
        raise HTTPException(status_code=400, detail="El usuario ya existe")
>>>>>>> conexion

    guardar_usuario(data.user, hash_password(data.password), data.rol, data.email, data.nombre, data.apellidos, data.organizacion)

    return {"message": "Usuario creado correctamente"}

@app.post("/auth/reset-password")
def reset_password(data: ResetPasswordSchema):
    conn = conectar()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM usuarios WHERE user=? AND email=?", (data.user, data.email))
    user = cursor.fetchone()

    if not user:
        conn.close()
<<<<<<< HEAD
        return {"error": "Usuario o email no encontrado"}
    
=======
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    # Guardar nueva contraseña hasheada
    nueva_hash = hash_password(data.password)

    cursor.execute(
        "UPDATE usuarios SET password=? WHERE user=?",
        (nueva_hash, data.user)
    )

    conn.commit()
>>>>>>> conexion
    conn.close()
    # Generar token único
    token = str(uuid.uuid4())

    # Guardar temporalmente
    reset_tokens[token] = {
        "user": data.user,
        "password": hash_password(data.nueva_password)
    }

    # Crear link
    link = f"http://127.0.0.1:8000/auth/confirm-reset?token={token}"

    # Enviar email
    enviar_email(data.email, link)

    return {"message": "Revisa tu email para confirmar el cambio"}

@app.get("/auth/confirm-reset")
def confirmar_reset(token: str):
    data = reset_tokens.get(token)

    if not data:
        return {"error": "Token inválido"}

    actualizar_password(data["user"], data["password"])

    # eliminar token (para que no se reutilice)
    del reset_tokens[token]

    return {"message": "Contraseña actualizada correctamente. Ya puedes iniciar sesión."}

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
def obtener_alertas(user: str):
    conn = conectar()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM alertas WHERE user=?", (user,))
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

