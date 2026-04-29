"""
Motor de extracción y clasificación RSS – NewsRadar
====================================================
Migrado desde devops_uc3m/backend/rss_engine.py y adaptado a la arquitectura
in-memory de la plantilla del profesor (newsradar_api2).

Funcionalidades mantenidas:
  - Rotación de User-Agent (anti-scraping básico)
  - Limpieza y normalización de texto con BeautifulSoup + regex
  - Extracción de contenido web de cada noticia
  - Generación de sinónimos/descriptores mediante IA simulada
  - Filtrado de noticias por palabra clave + sinónimos
"""

from __future__ import annotations

import random
import re
from typing import List, Optional, Tuple

import feedparser
import requests
from bs4 import BeautifulSoup

# ---------------------------------------------------------------------------
# Fuentes RSS por defecto (Objetivo 4 del enunciado)
# Se incluyen fuentes de al menos 10 medios distintos cubriendo categorías IPTC
# ---------------------------------------------------------------------------

FUENTES_DEFAULT: List[str] = [
    # RTVE 20
    "https://www.rtve.es/rss/temas_noticias.xml",
    "https://api2.rtve.es/rss/temas_andalucia.xml",
    "https://api2.rtve.es/rss/temas_aragon.xml",
    "https://api2.rtve.es/rss/temas_asturias.xml",
    "https://api2.rtve.es/rss/temas_canarias.xml",
    "https://api2.rtve.es/rss/temas_cantabria.xml",
    "https://api2.rtve.es/rss/temas_castilla-mancha.xml",
    "https://api2.rtve.es/rss/temas_castilla-leon.xml",
    "https://api2.rtve.es/rss/temas_cataluna.xml",
    "https://api2.rtve.es/rss/temas_comunidad-valenciana.xml",
    "https://api2.rtve.es/rss/temas_extremadura.xml",
    "https://api2.rtve.es/rss/temas_galicia.xml",
    "https://api2.rtve.es/rss/temas_murcia.xml",
    "https://api2.rtve.es/rss/temas_navarra.xml",
    "https://api2.rtve.es/rss/temas_pais-vasco.xml",
    "https://api2.rtve.es/rss/temas_rioja.xml",
    "https://api2.rtve.es/rss/temas_comunidad-madrid.xml",
    "https://api2.rtve.es/rss/temas_ceuta.xml",
    "https://api2.rtve.es/rss/temas_melilla.xml",
    "https://www.rtve.es/rss/temas_illes-balears.xml",

    # El País 10
    "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/portada",
    "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/argentina/portada",
    "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/sociedad/portada",
    "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/tecnologia/portada",
    "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/deportes/portada",
    "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/gente/portada",
    "https://feeds.elpais.com/mrss-s/list/ep/site/elpais.com/section/gastronomia",
    "https://feeds.elpais.com/mrss-s/list/ep/site/elpais.com/section/eps",
    "https://feeds.elpais.com/mrss-s/list/ep/site/elpais.com/section/elviajero",
    "https://feeds.elpais.com/mrss-s/list/ep/site/elpais.com/section/ideas",
    
    # ABC 7
    "https://www.abc.es/rss/2.0/espana/",
    "https://www.abc.es/rss/2.0/economia/",
    "https://www.abc.es/rss/2.0/espana/casa-real/",
    "https://www.abc.es/rss/2.0/economia/inmobiliario/",
    "https://www.abc.es/rss/2.0/cultura/musica/",
    "https://www.abc.es/rss/2.0/internacional/",
    "https://www.abc.es/rss/2.0/salud/",


    # Europa Press 1
    "https://www.europapress.es/rss/rss.aspx?ch=00066",

    # El Confidencial 20
    "https://rss.elconfidencial.com/espana/",
    "https://rss.elconfidencial.com/economia/",
    "https://rss.elconfidencial.com/mercados/",
    "https://rss.elconfidencial.com/empresas/",
    "https://rss.elconfidencial.com/vivienda/",
    "https://rss.elconfidencial.com/tags/otros/moviles-8601/",
    "https://rss.elconfidencial.com/mercados/fondos-de-inversion/",
    "https://rss.elconfidencial.com/deportes/futbol/",
    "https://rss.elconfidencial.com/deportes/baloncesto/",
    "https://rss.elconfidencial.com/deportes/formula-1/",
    "https://rss.elconfidencial.com/deportes/tenis/",
    "https://rss.elconfidencial.com/deportes/ciclismo/",
    "https://rss.elconfidencial.com/deportes/golf/",
    "https://rss.elconfidencial.com/tags/otros/libros-5344/",
    "https://rss.elconfidencial.com/tags/otros/arte-6092/",
    "https://rss.elconfidencial.com/tags/otros/cine-7354/",
    "https://rss.alimente.elconfidencial.com/nutricion/",
    "https://rss.alimente.elconfidencial.com/gastronomia-y-cocina/",
    "https://rss.alimente.elconfidencial.com/recetas/",
    "https://rss.elconfidencial.com/tags/temas/apps-9337/",

    # Marca (Deporte) 21
    "https://e00-marca.uecdn.es/rss/portada.xml",
    "https://objetos.estaticos-marca.com/rss/futbol/alaves.xml",
    "https://objetos.estaticos-marca.com/rss/futbol/athletic.xml,"
    "https://objetos.estaticos-marca.com/rss/futbol/atletico.xml",
    "https://objetos.estaticos-marca.com/rss/futbol/barcelona.xml",
    "https://objetos.estaticos-marca.com/rss/futbol/betis.xml",
    "https://objetos.estaticos-marca.com/rss/futbol/celta.xml",
    "https://objetos.estaticos-marca.com/rss/futbol/eibar.xml",
    "https://objetos.estaticos-marca.com/rss/futbol/espanyol.xml",
    "https://objetos.estaticos-marca.com/rss/futbol/getafe.xml",
    "https://objetos.estaticos-marca.com/rss/futbol/granada.xml",
    "https://objetos.estaticos-marca.com/rss/futbol/leganes.xml",
    "https://objetos.estaticos-marca.com/rss/futbol/levante.xml",
    "https://objetos.estaticos-marca.com/rss/futbol/mallorca.xml",
    "https://objetos.estaticos-marca.com/rss/futbol/osasuna.xml",
    "https://objetos.estaticos-marca.com/rss/futbol/real-madrid.xml",
    "https://objetos.estaticos-marca.com/rss/futbol/real-sociedad.xml",
    "https://objetos.estaticos-marca.com/rss/futbol/sevilla.xml",
    "https://objetos.estaticos-marca.com/rss/futbol/valencia.xml",
    "https://objetos.estaticos-marca.com/rss/futbol/valladolid.xml",
    "https://objetos.estaticos-marca.com/rss/futbol/villarreal.xml",

    # Antena 3 2
    "https://www.antena3.com/noticias/rss/4043815.xml",
    "https://www.antena3.com/noticias/rss/4013050.xml",

    # El Mundo 1
    "https://e00-elmundo.uecdn.es/elmundo/rss/portada.xml",

    # La Vanguardia 11
    "https://www.lavanguardia.com/rss/home.xml",
    "https://www.lavanguardia.com/rss/internacional.xml",
    "https://www.lavanguardia.com/rss/politica.xml",
    "https://www.lavanguardia.com/rss/vida.xml",
    "https://www.lavanguardia.com/rss/deportes.xml",
    "https://www.lavanguardia.com/rss/economia.xml",
    "https://www.lavanguardia.com/rss/opinion.xml",
    "https://www.lavanguardia.com/rss/cultura.xml",
    "https://www.lavanguardia.com/rss/gente.xml",
    "https://www.lavanguardia.com/rss/sucesos.xml",
    "https://www.lavanguardia.com/rss/participacion.xml",

    # 20minutos 1
    "https://www.20minutos.es/rss/",

    # La Moncloa (fuente oficial) 6
    "https://www.lamoncloa.gob.es/paginas/rss.aspx?tipo=1",
    "https://www.lamoncloa.gob.es/paginas/rss.aspx?tipo=2",
    "https://www.lamoncloa.gob.es/paginas/rss.aspx?tipo=32",
    "https://www.lamoncloa.gob.es/paginas/rss.aspx?tipo=15",
    "https://www.lamoncloa.gob.es/paginas/rss.aspx?tipo=16",
    "https://www.lamoncloa.gob.es/paginas/rss.aspx?tipo=17"


]

