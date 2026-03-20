import feedparser
import re
from database import guardar_noticia_db, inicializar_db
inicializar_db()
# Lista de fuentes con URLs directas y estables
FUENTES = [
    "https://www.rtve.es/rss/temas/noticias.xml",
    "https://elpais.com/rss/elpais/portada.xml",
    "https://www.abc.es/rss/2.0/espana/",
    "https://www.elconfidencial.com/rss/"
]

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

def procesar_rss_y_clasificar(keyword, categoria_alerta):
    encontradas = []
    terminos_ia = obtener_sinonimos_ia(keyword)
    
    # User-Agent para que los periódicos no nos bloqueen como "bot"
    headers_simulado = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'

    for url in FUENTES:
        try:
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
                r_limpio = re.sub(r'<[^>]+>', '', r)
                
                texto_busqueda = (t + " " + r_limpio).lower()
                
                # Si CUALQUIERA de los términos de la IA está presente
                if any(term in texto_busqueda for term in terminos_ia):
                    noticia = {
                        "titulo": t,
                        "link": l,
                        "resumen": r_limpio[:180] + "...",
                        "categoria": categoria_alerta
                    }
                    # Guardamos en la base de datos
                    guardar_noticia_db(noticia['titulo'], noticia['link'], noticia['categoria'], noticia['resumen'])
                    encontradas.append(noticia)
        except Exception as e:
            print(f"Error en {url}: {e}")
            continue
            
    return encontradas, terminos_ia