import feedparser
import re
import requests#Para buscar dentro de url
import random
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor, as_completed
from database import guardar_noticia_db, inicializar_db, obtener_fuentes_db
inicializar_db()

# He mejorado todo y creo que hay cosas que no hace falta en la persona A, lo que he entendido de la parte si piensas que hay algo no te cuadra o que se pueda hacer:
# Cosas que he hecho y que faltan: 
# 1. Identificación de selectores DOM
# Se realiza mediante BeautifulSoup extrayendo el contenido principal de las noticias.
# En concreto, se seleccionan las etiquetas <p>, donde se encuentra el cuerpo del texto,
# evitando así menús, publicidad y contenido irrelevante.

# 2. Gestión de navegación
# No se implementa navegación avanzada (paginación, scroll o JavaScript),
# ya que el sistema utiliza fuentes RSS, que ya proporcionan directamente
# las URLs de las noticias estructuradas.

# 3. Tratamiento Anti-Scraping
# Se implementa rotación de User-Agent para simular diferentes navegadores
# y evitar bloqueos por parte de los servidores.
# Se contempla el uso de proxies (aunque no se activan en esta versión).
# No se implementa resolución de captchas, ya que no es necesario para este caso.

# 4. Normalización primaria de datos
# Se limpian los textos eliminando etiquetas HTML, espacios innecesarios
# y caracteres de control (saltos de línea, tabulaciones).
# Todo el contenido se convierte a minúsculas para facilitar el filtrado.
# No se realiza normalización de fechas en formato ISO, ya que no es requerido
# en la lógica actual del backend.


USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
]

#proxies = {
#    "http": "http://123.123.123.123:8080",
#    "https": "http://123.123.123.123:8080"
#}

#response = requests.get(url, headers=headers, proxies=proxies, timeout=5)



def limpiar_texto(texto):
   """Normalización: quita parte HTML, pasa a minúsculas,
   quita saltos de línea, espacios extra
   """
   texto = re.sub(r'<[^>]+>', '', texto)
   texto = texto.lower()
   texto = texto.replace("\n", " ").replace("\t", " ")
   return texto.strip()




def obtener_contenido_noticia(url):
   try:
       headers = {
           "User-Agent": random.choice(USER_AGENTS)
       }
       response = requests.get(url, headers=headers, timeout=5)
       response.raise_for_status()

       soup = BeautifulSoup(response.text, "html.parser")


       # solo texto párrafos para mejor scraping
       parrafos = soup.find_all("p")
       texto = " ".join(p.get_text() for p in parrafos).lower()


       return limpiar_texto(texto)


   except Exception as e:
       print("Error al entrar en noticia:", e)
       return ""
   
def obtener_sinonimos_ia(keyword):
    contexto_ia = {
        "vivienda": ["alquiler", "hipoteca", "pisos", "inmobiliaria", "euribor"],
        "ia": ["inteligencia artificial", "algoritmo", "chatgpt", "tecnología", "openai"],
        "españa": ["gobierno", "nacional", "madrid", "moncloa", "política", "sánchez"],
        "economía": ["inflación", "pib", "bolsa", "empleo", "finanzas", "banco"]
    }
    # Siempre devolvemos la palabra en minúsculas y sus sinónimos
    kw = keyword.lower().strip()
    return [kw] + contexto_ia.get(kw, [])

