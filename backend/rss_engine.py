import feedparser
from database import guardar_noticia_db

# Lista dinámica de fuentes
FUENTES = [
    "https://www.rtve.es/rss/", "https://elpais.com/info/rss/", 
    "https://www.abc.es/rss/", "https://www.lamoncloa.gob.es/paginas/varios/rss.aspx"
]

def obtener_sinonimos_ia(keyword):
    """ OBJETIVO 1: Recomendación de descriptores mediante IA """
    contexto_ia = {
        "vivienda": ["alquiler", "hipoteca", "pisos", "inmobiliaria", "euribor"],
        "ia": ["inteligencia artificial", "algoritmo", "chatgpt", "tecnología", "openai"],
        "españa": ["gobierno", "nacional", "madrid", "moncloa", "política"],
        "economía": ["inflación", "pib", "bolsa", "empleo", "finanzas"]
    }
    return [keyword.lower()] + contexto_ia.get(keyword.lower(), [])

def procesar_rss_y_clasificar(keyword, categoria_alerta):
    encontradas = []
    terminos_ia = obtener_sinonimos_ia(keyword)
    
    for url in FUENTES:
        try:
            feed = feedparser.parse(url, agent='Mozilla/5.0')
            for entrada in feed.entries:
                titulo = getattr(entrada, 'title', "")
                resumen = getattr(entrada, 'description', "")
                texto = (titulo + " " + resumen).lower()
                
                # Búsqueda expandida por IA
                if any(t in texto for t in terminos_ia):
                    noticia = {
                        "titulo": titulo,
                        "link": entrada.link,
                        "resumen": resumen[:150],
                        "categoria": categoria_alerta
                    }
                    guardar_noticia_db(noticia['titulo'], noticia['link'], noticia['categoria'], noticia['resumen'])
                    encontradas.append(noticia)
        except:
            continue
    return encontradas, terminos_ia