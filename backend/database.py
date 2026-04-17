import sqlite3
import os
from Crypto.Hash import SHA256

def hash_password(password):
    h = SHA256.new()
    h.update(password.encode())
    return h.hexdigest()

def conectar():
    # Buscamos la variable de entorno, si no existe, usamos el archivo local
    db_path = os.getenv("DB_PATH", "newsradar.db")
    return sqlite3.connect(db_path)

def inicializar_db():
    conn = conectar()
    cursor = conn.cursor()
    # Tabla de Alertas
    cursor.execute('''CREATE TABLE IF NOT EXISTS alertas 
                      (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                       nombre TEXT, keyword TEXT, categoria TEXT, user TEXT, UNIQUE(keyword, categoria, user))''')
    # Tabla de Noticias Almacenadas
    cursor.execute('''CREATE TABLE IF NOT EXISTS noticias 
                      (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                       titulo TEXT, link TEXT, categoria TEXT, resumen TEXT)''')
    # Tabla de Usuarios
    cursor.execute('''CREATE TABLE IF NOT EXISTS usuarios 
                      (user TEXT PRIMARY KEY, password TEXT, rol TEXT, email TEXT)''')
    
    # Usuario por defecto
    cursor.execute("INSERT OR IGNORE INTO usuarios VALUES ('admin', ?, 'gestor', 'admin@example.com')", (hash_password("123"),))
    conn.commit()
    conn.close()

def guardar_alerta_db(nombre, keyword, categoria, user):
    conn = conectar()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO alertas (nombre, keyword, categoria, user) VALUES (?, ?, ?, ?)", 
                    (nombre, keyword, categoria, user))
        conn.commit()
        return True
    except sqlite3.IntegrityError: #Si ya existe la alerta
        return False
    finally:
        conn.close()

def guardar_noticia_db(titulo, link, categoria, resumen):
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO noticias (titulo, link, categoria, resumen) VALUES (?, ?, ?, ?)", 
                   (titulo, link, categoria, resumen))
    conn.commit()
    conn.close()

def guardar_usuario(user, password, rol, email):
    conn = conectar()
    cursor = conn.cursor()

    cursor.execute(
        "INSERT INTO usuarios (user, password, rol, email) VALUES (?, ?, ?, ?)",
        (user, password, rol, email)
    )

    conn.commit()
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