def procesar_fuente_general_individual(fuente, usar_scraping):
    """Procesa un feed RSS individual y guarda todas las noticias en la DB."""
    _, url_rss, cat_fuente = fuente
    noticias_guardadas = []
    try:
        headers = {"User-Agent": random.choice(USER_AGENTS)}
        resp = requests.get(url_rss, headers=headers, timeout=10)
        resp.raise_for_status()
        feed = feedparser.parse(resp.content)
        
        if not feed.entries:
            print(f"Advertencia: La URL {url_rss} no parece contener un feed RSS válido o está vacía.")

        for entrada in feed.entries:
            t = str(getattr(entrada, 'title', "Sin título"))
            l = str(getattr(entrada, 'link', "#"))
            r = getattr(entrada, 'description', getattr(entrada, 'summary', ""))
            
            t_limpio = limpiar_texto(t)
            r_limpio = limpiar_texto(r)
            
            # No se aplica filtrado por keyword ni categoría aquí, se guarda todo
            noticia = {
                "titulo": t_limpio,
                "link": l,
                "resumen": r_limpio[:180] + "...",
                "categoria": cat_fuente.upper() # Usar la categoría de la fuente
            }
            guardar_noticia_db(noticia['titulo'], noticia['link'], noticia['categoria'], noticia['resumen'])
            noticias_guardadas.append(noticia)
            
    except Exception as e:
        print(f"Error procesando feed general {url_rss}: {e}")
    return noticias_guardadas

def procesar_todas_las_fuentes_general(usar_scraping=False):
    """Procesa todas las fuentes RSS y guarda las noticias en la DB para las gráficas."""
    print("rss_engine: Entrando en procesar_todas_las_fuentes_general", flush=True)
    fuentes_db = obtener_fuentes_db()
    print(f"rss_engine: Fuentes obtenidas de la DB: {len(fuentes_db)}", flush=True)
    todas_las_noticias = []

    if not fuentes_db:
        print("rss_engine: No hay fuentes configuradas en la base de datos para procesar.", flush=True)
        return todas_las_noticias

    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = [executor.submit(procesar_fuente_general_individual, f, usar_scraping) for f in fuentes_db]
        for future in as_completed(futures):
            todas_las_noticias.extend(future.result())
    print(f"rss_engine: Total de noticias procesadas en este ciclo: {len(todas_las_noticias)}", flush=True)
    return todas_las_noticias

def procesar_fuente_individual(fuente, terminos, categoria_alerta, usar_scraping):
    """Procesa un feed RSS individual y busca coincidencias"""
    # fuente es una tupla (id, url, categoria)
    _, url_rss, cat_fuente = fuente
    resultados = []
    try:
        headers = {"User-Agent": random.choice(USER_AGENTS)}
        resp = requests.get(url_rss, headers=headers, timeout=10)
        resp.raise_for_status()
        feed = feedparser.parse(resp.content)
        for entry in feed.entries:
            titulo = entry.get("title", "").lower()
            resumen = entry.get("summary", entry.get("description", "")).lower()
            link = entry.get("link", "")

            # Si usar_scraping es True, buscamos también en el cuerpo completo de la noticia
            contenido_completo = ""
            if usar_scraping:
                contenido_completo = obtener_contenido_noticia(link)

            # Buscamos coincidencias en título, resumen o contenido extraído
            if any(t in titulo or t in resumen or t in contenido_completo for t in terminos):
                noticia = {
                    "titulo": entry.get("title", "Sin título"),
                    "link": link,
                    "categoria": cat_fuente.upper(),
                    "resumen": (resumen[:300] + "...") if resumen else "Sin resumen disponible"
                }
                
                # Guardamos la noticia en SQLite
                guardar_noticia_db(noticia["titulo"], noticia["link"], noticia["categoria"], noticia["resumen"])
                resultados.append(noticia)
                
    except Exception as e:
        print(f"Error procesando feed {url_rss}: {e}", flush=True)
    return resultados

#Poner usar_scraping=False si quieres más noticias pero tarda más en procesar
def procesar_rss_y_clasificar(keyword, categoria_alerta, usar_scraping= False, frecuencia_alerta="DIARIA"): # Añadimos frecuencia_alerta
    terminos_ia = obtener_sinonimos_ia(keyword)
    fuentes_db = obtener_fuentes_db()
    encontradas = []

    # Procesamiento concurrente para máxima velocidad
    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = [executor.submit(procesar_fuente_individual, f, terminos_ia, categoria_alerta, usar_scraping) for f in fuentes_db]
        for future in as_completed(futures):
            encontradas.extend(future.result())

    return encontradas, terminos_ia