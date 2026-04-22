import feedparser
import re
import requests#Para buscar dentro de url
import random
from bs4 import BeautifulSoup
from database import guardar_noticia_db, inicializar_db
inicializar_db()
# Lista de fuentes con URLs directas y estables
"""
FUENTES = [
    "https://www.rtve.es/rss/temas/noticias.xml",#no funciona
    "https://elpais.com/rss/elpais/portada.xml",#general/politica
    "https://www.abc.es/rss/2.0/espana/",#politica
    "https://www.europapress.es/rss/rss.aspx?ch=00066",#politica
    "https://www.elconfidencial.com/rss/",#Todos los bloques
    "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/economia/portada",#economia
    "https://www.abc.es/rss/2.0/economia/",#economia
    "https://rss.elconfidencial.com/economia/"#economia
]
"""

FUENTES = [
    {"url": "https://www.rtve.es/rss/temas/noticias.xml", "categoria": "general"},
    {"url": "https://www.elconfidencial.com/rss/", "categoria": "general"},
    {"url": "https://elpais.com/rss/elpais/portada.xml", "categoria": "politica"},
    {"url": "https://www.abc.es/rss/2.0/espana/", "categoria": "politica"},
    {"url": "https://www.europapress.es/rss/rss.aspx?ch=00066", "categoria": "politica"},
    {"url": "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/economia/portada", "categoria": "economia"},
    {"url": "https://www.abc.es/rss/2.0/economia/", "categoria": "economia"},
    {"url": "https://rss.elconfidencial.com/economia/", "categoria": "economia"}
]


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
#Poner usar_scraping=False si quieres más noticias pero tarda más en procesar
def procesar_rss_y_clasificar(keyword, categoria_alerta, usar_scraping= False):
    encontradas = []
    terminos_ia = obtener_sinonimos_ia(keyword)
    
    for fuente in FUENTES:
        url = fuente["url"]
        categoria_fuente = fuente["categoria"]
        if categoria_alerta.lower() != categoria_fuente:
            continue
        try:
            # rotación de User-Agent para que los periódicos no nos bloqueen como "bot"
            headers_simulado = random.choice(USER_AGENTS)
            # Parseamos con el agente de usuario
            feed = feedparser.parse(url, agent=headers_simulado)
            
            for entrada in feed.entries:
                # Extraemos campos asegurándonos de que sean strings
                t = str(getattr(entrada, 'title', "Sin título"))
                l = str(getattr(entrada, 'link', "#"))
                
                # Intentamos obtener el resumen de varias fuentes posibles en el XML
                r = ""
                if hasattr(entrada, 'description'): r = entrada.description
                elif hasattr(entrada, 'summary'): r = entrada.summary
                
                # Limpiamos etiquetas HTML que a veces ensucian el RSS
                t = limpiar_texto(t)
                r_limpio = limpiar_texto(r)
                
                texto_busqueda = (t + " " + r_limpio).lower()
                
                contenido_web = ""
                if usar_scraping:
                    contenido_web = obtener_contenido_noticia(l)
                    #Evitar footer y contenido basura del url
                    contenido_web = contenido_web[:1000]

                texto_total = texto_busqueda + " " + contenido_web


                # Si CUALQUIERA de los términos de la IA está presente
                if any(re.search(rf"\b{re.escape(term)}\b", texto_total) for term in terminos_ia):
                    noticia = {
                        "titulo": t,
                        "link": l,
                        "resumen": r_limpio[:180] + "...",
                        "categoria": categoria_alerta
                    }
                    # Guardamos en la base de datos
                    #guardar_noticia_db(noticia['titulo'], noticia['link'], noticia['categoria'], noticia['resumen'])
                    encontradas.append(noticia)
        except Exception as e:
            print(f"Error en {url}: {e}")
            continue
    return encontradas, terminos_ia