# ---------------------------------------------------------------------------
# User-Agents para rotación (anti-blocking básico)
# ---------------------------------------------------------------------------

USER_AGENTS: List[str] = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
]


# ---------------------------------------------------------------------------
# Utilidades de texto
# ---------------------------------------------------------------------------

def limpiar_texto(texto: str) -> str:
    """
    Normalización primaria:
    - Elimina etiquetas HTML
    - Convierte a minúsculas
    - Elimina saltos de línea y tabulaciones
    - Elimina espacios extra
    """
    texto = re.sub(r"<[^>]+>", "", texto)
    texto = texto.lower()
    texto = texto.replace("\n", " ").replace("\t", " ")
    texto = re.sub(r"\s+", " ", texto)
    return texto.strip()


def obtener_contenido_noticia(url: str, max_chars: int = 1000) -> str:
    """
    Extrae el texto principal de una URL de noticia usando BeautifulSoup.
    Selecciona etiquetas <p> para evitar menús, publicidad y contenido irrelevante.
    Implementa rotación de User-Agent para evitar bloqueos.
    """
    try:
        headers = {
            "User-Agent": random.choice(USER_AGENTS),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
        }
        response = requests.get(url, headers=headers, timeout=5)
        soup = BeautifulSoup(response.text, "html.parser")
        parrafos = soup.find_all("p")
        texto = " ".join(p.get_text() for p in parrafos).lower()
        return limpiar_texto(texto)[:max_chars]
    except Exception as exc:
        print(f"[rss_engine] Error al obtener contenido de {url}: {exc}")
        return ""


