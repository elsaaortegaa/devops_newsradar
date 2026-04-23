import time
import os
import sys
from elasticsearch import Elasticsearch

from database import conectar, obtener_fuentes_db
from rss_engine import procesar_rss_y_clasificar, procesar_todas_las_fuentes_general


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
        sys.exit(1)
        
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
        print("Worker: Procesando noticias generales para las gráficas (todas las fuentes)...")
        # Llama a la función para procesar todas las noticias de las fuentes y guardarlas en la DB para las gráficas
        procesar_todas_las_fuentes_general(usar_scraping=False) # Puedes cambiar a True si quieres scraping para noticias generales
        print("Worker: Noticias generales procesadas para las gráficas.")

        print("Worker: Consultando alertas activas...")
        conn = conectar()
        cursor = conn.cursor()
        cursor.execute("SELECT nombre, keyword, categoria FROM alertas")
        alertas = cursor.fetchall()
        conn.close()

        for alerta in alertas:
            nombre, keyword, categoria = alerta
            print(f"-> Procesando alerta para Elasticsearch: {nombre} ({keyword})")
            noticias_alerta, _ = procesar_rss_y_clasificar(keyword, categoria)

<<<<<<< HEAD
            if noticias:
                noticias_nuevas_count = 0  # Contador para saber cuántas son realmente nuevas

                for noticia in noticias:
                    # Comprobamos si el ID (el link) ya existe en Elasticsearch
                    if not es.exists(index="noticias", id=noticia["link"]):
                        # ¡Es una noticia nueva! La guardamos
                        es.index(index="noticias", id=noticia["link"], document=noticia)
                        noticias_nuevas_count += 1 # Sumamos 1 al contador
                
                # Resumen en la consola del backend
                print(f"   Guardadas {noticias_nuevas_count} noticias NUEVAS de {len(noticias)} detectadas en el RSS.")

                # Si hemos encontrado al menos una noticia nueva, enviamos la notificación
                if noticias_nuevas_count > 0:
                    enviar_notificacion_simulada(nombre, noticias_nuevas_count)
                    
            else:
                print("   No se han encontrado noticias en el RSS para esta alerta.")
=======
            if noticias_alerta:
                for noticia_item in noticias_alerta: # Renamed variable to avoid conflict with 'noticias' list
                    es.index(index="noticias", id=noticia_item["link"], document=noticia_item)
                print(f"   Guardadas {len(noticias_alerta)} noticias en Elasticsearch para la alerta '{nombre}'.")
            else:
                print(f"   No hay noticias nuevas para la alerta '{nombre}'.")
>>>>>>> conexion

        print("Worker: Ciclo terminado. Durmiendo 60 segundos...")
        time.sleep(60)

if __name__ == "__main__":
    run_worker()