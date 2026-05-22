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
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Optional, Tuple, Dict

import feedparser
import requests
from bs4 import BeautifulSoup

# ---------------------------------------------------------------------------
# Fuentes RSS por defecto (Objetivo 4 del enunciado)
# Se incluyen fuentes de al menos 10 medios distintos cubriendo categorías IPTC
# ---------------------------------------------------------------------------

FUENTES_DEFAULT: Dict[str, str] = {
    #"http://host.docker.internal:8100/rss": "Salud",
    # RTVE 20
    "https://www.rtve.es/rss/temas_noticias.xml": "Sociedad",
    "https://api2.rtve.es/rss/temas_andalucia.xml": "Sociedad",
    "https://api2.rtve.es/rss/temas_aragon.xml": "Sociedad",
    "https://api2.rtve.es/rss/temas_asturias.xml": "Sociedad",
    "https://api2.rtve.es/rss/temas_canarias.xml": "Sociedad",
    "https://api2.rtve.es/rss/temas_cantabria.xml": "Sociedad",
    "https://api2.rtve.es/rss/temas_castilla-mancha.xml": "Sociedad",
    "https://api2.rtve.es/rss/temas_castilla-leon.xml": "Sociedad",
    "https://api2.rtve.es/rss/temas_cataluna.xml": "Sociedad",
    "https://api2.rtve.es/rss/temas_comunidad-valenciana.xml": "Sociedad",
    "https://api2.rtve.es/rss/temas_extremadura.xml": "Sociedad",
    "https://api2.rtve.es/rss/temas_galicia.xml": "Sociedad",
    "https://api2.rtve.es/rss/temas_murcia.xml": "Sociedad",
    "https://api2.rtve.es/rss/temas_navarra.xml": "Sociedad",
    "https://api2.rtve.es/rss/temas_pais-vasco.xml": "Sociedad",
    "https://api2.rtve.es/rss/temas_rioja.xml": "Sociedad",
    "https://api2.rtve.es/rss/temas_comunidad-madrid.xml": "Sociedad",
    "https://api2.rtve.es/rss/temas_ceuta.xml": "Sociedad",
    "https://api2.rtve.es/rss/temas_melilla.xml": "Sociedad",
    "https://www.rtve.es/rss/temas_illes-balears.xml": "Sociedad",

    # El País 10
    "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/portada": "Sociedad",
    "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/argentina/portada": "Política",
    "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/sociedad/portada": "Sociedad",
    "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/tecnologia/portada": "Ciencia y tecnología",
    "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/deportes/portada": "Deporte",
    "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/gente/portada": "Interés humano, animales, insólito",
    "https://feeds.elpais.com/mrss-s/list/ep/site/elpais.com/section/gastronomia": "Estilo de vida y tiempo libre",
    "https://feeds.elpais.com/mrss-s/list/ep/site/elpais.com/section/eps": "Estilo de vida y tiempo libre",
    "https://feeds.elpais.com/mrss-s/list/ep/site/elpais.com/section/elviajero": "Estilo de vida y tiempo libre",
    "https://feeds.elpais.com/mrss-s/list/ep/site/elpais.com/section/ideas": "Estilo de vida y tiempo libre",
    
    # ABC 7
    "https://www.abc.es/rss/2.0/espana/": "Política",
    "https://www.abc.es/rss/2.0/economia/": "Economía, negocios y finanzas",
    "https://www.abc.es/rss/2.0/espana/casa-real/": "Política",
    "https://www.abc.es/rss/2.0/economia/inmobiliario/": "Economía, negocios y finanzas",
    "https://www.abc.es/rss/2.0/cultura/musica/": "Artes, cultura, entretenimiento y medios",
    "https://www.abc.es/rss/2.0/internacional/": "Política",
    "https://www.abc.es/rss/2.0/salud/": "Salud",

    # Europa Press 1
    "https://www.europapress.es/rss/rss.aspx?ch=00066": "Sociedad",

    # El Confidencial 20
    "https://rss.elconfidencial.com/espana/": "Política",
    "https://rss.elconfidencial.com/economia/": "Economía, negocios y finanzas",
    "https://rss.elconfidencial.com/mercados/": "Economía, negocios y finanzas",
    "https://rss.elconfidencial.com/empresas/": "Economía, negocios y finanzas",
    "https://rss.elconfidencial.com/vivienda/": "Economía, negocios y finanzas",
    "https://rss.elconfidencial.com/tags/otros/moviles-8601/": "Ciencia y tecnología",
    "https://rss.elconfidencial.com/mercados/fondos-de-inversion/": "Economía, negocios y finanzas",
    "https://rss.elconfidencial.com/deportes/futbol/": "Deporte",
    "https://rss.elconfidencial.com/deportes/baloncesto/": "Deporte",
    "https://rss.elconfidencial.com/deportes/formula-1/": "Deporte",
    "https://rss.elconfidencial.com/deportes/tenis/": "Deporte",
    "https://rss.elconfidencial.com/deportes/ciclismo/": "Deporte",
    "https://rss.elconfidencial.com/deportes/golf/": "Deporte",
    "https://rss.elconfidencial.com/tags/otros/libros-5344/": "Artes, cultura, entretenimiento y medios",
    "https://rss.elconfidencial.com/tags/otros/arte-6092/": "Artes, cultura, entretenimiento y medios",
    "https://rss.elconfidencial.com/tags/otros/cine-7354/": "Artes, cultura, entretenimiento y medios",
    "https://rss.alimente.elconfidencial.com/nutricion/": "Salud",
    "https://rss.alimente.elconfidencial.com/gastronomia-y-cocina/": "Estilo de vida y tiempo libre",
    "https://rss.alimente.elconfidencial.com/recetas/": "Estilo de vida y tiempo libre",
    "https://rss.elconfidencial.com/tags/temas/apps-9337/": "Ciencia y tecnología",

    # Marca (Deporte) 21
    "https://e00-marca.uecdn.es/rss/portada.xml": "Deporte",
    "https://objetos.estaticos-marca.com/rss/futbol/alaves.xml": "Deporte",
    "https://objetos.estaticos-marca.com/rss/futbol/athletic.xml": "Deporte",
    "https://objetos.estaticos-marca.com/rss/futbol/atletico.xml": "Deporte",
    "https://objetos.estaticos-marca.com/rss/futbol/barcelona.xml": "Deporte",
    "https://objetos.estaticos-marca.com/rss/futbol/betis.xml": "Deporte",
    "https://objetos.estaticos-marca.com/rss/futbol/celta.xml": "Deporte",
    "https://objetos.estaticos-marca.com/rss/futbol/eibar.xml": "Deporte",
    "https://objetos.estaticos-marca.com/rss/futbol/espanyol.xml": "Deporte",
    "https://objetos.estaticos-marca.com/rss/futbol/getafe.xml": "Deporte",
    "https://objetos.estaticos-marca.com/rss/futbol/granada.xml": "Deporte",
    "https://objetos.estaticos-marca.com/rss/futbol/leganes.xml": "Deporte",
    "https://objetos.estaticos-marca.com/rss/futbol/levante.xml": "Deporte",
    "https://objetos.estaticos-marca.com/rss/futbol/mallorca.xml": "Deporte",
    "https://objetos.estaticos-marca.com/rss/futbol/osasuna.xml": "Deporte",
    "https://objetos.estaticos-marca.com/rss/futbol/real-madrid.xml": "Deporte",
    "https://objetos.estaticos-marca.com/rss/futbol/real-sociedad.xml": "Deporte",
    "https://objetos.estaticos-marca.com/rss/futbol/sevilla.xml": "Deporte",
    "https://objetos.estaticos-marca.com/rss/futbol/valencia.xml": "Deporte",
    "https://objetos.estaticos-marca.com/rss/futbol/valladolid.xml": "Deporte",
    "https://objetos.estaticos-marca.com/rss/futbol/villarreal.xml": "Deporte",

    # Antena 3 2
    "https://www.antena3.com/noticias/rss/4043815.xml": "Sociedad",
    "https://www.antena3.com/noticias/rss/4013050.xml": "Sociedad",

    # El Mundo 1
    "https://e00-elmundo.uecdn.es/elmundo/rss/portada.xml": "Sociedad",

    # La Vanguardia 11
    "https://www.lavanguardia.com/rss/home.xml": "Sociedad",
    "https://www.lavanguardia.com/rss/internacional.xml": "Política",
    "https://www.lavanguardia.com/rss/politica.xml": "Política",
    "https://www.lavanguardia.com/rss/vida.xml": "Sociedad",
    "https://www.lavanguardia.com/rss/deportes.xml": "Deporte",
    "https://www.lavanguardia.com/rss/economia.xml": "Economía, negocios y finanzas",
    "https://www.lavanguardia.com/rss/opinion.xml": "Política",
    "https://www.lavanguardia.com/rss/cultura.xml": "Artes, cultura, entretenimiento y medios",
    "https://www.lavanguardia.com/rss/gente.xml": "Artes, cultura, entretenimiento y medios",
    "https://www.lavanguardia.com/rss/sucesos.xml": "Policía y justicia",
    "https://www.lavanguardia.com/rss/participacion.xml": "Sociedad",
    # Fuentes adicionales para cobertura total IPTC
    "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/internacional/portada": "Conflicto, guerra y paz",
    "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/educacion/portada": "Educación",
    "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/clima-y-medio-ambiente/portada": "Medio ambiente",
    "https://www.abc.es/rss/2.0/sociedad/sucesos/": "Catástrofes y accidentes",
    "https://www.abc.es/rss/2.0/sociedad/religion/": "Religión y culto",
    "https://www.expansion.com/rss/economia/empleo.xml": "Mano de obra",
    "https://www.eltiempo.es/noticias/feed": "Meteorología",

    # 20minutos 1
    "https://www.20minutos.es/rss/": "Sociedad",

    # La Moncloa (fuente oficial) 6
    "https://www.lamoncloa.gob.es/paginas/rss.aspx?tipo=1": "Política",
    "https://www.lamoncloa.gob.es/paginas/rss.aspx?tipo=2": "Política",
    "https://www.lamoncloa.gob.es/paginas/rss.aspx?tipo=32": "Política",
    "https://www.lamoncloa.gob.es/paginas/rss.aspx?tipo=15": "Política",
    "https://www.lamoncloa.gob.es/paginas/rss.aspx?tipo=16": "Política",
    "https://www.lamoncloa.gob.es/paginas/rss.aspx?tipo=17": "Política"
}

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