# ---------------------------------------------------------------------------
# Generación de sinónimos / descriptores con IA (simulada)
# ---------------------------------------------------------------------------

# Mapa de contexto para expandir descriptores (Objetivo 1 del enunciado)
_CONTEXTO_IA: dict = {
    "vivienda": ["alquiler", "hipoteca", "pisos", "inmobiliaria", "euribor", "viviendas"],
    "ia": ["inteligencia artificial", "algoritmo", "chatgpt", "tecnología", "openai", "llm"],
    "españa": ["gobierno", "nacional", "madrid", "moncloa", "política", "sánchez"],
    "economía": ["inflación", "pib", "bolsa", "empleo", "finanzas", "banco"],
    "salud": ["sanidad", "hospital", "medicamento", "enfermedad", "vacuna", "médico"],
    "deporte": ["fútbol", "baloncesto", "tenis", "liga", "copa", "olimpiadas"],
    "tecnología": ["software", "hardware", "startup", "digital", "innovación", "ciberseguridad"],
    "política": ["congreso", "senado", "elecciones", "partido", "gobierno", "ministro"],
    "cultura": ["cine", "música", "arte", "teatro", "literatura", "festival"],
    "medio ambiente": ["clima", "sostenibilidad", "energía", "renovable", "emisiones", "ecología"],
}


def obtener_sinonimos_ia(keyword: str) -> List[str]:
    """
    Genera entre 3 y 10 sinónimos/descriptores para una palabra clave.
    En producción se sustituiría por una llamada a la API de IA (Gemini, OpenAI, etc.).
    Retorna siempre la palabra original más sus sinónimos.
    """
    kw = keyword.lower().strip()
    sinonimos = _CONTEXTO_IA.get(kw, [])

    # Si no hay sinónimos directos, intentamos una coincidencia parcial
    if not sinonimos:
        for key, values in _CONTEXTO_IA.items():
            if kw in key or key in kw:
                sinonimos = values
                break

    # Garantizamos al menos la keyword original
    resultado = [kw] + sinonimos
    return resultado[:10]  # máximo 10 términos (enunciado: 3-10)


# ---------------------------------------------------------------------------
# Procesamiento principal RSS
# ---------------------------------------------------------------------------

