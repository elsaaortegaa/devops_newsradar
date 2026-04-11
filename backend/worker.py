import time
import os
from elasticsearch import Elasticsearch
from database import conectar
from rss_engine import procesar_rss_y_clasificar

# Conexión a Elasticsearch mediante variable de entorno (por defecto localhost)
ES_HOST = os.getenv("ES_HOST", "http://localhost:9200")
es = Elasticsearch(ES_HOST) 

def setup_elasticsearch():
    print("Worker: Esperando a que Elasticsearch arranque (puede tardar un par de minutos)...")
    
    # 2. Aumentamos los intentos a 30 (Elasticsearch es pesado)
    listo = False
    for _ in range(30):
        try:
            if es.ping():
                print("¡Elasticsearch está listo y conectado!")
                listo = True
                break
        except Exception:
            pass
        time.sleep(5)
        
    if not listo:
        print("Error: Elasticsearch no ha respondido después de varios intentos.")
        return # Evitamos que el código siga y se estrelle
        
    index_name = "noticias"
    
    # Mapeos correctos para búsqueda por texto (Sprint 4)
    mapping = {
        "mappings": {
            "properties": {
                "titulo": {"type": "text", "analyzer": "spanish"},
                "link": {"type": "keyword"}, # Keyword asegura que la URL no se parta en trozos
                "categoria": {"type": "keyword"},
                "resumen": {"type": "text", "analyzer": "spanish"}
            }
        }
    }
    
    # Si el índice no existe, lo creamos
    if not es.indices.exists(index=index_name):
        es.indices.create(index=index_name, body=mapping)
        print(f"Worker: Índice '{index_name}' creado correctamente en Elasticsearch.")

def run_worker():
    print("Iniciando Worker en segundo plano...")
    setup_elasticsearch()
    
    while True:
        print("Worker: Consultando alertas activas...")
        conn = conectar()
        cursor = conn.cursor()
        cursor.execute("SELECT nombre, keyword, categoria FROM alertas")
        alertas = cursor.fetchall()
        conn.close()

        for alerta in alertas:
            nombre, keyword, categoria = alerta
            print(f"-> Procesando alerta: {nombre} ({keyword})")
            noticias, _ = procesar_rss_y_clasificar(keyword, categoria)

            if noticias:
                for noticia in noticias:
                    # Guardamos en Elasticsearch. Usamos el link como ID para evitar duplicados.
                    es.index(index="noticias", id=noticia["link"], document=noticia)
                print(f"   Guardadas {len(noticias)} noticias en Elasticsearch.")
            else:
                print("   No hay noticias nuevas para esta alerta.")

        print("Worker: Ciclo terminado. Durmiendo 60 segundos...")
        time.sleep(60)

if __name__ == "__main__":
    run_worker()