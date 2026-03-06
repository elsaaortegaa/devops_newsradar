import feedparser
from database import guardar_noticia_db

FUENTES = [
    "https://www.rtve.es/rss/", "https://elpais.com/info/rss/", "https://www.abc.es/rss/", "https://www.elconfidencial.com/rss/", "https://www.marca.com/rss.html", "https://www.esdiario.com/rss.html", "https://www.antena3.com/rss/", "https://www.dsca.gob.es/es/consumo/canales-rss", "https://portal.mineco.gob.es/es-es/ministerio/Paginas/Info_RSS.aspx", "https://www.lamoncloa.gob.es/paginas/varios/rss.aspx"
]

def procesar_rss_y_clasificar(keyword, categoria_alerta):
    encontradas = []
    for url in FUENTES:
        feed = feedparser.parse(url)
        for entrada in feed.entries:
            texto = (entrada.title + " " + entrada.description).lower()
            if keyword.lower() in texto:
                # Clasificación usando la categoría de la alerta
                noticia = {
                    "titulo": entrada.title,
                    "link": entrada.link,
                    "resumen": entrada.description[:150],
                    "categoria": categoria_alerta
                }
                # Guardar en el Sistema Gestor de Datos
                guardar_noticia_db(noticia['titulo'], noticia['link'], noticia['categoria'], noticia['resumen'])
                encontradas.append(noticia)
    return encontradas