def procesar_rss_y_clasificar(
    keyword: str,
    categoria: str,
    fuentes: Optional[List[str]] = None,
    noticias_pre_cargadas: Optional[List[dict]] = None,
) -> Tuple[List[dict], List[str]]:
    """
    Procesa los canales RSS buscando noticias que contengan la keyword o sus sinónimos.
    Si se pasan noticias_pre_cargadas, no realiza descargas de red.

    Args:
        keyword:   Descriptor principal de la alerta.
        categoria: Categoría IPTC de la alerta.
        fuentes:   Lista de URLs RSS a procesar. Si es None, usa FUENTES_DEFAULT.
        noticias_pre_cargadas: Opcional, lista de noticias ya descargadas para filtrar.

    Returns:
        (noticias, terminos_ia) donde:
          - noticias   : lista de dicts con título, link, resumen y categoría
          - terminos_ia: lista de términos utilizados en la búsqueda
    """
    terminos_ia = obtener_sinonimos_ia(keyword)

    if noticias_pre_cargadas is not None:
        encontradas = []
        for n in noticias_pre_cargadas:
            # Buscamos en título y resumen (ya normalizados)
            texto_busqueda = (n["titulo"] + " " + n.get("resumen", "")).lower()
            if any(re.search(rf"\b{re.escape(term)}\b", texto_busqueda) for term in terminos_ia):
                # Aseguramos que la categoría sea la de la alerta para la notificación
                n_copy = n.copy()
                n_copy["categoria"] = categoria
                encontradas.append(n_copy)
        return encontradas, terminos_ia

    if not fuentes:
        fuentes = FUENTES_DEFAULT

    encontradas: List[dict] = []

    for url in fuentes:
        try:
            feed = feedparser.parse(url, agent=random.choice(USER_AGENTS))

            for entrada in feed.entries:
                titulo = limpiar_texto(str(getattr(entrada, "title", "Sin título")))
                link = str(getattr(entrada, "link", "#"))

                # Resumen desde distintos campos posibles del RSS
                resumen_raw = ""
                if hasattr(entrada, "description"):
                    resumen_raw = entrada.description
                elif hasattr(entrada, "summary"):
                    resumen_raw = entrada.summary
                resumen = limpiar_texto(resumen_raw)

                texto_rss = (titulo + " " + resumen).lower()

                # Contenido web completo de la noticia (primeros 1000 chars)
                contenido_web = obtener_contenido_noticia(link)
                texto_total = texto_rss + " " + contenido_web

                # Filtramos por cualquiera de los términos IA (palabra completa)
                if any(
                    re.search(rf"\b{re.escape(term)}\b", texto_total)
                    for term in terminos_ia
                ):
                    noticia = {
                        "titulo": titulo,
                        "link": link,
                        "resumen": resumen[:180] + ("..." if len(resumen) > 180 else ""),
                        "categoria": categoria,
                    }
                    encontradas.append(noticia)

        except Exception as exc:
            print(f"[rss_engine] Error procesando fuente {url}: {exc}", flush=True)
            continue

    return encontradas, terminos_ia


def procesar_todas_las_fuentes_general(fuentes: Optional[List[str]] = None) -> List[dict]:
    """
    Procesa todos los canales RSS configurados de forma global
    Asigna categorías automáticamente basándose en la URL o descriptores comunes.
    """
    if fuentes is None:
        fuentes = FUENTES_DEFAULT

    encontradas: List[dict] = []
    
    # Mapeo para categorización automática usando categorías IPTC oficiales
    keywords_cat = {
        "Economía, negocios y finanzas": ["economia", "finanzas", "bolsa", "vivienda", "pib", "mercado"],
        "Deporte": ["marca", "deporte", "futbol", "liga", "baloncesto", "tenis"],
        "Ciencia y tecnología": ["tecnologia", "ciencia", "ia", "software", "digital", "innovacion"],
        "Política": ["espana", "nacional", "gobierno", "politica", "congreso", "moncloa"],
        "Artes, cultura, entretenimiento y medios": ["cultura", "cine", "musica", "arte", "teatro"],
        "Salud": ["salud", "sanidad", "bienestar", "hospital", "medico"],
        "Medioambiente": ["clima", "medioambiente", "sostenibilidad", "energia", "renovable"],
        "Crimen, ley y justicia": ["crimen", "justicia", "policia", "juicio", "delito"],
        "Catástrofes y accidentes": ["catastrofe", "accidente", "terremoto", "incendio", "emergencia"],
    }

    for url in fuentes:
        try:
            feed = feedparser.parse(url, agent=random.choice(USER_AGENTS))
            
            # Determinar categoría base por URL
            url_lower = url.lower()
            categoria_auto = "Sociedad"
            for cat, words in keywords_cat.items():
                if any(w in url_lower for w in words):
                    categoria_auto = cat
                    break

            for entrada in feed.entries:
                titulo = limpiar_texto(str(getattr(entrada, "title", "Sin título")))
                link = str(getattr(entrada, "link", "#"))

                # Resumen desde distintos campos posibles del RSS
                resumen_raw = ""
                if hasattr(entrada, "description"):
                    resumen_raw = entrada.description
                elif hasattr(entrada, "summary"):
                    resumen_raw = entrada.summary
                resumen = limpiar_texto(resumen_raw)

                # Intentar refinar categoría por título
                final_cat = categoria_auto
                for cat, words in keywords_cat.items():
                    if any(w in titulo.lower() for w in words):
                        final_cat = cat
                        break

                noticia = {
                    "titulo": titulo,
                    "link": link,
                    "categoria": final_cat,
                    "resumen": resumen[:180] + ("..." if len(resumen) > 180 else "")
                }
                encontradas.append(noticia)

        except Exception as exc:
            print(f"[rss_engine] Error en lectura global de {url}: {exc}", flush=True)
            continue
            
    return encontradas