def obtener_sinonimos_ia(keyword: str, category: Optional[str] = None) -> List[str]:
    """
    Genera términos relacionados dinámicamente utilizando el motor léxico de Datamuse.
    Utiliza el contexto de la categoría para asegurar que los términos pertenezcan al mismo ámbito.
    Retorna siempre la palabra original más sus sinónimos.
    """
    kw = keyword.lower().strip()
    if kw == "ia":
        kw = "artificial intelligence"
    
    if kw == "sintetica":
        return ["sintetica"]
    cat_ctx = category.lower().strip() if category else ""

    try:
        # Usamos Datamuse con parámetros dinámicos. 
        # ml (means like) proporciona la relación semántica más fuerte.
        # Eliminamos v=es para permitir sinónimos multilingües (como inglés)
        url = f"https://api.datamuse.com/words?ml={kw}&max=20"
        if cat_ctx:
            url += f"&topics={cat_ctx.replace(' ', '+')}"
            
        resp = requests.get(url, timeout=5)
        if resp.ok:
            data = resp.json()
            # Limpiamos resultados: solo palabras, sin la original, máximo 9 sugerencias
            encontrados = []
            for item in data:
                word = item.get('word', '').lower()
                score = item.get('score', 0)

                # --- COMPROBACIÓN DINÁMICA DE CALIDAD ---
                # 1. Bajamos el 'score' a 300 para ser más inclusivos con términos relacionados
                #    especialmente al abrir la búsqueda a otros idiomas.
                # 2. Filtramos términos que no sean alfabéticos (esto elimina automáticamente códigos como acad, ntis, nim).
                #    Permitimos espacios para términos compuestos (ej: "gobierno local").
                # 3. Bajamos la longitud a 2 para permitir siglas (IA, AI, etc.)
                if (word != kw and word not in encontrados and score > 300 and 
                    len(word) > 1 and word.replace(" ", "").isalpha()):
                    encontrados.append(word)
                if len(encontrados) >= 9: break
            
            return [kw] + encontrados
    except Exception as exc:
        print(f"[rss_engine] Error en generación dinámica por IA: {exc}")
    
    # Fallback básico si falla la conexión
    return [kw]


