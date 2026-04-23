import time
import os
from elasticsearch import Elasticsearch
from database import conectar, obtener_fuentes_db, guardar_notificacion_db
from rss_engine import procesar_rss_y_clasificar, procesar_todas_las_fuentes_general
from notifications import enviar_notificacion_simulada

# Conexión a Elasticsearch mediante variable de entorno (por defecto localhost)
ES_HOST = os.getenv("ES_HOST", "http://localhost:9200")
es = Elasticsearch(
    ES_HOST,
    request_timeout=5,
    headers={"Accept": "application/vnd.elasticsearch+json; compatible-with=8"}
)

def setup_elasticsearch():
    listo = False
    print("Worker: Verificando conexión con Elasticsearch para el motor de búsqueda...", flush=True)
    
    for i in range(1, 31):
        try:
            if es.ping():
                print(f"¡Elasticsearch está listo y conectado! (Intento {i})", flush=True)
                listo = True
                break
        except Exception:
            pass
        print(f"Worker: Elasticsearch no disponible, reintentando... ({i}/30)", flush=True)
        time.sleep(5)
        
    if not listo:
        print("ALERTA: Elasticsearch no disponible. Las alertas por búsqueda no se indexarán, pero el Dashboard seguirá funcionando.", flush=True)
        return
        
    index_name = "noticias"

    mapping = {
        "mappings": {
            "properties": {
                "titulo": {"type": "text", "analyzer": "spanish"},
                "link": {"type": "keyword"}, # Keyword asegura que la URL no se parta en trozos
                "categoria": {"type": "keyword"},
                "resumen": {"type": "text", "analyzer": "spanish"},
                "fecha": {"type": "date"}
            }
        }
    }
    
    if not es.indices.exists(index=index_name):
        es.indices.create(index=index_name, mappings=mapping["mappings"])
        print(f"Worker: Índice '{index_name}' creado.", flush=True)

def run_worker():
    print("Iniciando Worker en segundo plano...", flush=True)
    setup_elasticsearch()

    while True:
        print("Worker: Iniciando ciclo de procesamiento de noticias generales...", flush=True)
        try:
            procesar_todas_las_fuentes_general(usar_scraping=False)
            print("Worker: Base de datos SQLite actualizada.", flush=True)
        except Exception as e:
            print(f"Error recolectando noticias generales: {e}", flush=True)

        print("Worker: Consultando alertas activas...")
        conn = conectar()
        cursor = conn.cursor()
        cursor.execute("SELECT nombre, keyword, categoria, user FROM alertas")
        alertas = cursor.fetchall()
        conn.close()

        for alerta in alertas:
            nombre, keyword, categoria, user_alerta = alerta 
            
            if not user_alerta:
                user_alerta = "gestor"
            
            print(f"-> Procesando alerta: {nombre} para el usuario {user_alerta}", flush=True)
            noticias_alerta, _ = procesar_rss_y_clasificar(keyword, categoria, usar_scraping=False, frecuencia_alerta="DIARIA")

            if noticias_alerta:
                for noticia_item in noticias_alerta:
                    try:
                        es.index(index="noticias", id=noticia_item["link"], document=noticia_item)
                    except Exception as e:
                        print(f"   Error al indexar: {e}", flush=True)
                
                enviar_notificacion_simulada(nombre, len(noticias_alerta), usuario=user_alerta)
                
                print(f"   Guardadas {len(noticias_alerta)} noticias y notificación enviada.", flush=True)
            else:
                print(f"   No hay noticias nuevas para '{nombre}'.", flush=True)

        print("Worker: Ciclo terminado. Durmiendo 60 segundos...", flush=True)
        time.sleep(60)

if __name__ == "__main__":
    run_worker()