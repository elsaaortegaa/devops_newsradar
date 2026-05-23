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
from enum import Enum
from typing import Dict, List, Optional, Tuple

import feedparser
import requests
from bs4 import BeautifulSoup

# ---------------------------------------------------------------------------
# Fuentes RSS por defecto (Objetivo 4 del enunciado)
# Se incluyen fuentes de al menos 10 medios distintos cubriendo categorías IPTC
# ---------------------------------------------------------------------------


class CategoriasIPTC(str, Enum):
    POLITICA = "Política"
    CIENCIA_TECNOLOGIA = "Ciencia y tecnología"
    ECONOMIA_FINANZAS = "Economía, negocios y finanzas"
    ARTES_CULTURA = "Artes, cultura, entretenimiento y medios"
    DEPORTE = "Deporte"
    SALUD = "Salud"
    SOCIEDAD = "Sociedad"
    ESTILO_VIDA_TIEMPO_LIBRE = "Estilo de vida y tiempo libre"


FUENTES_DEFAULT: Dict[str, str] = {
    # RTVE 20
    "https://www.rtve.es/rss/temas_noticias.xml": CategoriasIPTC.SOCIEDAD,
    "https://api2.rtve.es/rss/temas_andalucia.xml": CategoriasIPTC.SOCIEDAD,
    "https://api2.rtve.es/rss/temas_aragon.xml": CategoriasIPTC.SOCIEDAD,
    "https://api2.rtve.es/rss/temas_asturias.xml": CategoriasIPTC.SOCIEDAD,
    "https://api2.rtve.es/rss/temas_canarias.xml": CategoriasIPTC.SOCIEDAD,
    "https://api2.rtve.es/rss/temas_cantabria.xml": CategoriasIPTC.SOCIEDAD,
    "https://api2.rtve.es/rss/temas_castilla-mancha.xml": CategoriasIPTC.SOCIEDAD,
    "https://api2.rtve.es/rss/temas_castilla-leon.xml": CategoriasIPTC.SOCIEDAD,
    "https://api2.rtve.es/rss/temas_cataluna.xml": CategoriasIPTC.SOCIEDAD,
    "https://api2.rtve.es/rss/temas_comunidad-valenciana.xml": CategoriasIPTC.SOCIEDAD,
    "https://api2.rtve.es/rss/temas_extremadura.xml": CategoriasIPTC.SOCIEDAD,
    "https://api2.rtve.es/rss/temas_galicia.xml": CategoriasIPTC.SOCIEDAD,
    "https://api2.rtve.es/rss/temas_murcia.xml": CategoriasIPTC.SOCIEDAD,
    "https://api2.rtve.es/rss/temas_navarra.xml": CategoriasIPTC.SOCIEDAD,
    "https://api2.rtve.es/rss/temas_pais-vasco.xml": CategoriasIPTC.SOCIEDAD,
    "https://api2.rtve.es/rss/temas_rioja.xml": CategoriasIPTC.SOCIEDAD,
    "https://api2.rtve.es/rss/temas_comunidad-madrid.xml": CategoriasIPTC.SOCIEDAD,
    "https://api2.rtve.es/rss/temas_ceuta.xml": CategoriasIPTC.SOCIEDAD,
    "https://api2.rtve.es/rss/temas_melilla.xml": CategoriasIPTC.SOCIEDAD,
    "https://www.rtve.es/rss/temas_illes-balears.xml": CategoriasIPTC.SOCIEDAD,
    # El País 10
    "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/portada": CategoriasIPTC.SOCIEDAD,
    "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/argentina/portada": CategoriasIPTC.POLITICA,
    "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/sociedad/portada": CategoriasIPTC.SOCIEDAD,
    "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/tecnologia/portada": CategoriasIPTC.CIENCIA_TECNOLOGIA,
    "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/deportes/portada": CategoriasIPTC.DEPORTE,
    "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/gente/portada": CategoriasIPTC.SOCIEDAD,
    "https://feeds.elpais.com/mrss-s/list/ep/site/elpais.com/section/gastronomia": CategoriasIPTC.ARTES_CULTURA,
    "https://feeds.elpais.com/mrss-s/list/ep/site/elpais.com/section/eps": CategoriasIPTC.ARTES_CULTURA,
    "https://feeds.elpais.com/mrss-s/list/ep/site/elpais.com/section/elviajero": CategoriasIPTC.ARTES_CULTURA,
    "https://feeds.elpais.com/mrss-s/list/ep/site/elpais.com/section/ideas": CategoriasIPTC.ARTES_CULTURA,
    # ABC 7
    "https://www.abc.es/rss/2.0/espana/": CategoriasIPTC.POLITICA,
    "https://www.abc.es/rss/2.0/economia/": CategoriasIPTC.ECONOMIA_FINANZAS,
    "https://www.abc.es/rss/2.0/espana/casa-real/": CategoriasIPTC.POLITICA,
    "https://www.abc.es/rss/2.0/economia/inmobiliario/": CategoriasIPTC.ECONOMIA_FINANZAS,
    "https://www.abc.es/rss/2.0/cultura/musica/": CategoriasIPTC.ARTES_CULTURA,
    "https://www.abc.es/rss/2.0/internacional/": CategoriasIPTC.POLITICA,
    "https://www.abc.es/rss/2.0/salud/": CategoriasIPTC.SALUD,
    # Europa Press 1
    "https://www.europapress.es/rss/rss.aspx?ch=00066": CategoriasIPTC.SOCIEDAD,
    # El Confidencial 20
    "https://rss.elconfidencial.com/espana/": CategoriasIPTC.POLITICA,
    "https://rss.elconfidencial.com/economia/": CategoriasIPTC.ECONOMIA_FINANZAS,
    "https://rss.elconfidencial.com/mercados/": CategoriasIPTC.ECONOMIA_FINANZAS,
    "https://rss.elconfidencial.com/empresas/": CategoriasIPTC.ECONOMIA_FINANZAS,
    "https://rss.elconfidencial.com/vivienda/": CategoriasIPTC.ECONOMIA_FINANZAS,
    "https://rss.elconfidencial.com/tags/otros/moviles-8601/": CategoriasIPTC.CIENCIA_TECNOLOGIA,
    "https://rss.elconfidencial.com/mercados/fondos-de-inversion/": CategoriasIPTC.CIENCIA_TECNOLOGIA,
    "https://rss.elconfidencial.com/deportes/futbol/": CategoriasIPTC.DEPORTE,
    "https://rss.elconfidencial.com/deportes/baloncesto/": CategoriasIPTC.DEPORTE,
    "https://rss.elconfidencial.com/deportes/formula-1/": CategoriasIPTC.DEPORTE,
    "https://rss.elconfidencial.com/deportes/tenis/": CategoriasIPTC.DEPORTE,
    "https://rss.elconfidencial.com/deportes/ciclismo/": CategoriasIPTC.DEPORTE,
    "https://rss.elconfidencial.com/deportes/golf/": CategoriasIPTC.DEPORTE,
    "https://rss.elconfidencial.com/tags/otros/libros-5344/": CategoriasIPTC.ARTES_CULTURA,
    "https://rss.elconfidencial.com/tags/otros/arte-6092/": CategoriasIPTC.ARTES_CULTURA,
    "https://rss.elconfidencial.com/tags/otros/cine-7354/": CategoriasIPTC.ARTES_CULTURA,
    "https://rss.alimente.elconfidencial.com/nutricion/": CategoriasIPTC.SALUD,
    "https://rss.alimente.elconfidencial.com/gastronomia-y-cocina/": CategoriasIPTC.ESTILO_VIDA_TIEMPO_LIBRE,
    "https://rss.alimente.elconfidencial.com/recetas/": CategoriasIPTC.ESTILO_VIDA_TIEMPO_LIBRE,
    "https://rss.elconfidencial.com/tags/temas/apps-9337/": CategoriasIPTC.CIENCIA_TECNOLOGIA,
    # Marca (Deporte) 21
    "https://e00-marca.uecdn.es/rss/portada.xml": CategoriasIPTC.DEPORTE,
    "https://objetos.estaticos-marca.com/rss/futbol/alaves.xml": CategoriasIPTC.DEPORTE,
    "https://objetos.estaticos-marca.com/rss/futbol/athletic.xml": CategoriasIPTC.DEPORTE,
    "https://objetos.estaticos-marca.com/rss/futbol/atletico.xml": CategoriasIPTC.DEPORTE,
    "https://objetos.estaticos-marca.com/rss/futbol/barcelona.xml": CategoriasIPTC.DEPORTE,
    "https://objetos.estaticos-marca.com/rss/futbol/betis.xml": CategoriasIPTC.DEPORTE,
    "https://objetos.estaticos-marca.com/rss/futbol/celta.xml": CategoriasIPTC.DEPORTE,
    "https://objetos.estaticos-marca.com/rss/futbol/eibar.xml": CategoriasIPTC.DEPORTE,
    "https://objetos.estaticos-marca.com/rss/futbol/espanyol.xml": CategoriasIPTC.DEPORTE,
    "https://objetos.estaticos-marca.com/rss/futbol/getafe.xml": CategoriasIPTC.DEPORTE,
    "https://objetos.estaticos-marca.com/rss/futbol/granada.xml": CategoriasIPTC.DEPORTE,
    "https://objetos.estaticos-marca.com/rss/futbol/leganes.xml": CategoriasIPTC.DEPORTE,
    "https://objetos.estaticos-marca.com/rss/futbol/levante.xml": CategoriasIPTC.DEPORTE,
    "https://objetos.estaticos-marca.com/rss/futbol/mallorca.xml": CategoriasIPTC.DEPORTE,
    "https://objetos.estaticos-marca.com/rss/futbol/osasuna.xml": CategoriasIPTC.DEPORTE,
    "https://objetos.estaticos-marca.com/rss/futbol/real-madrid.xml": CategoriasIPTC.DEPORTE,
    "https://objetos.estaticos-marca.com/rss/futbol/real-sociedad.xml": CategoriasIPTC.DEPORTE,
    "https://objetos.estaticos-marca.com/rss/futbol/sevilla.xml": CategoriasIPTC.DEPORTE,
    "https://objetos.estaticos-marca.com/rss/futbol/valencia.xml": CategoriasIPTC.DEPORTE,
    "https://objetos.estaticos-marca.com/rss/futbol/valladolid.xml": CategoriasIPTC.DEPORTE,
    "https://objetos.estaticos-marca.com/rss/futbol/villarreal.xml": CategoriasIPTC.DEPORTE,
    # Antena 3 2
    "https://www.antena3.com/noticias/rss/4043815.xml": CategoriasIPTC.SOCIEDAD,
    "https://www.antena3.com/noticias/rss/4013050.xml": CategoriasIPTC.SOCIEDAD,
    # El Mundo 1
    "https://e00-elmundo.uecdn.es/elmundo/rss/portada.xml": CategoriasIPTC.SOCIEDAD,
    # La Vanguardia 11
    "https://www.lavanguardia.com/rss/home.xml": CategoriasIPTC.SOCIEDAD,
    "https://www.lavanguardia.com/rss/internacional.xml": CategoriasIPTC.POLITICA,
    "https://www.lavanguardia.com/rss/politica.xml": CategoriasIPTC.POLITICA,
    "https://www.lavanguardia.com/rss/vida.xml": CategoriasIPTC.SOCIEDAD,
    "https://www.lavanguardia.com/rss/deportes.xml": CategoriasIPTC.DEPORTE,
    "https://www.lavanguardia.com/rss/economia.xml": CategoriasIPTC.ECONOMIA_FINANZAS,
    "https://www.lavanguardia.com/rss/opinion.xml": CategoriasIPTC.POLITICA,
    "https://www.lavanguardia.com/rss/cultura.xml": CategoriasIPTC.ARTES_CULTURA,
    "https://www.lavanguardia.com/rss/gente.xml": CategoriasIPTC.ARTES_CULTURA,
    "https://www.lavanguardia.com/rss/sucesos.xml": "Policía y justicia",
    "https://www.lavanguardia.com/rss/participacion.xml": CategoriasIPTC.SOCIEDAD,
    # Fuentes adicionales para cobertura total IPTC
    "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/internacional/portada": "Conflicto, guerra y paz",
    "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/educacion/portada": "Educación",
    "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/clima-y-medio-ambiente/portada": "Medio ambiente",
    "https://www.abc.es/rss/2.0/sociedad/sucesos/": "Catástrofes y accidentes",
    "https://www.abc.es/rss/2.0/sociedad/religion/": "Religión y culto",
    "https://www.expansion.com/rss/economia/empleo.xml": "Mano de obra",
    "https://www.eltiempo.es/noticias/feed": "Meteorología",
    # 20minutos 1
    "https://www.20minutos.es/rss/": CategoriasIPTC.SOCIEDAD,
    # La Moncloa (fuente oficial) 6
    "https://www.lamoncloa.gob.es/paginas/rss.aspx?tipo=1": CategoriasIPTC.POLITICA,
    "https://www.lamoncloa.gob.es/paginas/rss.aspx?tipo=2": CategoriasIPTC.POLITICA,
    "https://www.lamoncloa.gob.es/paginas/rss.aspx?tipo=32": CategoriasIPTC.POLITICA,
    "https://www.lamoncloa.gob.es/paginas/rss.aspx?tipo=15": CategoriasIPTC.POLITICA,
    "https://www.lamoncloa.gob.es/paginas/rss.aspx?tipo=16": CategoriasIPTC.POLITICA,
    "https://www.lamoncloa.gob.es/paginas/rss.aspx?tipo=17": CategoriasIPTC.POLITICA,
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
                word = item.get("word", "").lower()
                score = item.get("score", 0)

                # --- COMPROBACIÓN DINÁMICA DE CALIDAD ---
                # 1. Bajamos el 'score' a 300 para ser más inclusivos con términos relacionados
                #    especialmente al abrir la búsqueda a otros idiomas.
                # 2. Filtramos términos que no sean alfabéticos (esto elimina automáticamente códigos como acad, ntis, nim).
                #    Permitimos espacios para términos compuestos (ej: "gobierno local").
                # 3. Bajamos la longitud a 2 para permitir siglas (IA, AI, etc.)
                if (
                    word != kw
                    and word not in encontrados
                    and score > 300
                    and len(word) > 1
                    and word.replace(" ", "").isalpha()
                ):
                    encontrados.append(word)
                if len(encontrados) >= 9:
                    break

            return [kw] + encontrados
    except Exception as exc:
        print(f"[rss_engine] Error en generación dinámica por IA: {exc}")

    # Fallback básico si falla la conexión
    return [kw]


# ---------------------------------------------------------------------------
# Procesamiento principal RSS
# ---------------------------------------------------------------------------


def _tarea_procesar_fuente_rss(
    url: str, terminos_ia: List[str], categoria: str
) -> List[dict]:
    """Función de apoyo para procesar una fuente RSS individual en un hilo."""
    local_encontradas = []
    try:
        feed = feedparser.parse(url, agent=random.choice(USER_AGENTS))
        for entrada in feed.entries:
            titulo = limpiar_texto(str(getattr(entrada, "title", "Sin título")))
            link = str(getattr(entrada, "link", "#"))
            resumen_raw = getattr(
                entrada, "description", getattr(entrada, "summary", "")
            )
            resumen = limpiar_texto(resumen_raw)

            texto_rss = (titulo + " " + resumen).lower()

            # Optimización: Comprobar primero en el RSS (título/resumen)
            # Solo si no hay match, intentamos obtener el contenido web (operación costosa)
            match = any(
                re.search(rf"\b{re.escape(term)}\b", texto_rss, re.IGNORECASE)
                for term in terminos_ia
            )

            if not match:
                contenido_web = obtener_contenido_noticia(link)
                match = any(
                    re.search(rf"\b{re.escape(term)}\b", contenido_web, re.IGNORECASE)
                    for term in terminos_ia
                )

            if match:
                local_encontradas.append(
                    {
                        "titulo": titulo,
                        "link": link,
                        "resumen": resumen[:180]
                        + ("..." if len(resumen) > 180 else ""),
                        "categoria": categoria,
                    }
                )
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
            if any(
                re.search(rf"\b{re.escape(term)}\b", texto_busqueda, re.IGNORECASE)
                for term in terminos_ia
            ):
                # Aseguramos que la categoría sea la de la alerta para la notificación
                n_copy = n.copy()
                n_copy["categoria"] = categoria
                encontradas.append(n_copy)
        return encontradas, terminos_ia

    if not fuentes:
        fuentes = FUENTES_DEFAULT

    encontradas: List[dict] = []

    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = [
            executor.submit(_tarea_procesar_fuente_rss, url, terminos_ia, categoria)
            for url in fuentes
        ]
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
            resumen_raw = getattr(
                entrada, "description", getattr(entrada, "summary", "")
            )
            resumen = limpiar_texto(resumen_raw)
            local_encontradas.append(
                {
                    "titulo": titulo,
                    "link": link,
                    "resumen": resumen[:180] + ("..." if len(resumen) > 180 else ""),
                    "source_url": url,
                }
            )
    except Exception as exc:
        print(f"[rss_engine] Error en lectura global de {url} (cat={categoria}): {exc}")
    return local_encontradas


def procesar_todas_las_fuentes_general(
    fuentes: Optional[List[str]] = None,
) -> List[dict]:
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
        futures = [
            executor.submit(_tarea_procesar_fuente_general, url, cat)
            for url, cat in fuentes_dict.items()
        ]
        for future in as_completed(futures):
            encontradas.extend(future.result())

    return encontradas