# ---------------------------------------------------------------------------
# Procesamiento principal RSS
# ---------------------------------------------------------------------------

def _tarea_procesar_fuente_rss(url: str, terminos_ia: List[str], categoria: str) -> List[dict]:
    """Función de apoyo para procesar una fuente RSS individual en un hilo."""
    local_encontradas = []
    try:
        feed = feedparser.parse(url, agent=random.choice(USER_AGENTS))
        for entrada in feed.entries:
            titulo = limpiar_texto(str(getattr(entrada, "title", "Sin título")))
            link = str(getattr(entrada, "link", "#"))
            resumen_raw = getattr(entrada, "description", getattr(entrada, "summary", ""))
            resumen = limpiar_texto(resumen_raw)


            for entrada in feed.entries:
                titulo = limpiar_texto(str(getattr(entrada, "title", "Sin título")))
                link = str(getattr(entrada, "link", "#"))
                resumen_raw = getattr(entrada, "description", getattr(entrada, "summary", ""))
                resumen = limpiar_texto(resumen_raw)

                print("----- RSS ITEM -----")
                print("TITLE:", titulo)
                print("SUMMARY:", resumen)
                print("LINK:", link)
                print("--------------------")
            texto_rss = (titulo + " " + resumen).lower()
            
            # Optimización: Comprobar primero en el RSS (título/resumen)
            # Solo si no hay match, intentamos obtener el contenido web (operación costosa)
            match = any(re.search(rf"\b{re.escape(term)}\b", texto_rss, re.IGNORECASE) for term in terminos_ia)
            
            if not match:
                contenido_web = obtener_contenido_noticia(link)
                match = any(re.search(rf"\b{re.escape(term)}\b", contenido_web, re.IGNORECASE) for term in terminos_ia)

            if match:
                local_encontradas.append({
                    "titulo": titulo,
                    "link": link,
                    "resumen": resumen[:180] + ("..." if len(resumen) > 180 else ""),
                    "categoria": categoria,
                })
    except Exception as exc:
        print(f"[rss_engine] Error procesando fuente {url}: {exc}")
    return local_encontradas


