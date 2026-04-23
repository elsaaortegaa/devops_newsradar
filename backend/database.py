import sqlite3
import os
from Crypto.Hash import SHA256

def conectar():
    # Buscamos la variable de entorno, si no existe, usamos el archivo local
    db_path = os.getenv("DB_PATH", "newsradar.db")
    return sqlite3.connect(db_path)

def hash_interno(password):
    h = SHA256.new()
    h.update(password.encode())
    return h.hexdigest()

def inicializar_db():
    conn = conectar()
    cursor = conn.cursor()
    # Tabla de Alertas
    cursor.execute('''CREATE TABLE IF NOT EXISTS alertas 
                      (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                       nombre TEXT, keyword TEXT, categoria TEXT, user TEXT, frecuencia TEXT DEFAULT 'DIARIA')''')
    # Tabla de Fuentes RSS
    cursor.execute('''CREATE TABLE IF NOT EXISTS fuentes 
                      (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                       url TEXT UNIQUE, categoria TEXT)''')
    # Tabla de Noticias Almacenadas
    cursor.execute('''CREATE TABLE IF NOT EXISTS noticias 
                      (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                       titulo TEXT, link TEXT UNIQUE, categoria TEXT, resumen TEXT,
                       fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    # Tabla de Usuarios
    cursor.execute('''CREATE TABLE IF NOT EXISTS usuarios 
                   (user TEXT PRIMARY KEY, password TEXT, rol TEXT, email TEXT)''')

    # Migración: Asegura que todas las columnas existan
    cursor.execute("PRAGMA table_info(noticias)")
    columnas_noticias = [col[1] for col in cursor.fetchall()]
    if "fecha" not in columnas_noticias:
        cursor.execute("ALTER TABLE noticias ADD COLUMN fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP")

    cursor.execute("PRAGMA table_info(usuarios)")
    columnas = [col[1] for col in cursor.fetchall()]
    if "nombre" not in columnas:
        cursor.execute("ALTER TABLE usuarios ADD COLUMN nombre TEXT DEFAULT ''")
    if "rol" not in columnas:
        cursor.execute("ALTER TABLE usuarios ADD COLUMN rol TEXT DEFAULT 'investigador'")
    if "apellidos" not in columnas:
        cursor.execute("ALTER TABLE usuarios ADD COLUMN apellidos TEXT DEFAULT ''")
    if "organizacion" not in columnas:
        cursor.execute("ALTER TABLE usuarios ADD COLUMN organizacion TEXT DEFAULT ''")

    # Migración para alertas
    cursor.execute("PRAGMA table_info(alertas)")
    if "user" not in [col[1] for col in cursor.fetchall()]:
        cursor.execute("ALTER TABLE alertas ADD COLUMN user TEXT DEFAULT 'gestor'")
    
    cursor.execute("PRAGMA table_info(alertas)")
    if "frecuencia" not in [col[1] for col in cursor.fetchall()]:
        cursor.execute("ALTER TABLE alertas ADD COLUMN frecuencia TEXT DEFAULT 'DIARIA'")

    
    # Usuario por defecto
    gestor_pass = hash_interno('123')
    cursor.execute("INSERT OR IGNORE INTO usuarios (user, password, rol, email, nombre, apellidos, organizacion) VALUES ('gestor', ?, 'gestor', 'gestor@example.com', 'Gestor', 'Sistema', 'NewsRadar')", (gestor_pass,))
    
    # Fuentes por defecto
    fuentes_iniciales = [
        ("https://www.rtve.es/rss/noticias.xml", "GENERAL"),
        ("https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/portada", "TECNOLOGIA"),
        ("https://www.abc.es/rss/2.0/portada/", "POLITICA"),
        ("https://rss.elconfidencial.com/portada.xml", "ECONOMIA"),
        ("https://www.marca.com/rss/portada.xml", "DEPORTE"),
        ("https://www.esdiario.com/rss/general.xml", "POLITICA"),
        ("https://www.antena3.com/rss/noticias.xml", "SOCIEDAD"),
        ("https://www.lamoncloa.gob.es/servicios/rss/rss.aspx", "POLITICA")
    ]
    cursor.executemany("INSERT OR IGNORE INTO fuentes (url, categoria) VALUES (?, ?)", fuentes_iniciales)

    cursor.execute('''CREATE TABLE IF NOT EXISTS notificaciones 
                    (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                    user TEXT, 
                    asunto TEXT, 
                    cuerpo TEXT, 
                    fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')

    conn.commit()
    conn.close()

def guardar_alerta_db(nombre, keyword, categoria, user="gestor", frecuencia="DIARIA"):
    conn = conectar()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO alertas (nombre, keyword, categoria, user, frecuencia) VALUES (?, ?, ?, ?, ?)", 
                       (nombre, keyword, categoria, user, frecuencia))
        conn.commit()
    finally:
        conn.close()

def eliminar_alerta_db(alerta_id):
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM alertas WHERE id=?", (alerta_id,))
    conn.commit()
    conn.close()

def obtener_alertas(user):
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("SELECT id, nombre, keyword, categoria, frecuencia FROM alertas WHERE user=?", (user,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def guardar_noticia_db(titulo, link, categoria, resumen):
    conn = conectar()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT OR IGNORE INTO noticias (titulo, link, categoria, resumen) VALUES (?, ?, ?, ?)", 
                       (titulo, link, categoria, resumen.strip()))
        conn.commit()
    finally:
        conn.close()

def obtener_fuentes_db():
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("SELECT id, url, categoria FROM fuentes")
    rows = cursor.fetchall()
    conn.close()
    return rows

def guardar_fuente_db(url, categoria="general"):
    conn = conectar()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT OR IGNORE INTO fuentes (url, categoria) VALUES (?, ?)", (url, categoria))
        conn.commit()
    finally:
        conn.close()

def obtener_noticias():
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM noticias ORDER BY id DESC LIMIT 50")
    rows = cursor.fetchall()
    conn.close()
    return rows

def guardar_notificacion_db(user, asunto, cuerpo):
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO notificaciones (user, asunto, cuerpo) VALUES (?, ?, ?)", 
        (user, asunto, cuerpo)
    )
    conn.commit()
    conn.close()

def guardar_usuario(user, password, rol, email, nombre="", apellidos="", organizacion=""):
    conn = conectar()
    cursor = conn.cursor()

    cursor.execute(
        "INSERT INTO usuarios (user, password, rol, email, nombre, apellidos, organizacion) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (user, password, rol, email, nombre, apellidos, organizacion)
    )

    conn.commit()
    conn.close()

def actualizar_usuario_completo(old_user, nuevo_user, nombre, apellidos, organizacion, email):
    conn = conectar()
    cursor = conn.cursor()
    try:
        # Actualizamos el usuario (incluyendo el ID de login si ha cambiado)
        cursor.execute(
            "UPDATE usuarios SET user=?, nombre=?, apellidos=?, organizacion=?, email=? WHERE user=?",
            (nuevo_user, nombre, apellidos, organizacion, email, old_user)
        )
        # Actualizamos las alertas para que sigan perteneciendo al usuario
        cursor.execute(
            "UPDATE alertas SET user=? WHERE user=?",
            (nuevo_user, old_user)
        )
        conn.commit()
    finally:
        conn.close()

def actualizar_email(user, nuevo_email):
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("UPDATE usuarios SET email=? WHERE user=?", (nuevo_email, user))
    conn.commit()
    conn.close()

def actualizar_password(user, nueva_password_hash):
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("UPDATE usuarios SET password=? WHERE user=?", (nueva_password_hash, user))
    conn.commit()
    conn.close()

def eliminar_usuario(user):
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM usuarios WHERE user=?", (user,))
    conn.commit()
    conn.close()