def procesar_rss_y_clasificar(
    keyword: str | List[str],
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
    if isinstance(keyword, list):
        terminos_ia = keyword
    else:
        terminos_ia = obtener_sinonimos_ia(keyword)

    if noticias_pre_cargadas is not None:
        encontradas = []
        for n in noticias_pre_cargadas:
            # Buscamos en título y resumen (ya normalizados)
            texto_busqueda = (n["titulo"] + " " + n.get("resumen", "")).lower()
            if any(re.search(rf"\b{re.escape(term)}\b", texto_busqueda, re.IGNORECASE) for term in terminos_ia):
                # Aseguramos que la categoría sea la de la alerta para la notificación
                n_copy = n.copy()
                n_copy["categoria"] = categoria
                encontradas.append(n_copy)
        return encontradas, terminos_ia

    if not fuentes:
        fuentes = FUENTES_DEFAULT

    encontradas: List[dict] = []

    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = [executor.submit(_tarea_procesar_fuente_rss, url, terminos_ia, categoria) for url in fuentes]
        for future in as_completed(futures):
            encontradas.extend(future.result())

    return encontradas, terminos_ia


def _tarea_procesar_fuente_general(url: str, categoria: str) -> List[dict]:
    """Función de apoyo para el procesamiento global de fuentes en hilos."""
    local_encontradas = []
    try:
        feed = feedparser.parse(url, agent=random.choice(USER_AGENTS))
        for entrada in feed.entries:
            titulo = limpiar_texto(str(getattr(entrada, "title", "Sin título")))
            link = str(getattr(entrada, "link", "#"))
            resumen_raw = getattr(entrada, "description", getattr(entrada, "summary", ""))
            resumen = limpiar_texto(resumen_raw)
            local_encontradas.append({
                "titulo": titulo,
                "link": link,
                "categoria": categoria,
                "resumen": resumen[:180] + ("..." if len(resumen) > 180 else "")
            })
    except Exception as exc:
        print(f"[rss_engine] Error en lectura global de {url} (cat={categoria}): {exc}")
    return local_encontradas


def procesar_todas_las_fuentes_general(fuentes: Optional[List[str]] = None) -> List[dict]:
    """
    Procesa todos los canales RSS configurados de forma global
    Asigna categorías automáticamente basándose en la URL o descriptores comunes.
    """
    if fuentes is None:
        fuentes_dict = FUENTES_DEFAULT
    else:
        # Buscamos la categoría en FUENTES_DEFAULT o usamos 'Sociedad' como fallback
        fuentes_dict = {}
        for url in fuentes:
            cat = FUENTES_DEFAULT.get(url, "Sociedad")
            fuentes_dict[url] = cat

    encontradas: List[dict] = []

    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = [executor.submit(_tarea_procesar_fuente_general, url, cat) for url, cat in fuentes_dict.items()]
        for future in as_completed(futures):
            encontradas.extend(future.result())

    return encontradas
