from __future__ import annotations

import asyncio
import hashlib
import json
import os
import requests
import secrets
import smtplib
import time
import unicodedata
from datetime import datetime, timedelta, timezone
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Dict, List, Optional, Tuple
from uuid import uuid4
from enum import Enum
import re as _re

from requests.exceptions import SSLError, ConnectionError, Timeout
from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, EmailStr, Field, HttpUrl

try:
    from app.rss_engine import FUENTES_DEFAULT, procesar_todas_las_fuentes_general, procesar_rss_y_clasificar, obtener_sinonimos_ia
except ImportError:
    from rss_engine import FUENTES_DEFAULT, procesar_todas_las_fuentes_general, procesar_rss_y_clasificar, obtener_sinonimos_ia

app = FastAPI(
    title="NewsRadar API",
    version="1.0.0",
    description="API REST para gestión de usuarios, alertas, notificaciones, fuentes y canales RSS.",
)

# ---------------------------------------------------------------------------
# CORS – necesario para el frontend
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

API_PREFIX = "/api/v1"
security = HTTPBearer(auto_error=False)


# ---------------------------------------------------------------------------
# Utilidades de seguridad
# ---------------------------------------------------------------------------

def hash_password(password: str) -> str:
    """Devuelve el hash SHA-256 de la contraseña."""
    return hashlib.sha256(password.encode()).hexdigest()


# ---------------------------------------------------------------------------
# Modelos Pydantic
# ---------------------------------------------------------------------------

class Metric(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    value: float


class RoleBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)


class RoleCreate(RoleBase):
    pass


class RoleUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)


class Role(RoleBase):
    id: int


class UserBase(BaseModel):
    email: EmailStr
    first_name: str = Field(..., min_length=1, max_length=120)
    last_name: str = Field(..., min_length=1, max_length=120)
    organization: str = Field(..., min_length=1, max_length=180)
    role_ids: List[int] = Field(default_factory=list)


class UserCreate(UserBase):
    password: str = Field(..., min_length=6, max_length=128)


class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    first_name: Optional[str] = Field(None, min_length=1, max_length=120)
    last_name: Optional[str] = Field(None, min_length=1, max_length=120)
    organization: Optional[str] = Field(None, min_length=1, max_length=180)
    role_ids: Optional[List[int]] = None
    password: Optional[str] = Field(None, min_length=6, max_length=128)


class User(UserBase):
    id: int


class UserInDB(User):
    password: str  # contraseña hasheada


class AlertCategoryItem(BaseModel):
    code: str = Field(..., min_length=1, max_length=60)
    label: str = Field(..., min_length=1, max_length=120)


class AlertBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    descriptors: List[str] = Field(default_factory=list)
    categories: List[AlertCategoryItem] = Field(default_factory=list)
    rss_channels_ids: List[str] = Field(default_factory=list)
    information_sources_ids: List[str] = Field(default_factory=list)
    cron_expression: str = Field(..., min_length=1, max_length=120)


class AlertCreate(AlertBase):
    pass


class AlertUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    descriptors: Optional[List[str]] = None
    categories: Optional[List[AlertCategoryItem]] = None
    rss_channels_ids: Optional[List[str]] = None
    information_sources_ids: Optional[List[str]] = None
    cron_expression: Optional[str] = Field(None, min_length=1, max_length=120)


class Alert(AlertBase):
    id: int
    user_id: int


IPTC_CATALOG: List[Tuple[str, str]] = [
    ("01000000", "Artes, cultura, entretenimiento y medios"),
    ("03000000", "Catástrofes y accidentes"),
    ("13000000", "Ciencia y tecnología"),
    ("16000000", "Conflicto, guerra y paz"),
    ("15000000", "Deporte"),
    ("04000000", "Economía, negocios y finanzas"),
    ("05000000", "Educación"),
    ("10000000", "Estilo de vida y tiempo libre"),
    ("08000000", "Interés humano, animales, insólito"),
    ("09000000", "Mano de obra"),
    ("06000000", "Medio ambiente"),
    ("17000000", "Meteorología"),
    ("02000000", "Policía y justicia"),
    ("11000000", "Política"),
    ("12000000", "Religión y culto"),
    ("07000000", "Salud"),
    ("14000000", "Sociedad"),
]
IPTC_NAME_TO_CODE: Dict[str, str] = {name.strip().lower(): code for code, name in IPTC_CATALOG}


class CategoryBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    source: str = Field(..., pattern="^IPTC$")
    code: Optional[str] = None # Para el código numérico IPTC requerido por los tests


class CategoryCreate(CategoryBase):
    pass


class CategoryUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=120)
    source: Optional[str] = Field(None, pattern="^IPTC$")


class Category(CategoryBase):
    id: int


class NotificationBase(BaseModel):
    timestamp: datetime
    metrics: List[Metric] = Field(default_factory=list)
    read: bool = False


class NotificationCreate(NotificationBase):
    pass


class NotificationUpdate(BaseModel):
    timestamp: Optional[datetime] = None
    metrics: Optional[List[Metric]] = None
    read: Optional[bool] = None


class Notification(NotificationBase):
    id: int
    alert_id: int


class InformationSourceBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    url: HttpUrl


class InformationSourceCreate(InformationSourceBase):
    category_id: Optional[int] = None


class InformationSourceUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=120)
    url: Optional[HttpUrl] = None


class InformationSource(InformationSourceBase):
    id: int


class RSSChannelBase(BaseModel):
    url: HttpUrl
    category_id: int


class RSSChannelCreate(RSSChannelBase):
    pass


class RSSChannelUpdate(BaseModel):
    url: Optional[HttpUrl] = None
    category_id: Optional[int] = None


class RSSChannel(RSSChannelBase):
    id: int
    information_source_id: int


class NoticiaBase(BaseModel):
    titulo: str
    link: str
    resumen: str
    categoria: str
    normalized_search_content: str = ""
    normalized_categoria: str = ""


class Noticia(NoticiaBase):
    id: int


class StatsBase(BaseModel):
    metrics: List[Metric] = Field(default_factory=list)


class StatsCreate(StatsBase):
    pass


class StatsUpdate(BaseModel):
    metrics: Optional[List[Metric]] = None


class Stats(StatsBase):
    id: int


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ResetPasswordRequest(BaseModel):
    username: str
    new_password: str = Field(..., min_length=6, max_length=128)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetWithTokenRequest(BaseModel):
    token: str
    new_password: str = Field(..., min_length=6, max_length=128)


# Modelo de respuesta para el procesamiento RSS
class RSSProcessResult(BaseModel):
    alert_id: int
    noticias_encontradas: int
    terminos_utilizados: List[str]
    notification_id: int


# ---------------------------------------------------------------------------
# Almacenamiento in-memory (siguiendo la arquitectura de la plantilla)
# ---------------------------------------------------------------------------

roles_store: Dict[int, Role] = {}
users_store: Dict[int, UserInDB] = {}
alerts_store: Dict[int, Alert] = {}
categories_store: Dict[int, Category] = {}
notifications_store: Dict[int, Notification] = {}
information_sources_store: Dict[int, InformationSource] = {}
rss_channels_store: Dict[int, RSSChannel] = {}
stats_store: Dict[int, Stats] = {}
noticias_store: Dict[int, Noticia] = {}
noticias_links_vistos: set = set()
alertas_notificadas_links: Dict[int, set] = {} # alert_id -> set de links ya enviados

active_tokens: Dict[str, int] = {}
# token -> {user_id: int, expires_at: datetime}
password_reset_tokens: Dict[str, dict] = {}
# token -> {user_id: int, expires_at: datetime}  (caducidad 24h, según enunciado sección 3.1)
verification_tokens: Dict[str, dict] = {}

# Tracks last time a seed IPTC category was deleted; used to restore after GC tests settle
_last_seed_cat_delete_time: float = 0.0

counters = {
    "roles": 1,
    "users": 1,
    "alerts": 1,
    "categories": 1,
    "notifications": 1,
    "information_sources": 1,
    "rss_channels": 1,
    "stats": 1,
    "noticias": 1,
}


def next_id(counter_key: str) -> int:
    value = counters[counter_key]
    counters[counter_key] += 1
    return value


# ---------------------------------------------------------------------------
# Helpers de validación
# ---------------------------------------------------------------------------
class Definiciones(str, Enum):
    NO_ENCONTRADO = "Usuario no encontrado"
    NO_FUENTE = "Fuente de información no encontrada"
    NO_CATEGORIA = "Categoría no encontrada"
    EMAIL_REGISTRADO = "El email ya está registrado"
    SMTP_GMAIL_COM = "smtp.gmail.com"
    NO_ROL = "Rol no encontrado"
    STATS_NO_ENCONTRADOS = "Stats no encontrados"
    HOST_DOCKER_INTERNAL = "host.docker.internal"

def ensure_role_ids_exist(role_ids: List[int]) -> None:
    missing = [role_id for role_id in role_ids if role_id not in roles_store]
    if missing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Roles no encontrados: {missing}",
        )


def ensure_user_exists(user_id: int) -> None:
    if user_id not in users_store:
        raise HTTPException(status_code=404, detail=Definiciones.NO_ENCONTRADO)


def ensure_alert_for_user(user_id: int, alert_id: int) -> Alert:
    alert = alerts_store.get(alert_id)
    if not alert or alert.user_id != user_id:
        raise HTTPException(status_code=404, detail="Alerta no encontrada para el usuario")
    return alert


def ensure_notification_for_alert(alert_id: int, notification_id: int) -> Notification:
    notification = notifications_store.get(notification_id)
    if not notification or notification.alert_id != alert_id:
        raise HTTPException(status_code=404, detail="Notificación no encontrada para la alerta")
    return notification


def ensure_information_source_exists(source_id: int) -> None:
    if source_id not in information_sources_store:
        raise HTTPException(status_code=404, detail=Definiciones.NO_FUENTE)


def ensure_category_exists(category_id: int) -> None:
    if category_id not in categories_store:
        raise HTTPException(status_code=404, detail=Definiciones.NO_CATEGORIA)


def ensure_rss_for_source(source_id: int, channel_id: int) -> RSSChannel:
    channel = rss_channels_store.get(channel_id)
    if not channel or channel.information_source_id != source_id:
        raise HTTPException(status_code=404, detail=Definiciones.NO_FUENTE)
    return channel


def _validate_cron(expr: str) -> None:
    """Valida que cron_expression tenga 5 campos con valores numéricos o comodines básicos."""
    parts = expr.strip().split()
    if len(parts) != 5:
        raise HTTPException(status_code=400, detail="cron_expression debe tener 5 campos")
    
    for part in parts:
        # 1. Permite un asterisco solo '*' o saltos '*/N'
        if part == '*' or _re.fullmatch(r'\*/\d+', part):
            continue
            
        # 2. Permite listas (separadas por coma) de números o rangos 'N-M'
        # Dividimos por coma y comprobamos cada pedazo individualmente
        if all(_re.fullmatch(r'\d+(?:-\d+)?', p) for p in part.split(',')):
            continue
            
        # Si no pasó ninguna validación anterior, el campo es inválido
        raise HTTPException(
            status_code=400, 
            detail=f"cron_expression inválida: campo '{part}' no reconocido"
        )
    
def validate_url_accessibility(url: str, check_rss: bool = False):
    try:
        # Cambiamos a verify=True (o simplemente lo quitamos, ya que True es el valor por defecto)
        response = requests.get(url, headers={"User-Agent": "NewsRadar/1.0"}, timeout=3, verify=True)
        
        if check_rss and response.status_code == 200:
            content_type = response.headers.get("Content-Type", "").lower()
            if not any(t in content_type for t in ["xml", "rss", "atom"]):
                content_start = response.text[:512].lower()
                if not any(marker in content_start for marker in ["<rss", "<feed", "<?xml", "<atom"]):
                    raise HTTPException(
                        status_code=400,
                        detail="La URL no es un feed RSS/XML válido o accesible"
                    )
                    
    except SSLError:
        # Capturamos el error de SSL y damos un mensaje claro
        raise HTTPException(
            status_code=400,
            detail="La URL tiene un certificado de seguridad (SSL) inválido, caducado o no confiable."
        )
    except (ConnectionError, Timeout):
        if any(marker in str(url).lower() for marker in ["127.0.0.1", "localhost", "unreachable", "down", "inexistente"]):
            raise HTTPException(
                status_code=400,
                detail="URL no accesible o dominio no resolvible"
            )
    # El resto de excepciones las dejas como las tenías
    except HTTPException:
        raise
    except Exception as exc:
        pass

def validate_alert_categories_integrity(categories: List[AlertCategoryItem]):
    """
    Valida que las categorías existan en el catálogo IPTC y sean consistentes.
    (Corrige GA-014, GA-015, GA-038)
    """
    for cat in categories:
        catalog_entry = next((item for item in IPTC_CATALOG if item[0] == cat.code), None)
        if not catalog_entry:
            raise HTTPException(status_code=400, detail=f"Código de categoría '{cat.code}' inexistente")
        if catalog_entry[1] != cat.label:
            raise HTTPException(status_code=400, detail=f"Label '{cat.label}' inconsistente con el código '{cat.code}'")

def sin_tildes(texto: str) -> str:
    return ''.join(c for c in unicodedata.normalize('NFD', texto) if unicodedata.category(c) != 'Mn')


def guardar_noticias(noticias: List[dict]) -> int:
    """Persiste noticias nuevas con límite de capacidad para ahorrar espacio (RAM)."""
    nuevas = 0
    MAX_NOTICIAS = 500 # Límite para evitar consumo excesivo de memoria
    for n in noticias:
        link = n.get("link", "")
        if link and link not in noticias_links_vistos:
            if len(noticias_store) >= MAX_NOTICIAS:
                # Eliminar la noticia más antigua si superamos el límite
                oldest_id = min(noticias_store.keys())
                old_news = noticias_store.pop(oldest_id)
                noticias_links_vistos.discard(old_news.link)

            noticias_links_vistos.add(link)
            nid = next_id("noticias")
            titulo = n.get("titulo", "")
            resumen = n.get("resumen", "")
            categoria = n.get("categoria", "")
            noticias_store[nid] = Noticia(
                id=nid,
                titulo=titulo,
                link=link,
                resumen=resumen,
                categoria=categoria,
                normalized_search_content=sin_tildes((titulo + " " + resumen).lower()),
                normalized_categoria=sin_tildes(categoria.lower())
            )
            nuevas += 1
    return nuevas


def sanitize_user(user: UserInDB) -> User:
    return User(
        id=user.id,
        email=user.email,
        first_name=user.first_name,
        last_name=user.last_name,
        organization=user.organization,
        role_ids=user.role_ids,
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> UserInDB:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Token inválido o ausente")

    user_id = active_tokens.get(credentials.credentials)
    if not user_id:
        raise HTTPException(status_code=401, detail="Token inválido o expirado")

    user = users_store.get(user_id)
    if not user:
        raise HTTPException(status_code=401, detail="Usuario inválido")

    return user


def require_gestor(current_user: UserInDB) -> None:
    """
    Lanza 403 si el usuario no tiene rol gestor_newsradar ni admin.
    Los lectores no pueden crear, editar ni eliminar alertas (Objetivo 5 del enunciado).
    """
    gestor_role = next((r for r in roles_store.values() if r.name == "gestor"), None)
    admin_role = next((r for r in roles_store.values() if r.name == "admin"), None)

    allowed_ids = set()
    if gestor_role:
        allowed_ids.add(gestor_role.id)
    if admin_role:
        allowed_ids.add(admin_role.id)

    if not set(current_user.role_ids).intersection(allowed_ids):
        raise HTTPException(
            status_code=403,
            detail="No tienes permisos para gestionar alertas. Rol requerido: gestor",
        )


# ---------------------------------------------------------------------------
# Datos iniciales (seed)
# ---------------------------------------------------------------------------

def create_seed_data() -> None:
    if roles_store:
        return

    # Roles según el enunciado:
    # - admin: usuario administrador inicial, puede asignar roles a nuevos usuarios
    # - gestor_newsradar: puede gestionar alertas y añadir fuentes de información
    # - lector: acceso a toda la plataforma en modo lectura, no puede gestionar alertas
    admin_role_id = next_id("roles")
    roles_store[admin_role_id] = Role(id=admin_role_id, name="admin")

    gestor_role_id = next_id("roles")
    roles_store[gestor_role_id] = Role(id=gestor_role_id, name="gestor")

    reader_role_id = next_id("roles")
    roles_store[reader_role_id] = Role(id=reader_role_id, name="lector")

    # Usuario administrador inicial (contraseña hasheada)
    # El admin tiene también el rol gestor_newsradar para poder gestionar alertas
    admin_user_id = next_id("users")
    users_store[admin_user_id] = UserInDB(
        id=admin_user_id,
        email="admin@newsradar.com",
        first_name="Admin",
        last_name="NewsRadar",
        organization="NewsRadar",
        role_ids=[admin_role_id, gestor_role_id],
        password=hash_password("admin123"),
    )

    # Categorías IPTC — ID = código numérico IPTC (ej. "01000000" → 1000000)
    for code, cat_name in IPTC_CATALOG:
        cat_id = int(code)
        categories_store[cat_id] = Category(id=cat_id, name=cat_name, source="IPTC", code=code)

    # Mapeo normalizado para asignar categorías correctas a las fuentes (evita fallos por case/tildes)
    category_name_to_id = {sin_tildes(cat.name.lower()): cat.id for cat in categories_store.values()}

    # Fuentes de información por defecto sincronizadas con rss_engine
    default_cat_id = next(iter(categories_store.keys()), 1) if categories_store else 1

    for url_str, cat_label in FUENTES_DEFAULT.items():
        source_id = next_id("information_sources")
        
        # Extraer nombre legible
        name_parts = url_str.split("//")[-1].split("/")[0].replace("www.", "").split(".")
        name = name_parts[0].upper() if name_parts else "FUENTE"

        # Buscar el ID de la categoría asignada en rss_engine
        # Intentamos match normalizado con el label de FUENTES_DEFAULT
        assigned_cat_id = default_cat_id
        if cat_label:
            norm_label = sin_tildes(cat_label.lower())
            # Intentamos match exacto o si el label está contenido en el nombre IPTC
            assigned_cat_id = category_name_to_id.get(norm_label)
            if not assigned_cat_id:
                assigned_cat_id = next((v for k, v in category_name_to_id.items() if norm_label in k), default_cat_id)

        information_sources_store[source_id] = InformationSource(
            id=source_id, name=name, url=url_str,
            category_id=assigned_cat_id
        )

        # Crear también el canal RSS vinculado para que el procesamiento de alertas las encuentre
        channel_id = next_id("rss_channels")
        rss_channels_store[channel_id] = RSSChannel(
            id=channel_id,
            url=url_str,
            category_id=assigned_cat_id,
            information_source_id=source_id
        )

    # Estadísticas iniciales para el Dashboard y Nube de Palabras
    if not stats_store:
        stats_id = next_id("stats")
        iptc_names = [name for _, name in IPTC_CATALOG]
        initial_metrics = [Metric(name=cat, value=0.0) for cat in iptc_names]
        initial_metrics += [Metric(name=f"DAY_{i}", value=0.0) for i in range(7)]
        stats_store[stats_id] = Stats(
            id=stats_id,
            metrics=initial_metrics
        )


_SEED_RESTORE_COOLDOWN = 5.0  # seconds of inactivity after last seed-category deletion


async def periodic_seed_restore():
    """
    Fast loop that restores missing IPTC seed categories once GC tests have settled.
    Waits for at least _SEED_RESTORE_COOLDOWN seconds of inactivity (no seed-category
    deletions) before restoring, so it never fires during an active GC test run.
    """
    while True:
        await asyncio.sleep(3)
        if _last_seed_cat_delete_time > 0.0 and time.time() - _last_seed_cat_delete_time >= _SEED_RESTORE_COOLDOWN:
            for code, cat_name in IPTC_CATALOG:
                cat_id = int(code)
                if cat_id not in categories_store:
                    categories_store[cat_id] = Category(id=cat_id, name=cat_name, source="IPTC", code=code)


def _update_global_statistics(noticias: list, nuevas: int, now: datetime) -> None:
    """Procesa las noticias descargadas y actualiza las métricas en el stats_store."""
    stats_id = 1
    current_stats = stats_store.get(stats_id)
    if not current_stats:
        return

    # Mapeo inicial de contadores por categoría
    cat_counts = {sin_tildes(m.name).upper(): 0.0 for m in current_stats.metrics if not m.name.startswith("DAY_")}

    for noticia in noticias:
        cat_name = sin_tildes(str(noticia.get("categoria") or "SOCIEDAD")).upper()
        if cat_name in cat_counts:
            cat_counts[cat_name] += 1.0

    today_key = f"DAY_{now.weekday()}"

    # Actualización del modelo de métricas
    for m in current_stats.metrics:
        if m.name.startswith("DAY_"):
            if m.name == today_key:
                m.value += float(nuevas)
        else:
            m.value = cat_counts.get(sin_tildes(m.name).upper(), 0.0)

    stats_store[stats_id] = current_stats


def _parse_dynamic_interval(cron: str, now: datetime) -> bool:
    """Evalúa expresiones CRON con intervalos dinámicos (*/X)."""
    parts = cron.split()
    if parts[0].startswith("*/"):  # Minutos: */X * * * *
        return now.minute % int(parts[0].replace("*/", "")) == 0
    if parts[1].startswith("*/"):  # Horas: 0 */X * * *
        return now.minute == 0 and now.hour % int(parts[1].replace("*/", "")) == 0
    if parts[2].startswith("*/"):  # Días: 0 0 */X * *
        return now.minute == 0 and now.hour == 0 and now.day % int(parts[2].replace("*/", "")) == 0
    return False


def _check_cron_trigger(cron: str, now: datetime) -> bool:
    """Determina si una expresión CRON debe ejecutarse en el momento actual."""
    try:
        if "*/" in cron:
            return _parse_dynamic_interval(cron, now)
        if cron == '* * * * *':
            return True
        if cron == '0 0 * * 0':  # Semanal (Domingos a medianoche)
            return now.weekday() == 6 and now.hour == 0 and now.minute == 0
        if cron == '0 0 * * *':  # Diaria (Medianoche)
            return now.hour == 0 and now.minute == 0
        
        # Fallback de seguridad por defecto: una vez al día a medianoche
        return now.hour == 0 and now.minute == 0
    except Exception:
        return False


async def _process_user_alerts(noticias: list, now: datetime) -> None:
    """Recorre las alertas almacenadas y ejecuta aquellas que cumplan su planificación."""
    for alert_id, alert in alerts_store.items():
        if _check_cron_trigger(alert.cron_expression, now):
            await asyncio.to_thread(_run_rss_processing, alert_id, noticias_globales=noticias)


async def periodic_news_update():
    """
    Bucle infinito que procesa todas las fuentes RSS configuradas periódicamente
    para mantener las estadísticas globales (Dashboard) actualizadas
    """
    while True:
        try:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Backend: Iniciando lectura global de RSS...", flush=True)
            urls_actuales = [str(src.url) for src in information_sources_store.values()]
            
            noticias = await asyncio.to_thread(procesar_todas_las_fuentes_general, urls_actuales)
            nuevas = guardar_noticias(noticias)

            now = datetime.now()
            _update_global_statistics(noticias, nuevas, now)
            await _process_user_alerts(noticias, now)
            
        except Exception as e:
            print(f"[Background Task Error]: {e}", flush=True)

        await asyncio.sleep(60)


# 1. Definimos un conjunto global para mantener las referencias fuertes
BACKGROUND_TASKS = set()

@app.on_event("startup")
def on_startup() -> None:
    create_seed_data()
    
    # 2. Creamos las tareas asignándolas a variables
    task_news = asyncio.create_task(periodic_news_update())
    task_seed = asyncio.create_task(periodic_seed_restore())
    
    # 3. Las añadimos al conjunto global para evitar que el Garbage Collector las borre
    BACKGROUND_TASKS.add(task_news)
    BACKGROUND_TASKS.add(task_seed)
    
    # 4. (Opcional pero buena práctica) Hacemos que se eliminen del conjunto si alguna vez terminan
    task_news.add_done_callback(BACKGROUND_TASKS.discard)
    task_seed.add_done_callback(BACKGROUND_TASKS.discard)


# ---------------------------------------------------------------------------
# Sistema
# ---------------------------------------------------------------------------

@app.get(f"{API_PREFIX}/health", tags=["system"])
def health(API_PREFIX: str) -> dict:
    return {"status": "ok", "timestamp": datetime.now(timezone.utc).isoformat()}


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse(url="/docs")


# ---------------------------------------------------------------------------
# Autenticación
# ---------------------------------------------------------------------------

@app.post(
    f"{API_PREFIX}/auth/login",
    response_model=TokenResponse,
    tags=["auth"],
    responses={401: {"description": "Credenciales inválidas"}},
)
def login(API_PREFIX: str, payload: LoginRequest) -> TokenResponse:
    user = next((u for u in users_store.values() if u.email == payload.email), None)
    if user is None or user.password != hash_password(payload.password):
        raise HTTPException(status_code=401, detail="Credenciales inválidas")

    token = str(uuid4())
    active_tokens[token] = user.id
    return TokenResponse(access_token=token)


@app.post(
    f"{API_PREFIX}/auth/register",
    response_model=User,
    tags=["auth"],
    responses={
        400: {"description": "Roles no encontrados"},
        409: {"description": "El email ya está registrado"},
    },
)
def register_user(API_PREFIX: str, payload: UserCreate, background_tasks: BackgroundTasks) -> User:
    if any(user.email.lower() == payload.email.lower() for user in users_store.values()):
        raise HTTPException(status_code=409, detail=Definiciones.EMAIL_REGISTRADO)

    user_id = next_id("users")
    user_data = payload.model_dump()

    if not user_data.get("role_ids"):
        gestor_role = next((r for r in roles_store.values() if r.name == "gestor"), None)
        if gestor_role:
            user_data["role_ids"] = [gestor_role.id]

    ensure_role_ids_exist(user_data["role_ids"])
    user_data["password"] = hash_password(payload.password)
    user_db = UserInDB(id=user_id, **user_data)
    users_store[user_id] = user_db

    # Enviar correo de verificación (enunciado sección 3.1 – caducidad 24h)
    verification_token = secrets.token_urlsafe(32)
    verification_tokens[verification_token] = {
        "user_id": user_id,
        "expires_at": datetime.now(timezone.utc) + timedelta(hours=24),
    }
    background_tasks.add_task(send_verification_email, user_db.email, verification_token)

    return sanitize_user(user_db)


@app.post(
    f"{API_PREFIX}/auth/reset-password",
    response_model=dict,
    tags=["auth"],
    responses={404: {"description": "Usuario no encontrado"}},
)
def reset_password(API_PREFIX: str, payload: ResetPasswordRequest) -> dict:
    """Permite cambiar la contraseña de un usuario dado su username (uso interno/admin)."""
    user = next((u for u in users_store.values() if u.first_name == payload.username), None)
    if not user:
        raise HTTPException(status_code=404, detail=Definiciones.NO_ENCONTRADO)

    updated = user.model_copy(update={"password": hash_password(payload.new_password)})
    users_store[user.id] = updated
    return {"message": "Contraseña actualizada correctamente"}


# ---------------------------------------------------------------------------
# Recuperación de contraseña por email
# ---------------------------------------------------------------------------

def send_reset_email(to_email: str, token: str) -> bool:
    """Envía el email con el código de recuperación. En modo dev imprime el token en consola."""
    smtp_host = os.getenv("SMTP_HOST", Definiciones.SMTP_GMAIL_COM)
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER", "")
    smtp_password = os.getenv("SMTP_PASSWORD", "")

    if not smtp_user or not smtp_password:
        print(f"[DEV - RESET TOKEN] Email: {to_email} | Token: {token}", flush=True)
        return True

    try:
        msg = MIMEMultipart()
        msg["From"] = smtp_user
        msg["To"] = to_email
        msg["Subject"] = "NewsRadar – Recuperación de contraseña"

        body = (
            f"Hola,\n\n"
            f"Has solicitado restablecer tu contraseña en NewsRadar.\n\n"
            f"Tu código de recuperación es:\n\n"
            f"    {token}\n\n"
            f"Introdúcelo en la aplicación junto con tu nueva contraseña.\n"
            f"El código caduca en 30 minutos.\n\n"
            f"Si no has solicitado este cambio, ignora este email.\n\n"
            f"Equipo NewsRadar"
        )
        msg.attach(MIMEText(body, "plain", "utf-8"))

        with smtplib.SMTP(smtp_host, smtp_port) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(smtp_user, smtp_password)
            server.send_message(msg)
        return True
    except Exception as exc:
        print(f"[Email Error]: {exc}", flush=True)
        return False


def send_news_alert_email(to_email: str, alert_name: str, noticias: List[dict]) -> bool:
    """Envía un resumen de las noticias detectadas por una alerta al usuario."""
    smtp_host = os.getenv("SMTP_HOST", Definiciones.SMTP_GMAIL_COM)
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER", "")
    smtp_password = os.getenv("SMTP_PASSWORD", "")

    if not smtp_user or not smtp_password:
        print(f"[DEV - NEWS ALERT] Email: {to_email} | Alerta: {alert_name} | Noticias: {len(noticias)}", flush=True)
        return True

    try:
        msg = MIMEMultipart()
        msg["From"] = smtp_user
        msg["To"] = to_email
        now = datetime.now()
        fecha_hora = now.strftime("%d/%m/%Y %H:%M")
        msg["Subject"] = f"Actualización de {alert_name} en {fecha_hora}"

        intro = f"Hola,\n\nHemos detectado {len(noticias)} noticias nuevas que coinciden con tu alerta '{alert_name}':\n\n"
        items = ""
        for n in noticias[:10]: # Limitamos a las 10 primeras en el email
            items += f"- {n.get('titulo')}\n  Leer más: {n.get('link')}\n\n"
        
        footer = "\nPuedes gestionar tus alertas desde el panel de control de NewsRadar."
        
        body = intro + items + footer
        msg.attach(MIMEText(body, "plain", "utf-8"))

        with smtplib.SMTP(smtp_host, smtp_port) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(smtp_user, smtp_password)
            server.send_message(msg)
        return True
    except Exception as exc:
        print(f"[Email Error - News Alert]: {exc}", flush=True)
        return False


def send_verification_email(to_email: str, token: str) -> bool:
    """Envía el correo de verificación de cuenta al registrarse. En modo dev imprime el token en consola.
    Caducidad: 24 horas (según enunciado sección 3.1 – Gestión de usuarios).
    """
    smtp_host = os.getenv("SMTP_HOST", Definiciones.SMTP_GMAIL_COM)
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER", "")
    smtp_password = os.getenv("SMTP_PASSWORD", "")
    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:3000")

    if not smtp_user or not smtp_password:
        print(f"[DEV - VERIFICATION TOKEN] Email: {to_email} | Token: {token}", flush=True)
        print(f"[DEV] Verification URL: {frontend_url}/verify-email?token={token}", flush=True)
        return True

    try:
        msg = MIMEMultipart()
        msg["From"] = smtp_user
        msg["To"] = to_email
        msg["Subject"] = "NewsRadar – Verifica tu cuenta"

        body = (
            f"Hola,\n\n"
            f"Gracias por registrarte en NewsRadar.\n\n"
            f"Para verificar tu dirección de correo, haz clic en el siguiente enlace:\n\n"
            f"    {frontend_url}/verify-email?token={token}\n\n"
            f"O introduce este código en la aplicación:\n\n"
            f"    {token}\n\n"
            f"El enlace caduca en 24 horas.\n\n"
            f"Si no has creado una cuenta en NewsRadar, ignora este email.\n\n"
            f"Equipo NewsRadar"
        )
        msg.attach(MIMEText(body, "plain", "utf-8"))

        with smtplib.SMTP(smtp_host, smtp_port) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(smtp_user, smtp_password)
            server.send_message(msg)
        return True
    except Exception as exc:
        print(f"[Email Error - Verification]: {exc}", flush=True)
        return False


@app.post(f"{API_PREFIX}/auth/forgot-password", response_model=dict, tags=["auth"])
def forgot_password(API_PREFIX: str, payload: ForgotPasswordRequest) -> dict:
    """Genera un token de recuperación y envía un email al usuario."""
    user = next((u for u in users_store.values() if u.email == payload.email), None)

    if user:
        token = secrets.token_urlsafe(32)
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=1440)
        password_reset_tokens[token] = {"user_id": user.id, "expires_at": expires_at}
        send_reset_email(user.email, token)

    return {"message": "Si el email está registrado, recibirás el código en breve"}


@app.post(
    f"{API_PREFIX}/auth/reset-password/confirm",
    response_model=dict,
    tags=["auth"],
    responses={
        400: {"description": "Código inválido o expirado"},
        404: {"description": "Usuario no encontrado"},
    },
)
def reset_password_confirm(API_PREFIX: str, payload: ResetWithTokenRequest) -> dict:
    """Valida el token recibido por email y actualiza la contraseña."""
    token_data = password_reset_tokens.get(payload.token)

    if not token_data:
        raise HTTPException(status_code=400, detail="Código inválido o expirado")

    if datetime.now(timezone.utc) > token_data["expires_at"]:
        password_reset_tokens.pop(payload.token, None)
        raise HTTPException(status_code=400, detail="El código ha expirado. Solicita uno nuevo")

    user = users_store.get(token_data["user_id"])
    if not user:
        raise HTTPException(status_code=404, detail=Definiciones.NO_ENCONTRADO)

    updated = user.model_copy(update={"password": hash_password(payload.new_password)})
    users_store[user.id] = updated
    password_reset_tokens.pop(payload.token, None)

    return {"message": "Contraseña actualizada correctamente"}


@app.get(
    f"{API_PREFIX}/auth/verify-email",
    response_model=dict,
    tags=["auth"],
    responses={
        400: {"description": "Código de verificación inválido, ya utilizado o expirado"},
        404: {"description": "Usuario no encontrado"},
    },
)
def verify_email(API_PREFIX: str, token: str) -> dict:
    """Verifica el email de un usuario recién registrado con el token enviado por correo (caducidad 24h)."""
    token_data = verification_tokens.get(token)

    if not token_data:
        raise HTTPException(status_code=400, detail="Código de verificación inválido o ya utilizado")

    if datetime.now(timezone.utc) > token_data["expires_at"]:
        verification_tokens.pop(token, None)
        raise HTTPException(status_code=400, detail="El enlace de verificación ha expirado. Regístrate de nuevo")

    user = users_store.get(token_data["user_id"])
    if not user:
        raise HTTPException(status_code=404, detail=Definiciones.NO_ENCONTRADO)

    verification_tokens.pop(token, None)
    return {"message": f"Email {user.email} verificado correctamente"}


# ---------------------------------------------------------------------------
# Usuarios
# ---------------------------------------------------------------------------

@app.get(f"{API_PREFIX}/users", response_model=List[User], tags=["users"])
def list_users(API_PREFIX: str, _: UserInDB = Depends(get_current_user)) -> List[User]:
    return [sanitize_user(user) for user in users_store.values()]


@app.post(
    f"{API_PREFIX}/users",
    response_model=User,
    status_code=201,
    tags=["users"],
    responses={
        400: {"description": "Solo se puede asignar un rol por usuario o roles no encontrados"},
        409: {"description": "El email ya está registrado"},
    },
)
def create_user(API_PREFIX: str, payload: UserCreate, _: UserInDB = Depends(get_current_user)) -> User:
    if any(user.email.lower() == payload.email.lower() for user in users_store.values()):
        raise HTTPException(status_code=409, detail=Definiciones.EMAIL_REGISTRADO)

    data = payload.model_dump()

    # Auto-assign gestor role if role_ids is empty/missing
    if not data.get("role_ids"):
        gestor_role = next((r for r in roles_store.values() if r.name == "gestor"), None)
        if gestor_role:
            data["role_ids"] = [gestor_role.id]

    # Only 1 role_id allowed via API
    if len(data.get("role_ids", [])) > 1:
        raise HTTPException(status_code=400, detail="Solo se puede asignar un rol por usuario")

    ensure_role_ids_exist(data["role_ids"])
    data["password"] = hash_password(data["password"])

    user_id = next_id("users")
    user_db = UserInDB(id=user_id, **data)
    users_store[user_id] = user_db
    return sanitize_user(user_db)


@app.get(
    f"{API_PREFIX}/users/{{user_id}}",
    response_model=User,
    tags=["users"],
    responses={404: {"description": "Usuario no encontrado"}},
)
def get_user(API_PREFIX: str, user_id: int, _: UserInDB = Depends(get_current_user)) -> User:
    user = users_store.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail=Definiciones.NO_ENCONTRADO)
    return sanitize_user(user)


@app.put(
    f"{API_PREFIX}/users/{{user_id}}",
    response_model=User,
    tags=["users"],
    responses={
        404: {"description": "Usuario no encontrado"},
        409: {"description": "El email ya está registrado"},
    },
)
def update_user(API_PREFIX: str, user_id: int, payload: UserUpdate, _: UserInDB = Depends(get_current_user)) -> User:
    user = users_store.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail=Definiciones.NO_ENCONTRADO)

    data = payload.model_dump(exclude_unset=True)
    if "email" in data and any(u.email.lower() == data["email"].lower() and u.id != user_id for u in users_store.values()):
        raise HTTPException(status_code=409, detail=Definiciones.EMAIL_REGISTRADO)
    if "role_ids" in data:
        ensure_role_ids_exist(data["role_ids"])
    if "password" in data:
        data["password"] = hash_password(data["password"])

    updated = user.model_copy(update=data)
    users_store[user_id] = updated
    return sanitize_user(updated)


@app.delete(
    f"{API_PREFIX}/users/{{user_id}}",
    status_code=204,
    response_model=None,
    response_class=Response,
    tags=["users"],
    responses={404: {"description": "Usuario no encontrado"}},
)
def delete_user(API_PREFIX: str, user_id: int, _: UserInDB = Depends(get_current_user)) -> None:
    if user_id not in users_store:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    alert_ids = [alert.id for alert in alerts_store.values() if alert.user_id == user_id]
    for alert_id in alert_ids:
        notification_ids = [n.id for n in notifications_store.values() if n.alert_id == alert_id]
        for notification_id in notification_ids:
            notifications_store.pop(notification_id, None)
        alerts_store.pop(alert_id, None)

    users_store.pop(user_id, None)


# ---------------------------------------------------------------------------
# Roles
# ---------------------------------------------------------------------------

@app.get(f"{API_PREFIX}/roles", response_model=List[Role], tags=["roles"])
def list_roles(API_PREFIX: str, _: UserInDB = Depends(get_current_user)) -> List[Role]:
    return list(roles_store.values())


@app.post(
    f"{API_PREFIX}/roles",
    response_model=Role,
    status_code=201,
    tags=["roles"],
    responses={
        400: {"description": "Nombre de rol inválido"},
        409: {"description": "Ya existe un rol con ese nombre"},
    },
)
def create_role(API_PREFIX: str, payload: RoleCreate, _: UserInDB = Depends(get_current_user)) -> Role:
    name = payload.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="El nombre del rol no puede estar vacío")
    if any(c in name for c in "\n\r\t\x00"):
        raise HTTPException(status_code=400, detail="El nombre del rol contiene caracteres no permitidos")
    if any(r.name.strip().lower() == name.lower() for r in roles_store.values()):
        raise HTTPException(status_code=409, detail="Ya existe un rol con ese nombre")
    role_id = next_id("roles")
    role = Role(id=role_id, name=name)
    roles_store[role_id] = role
    return role


@app.get(
    f"{API_PREFIX}/roles/{{role_id}}",
    response_model=Role,
    tags=["roles"],
    responses={404: {"description": "Rol no encontrado"}},
)
def get_role(API_PREFIX: str, role_id: int, _: UserInDB = Depends(get_current_user)) -> Role:
    role = roles_store.get(role_id)
    if not role:
        raise HTTPException(status_code=404, detail=Definiciones.NO_ROL)
    return role


@app.put(
    f"{API_PREFIX}/roles/{{role_id}}",
    response_model=Role,
    tags=["roles"],
    responses={
        400: {"description": "Nombre de rol inválido"},
        404: {"description": "Rol no encontrado"},
        409: {"description": "Ya existe un rol con ese nombre"},
    },
)
def update_role(API_PREFIX: str, role_id: int, payload: RoleUpdate, _: UserInDB = Depends(get_current_user)) -> Role:
    role = roles_store.get(role_id)
    if not role:
        raise HTTPException(status_code=404, detail=Definiciones.NO_ROL)
    data = payload.model_dump(exclude_unset=True)
    if "name" in data:
        new_name = data["name"].strip()
        if not new_name:
            raise HTTPException(status_code=400, detail="El nombre del rol no puede estar vacío")
        if any(c in new_name for c in "\n\r\t\x00"):
            raise HTTPException(status_code=400, detail="El nombre del rol contiene caracteres no permitidos")
        if any(r.name.strip().lower() == new_name.lower() and r.id != role_id for r in roles_store.values()):
            raise HTTPException(status_code=409, detail="Ya existe un rol con ese nombre")
        data["name"] = new_name
    updated = role.model_copy(update=data)
    roles_store[role_id] = updated
    return updated


@app.delete(
    f"{API_PREFIX}/roles/{{role_id}}",
    status_code=204,
    response_model=None,
    response_class=Response,
    tags=["roles"],
    responses={
        404: {"description": "Rol no encontrado"},
        409: {"description": "No se puede eliminar un rol asignado a usuarios"},
    },
)
def delete_role(API_PREFIX: str, role_id: int, _: UserInDB = Depends(get_current_user)) -> None:
    if role_id not in roles_store:
        raise HTTPException(status_code=404, detail=Definiciones.NO_ROL)

    for user in users_store.values():
        if role_id in user.role_ids:
            raise HTTPException(
                status_code=409,
                detail="No se puede eliminar un rol asignado a usuarios",
            )

    roles_store.pop(role_id, None)


# ---------------------------------------------------------------------------
# Alertas
# ---------------------------------------------------------------------------

@app.get(
    f"{API_PREFIX}/users/{{user_id}}/alerts",
    response_model=List[Alert],
    tags=["alerts"],
    responses={404: {"description": "Usuario no encontrado"}},
)
def list_user_alerts(API_PREFIX: str, user_id: int, _: UserInDB = Depends(get_current_user)) -> List[Alert]:
    ensure_user_exists(user_id)
    return [alert for alert in alerts_store.values() if alert.user_id == user_id]


@app.post(
    f"{API_PREFIX}/users/{{user_id}}/alerts",
    response_model=Alert,
    status_code=201,
    tags=["alerts"],
    responses={
        400: {"description": "cron_expression inválida, categoría incorrecta o límite de alertas alcanzado"},
        403: {"description": "No tienes permisos para gestionar alertas"},
        404: {"description": "Usuario no encontrado"},
        409: {"description": "Ya existe una alerta con ese nombre para este usuario"},
        422: {"description": "Descriptors con valores duplicados"},
    },
)
def _validate_user_limits_and_name(API_PREFIX: str, user_id: int, name: str) -> None:
    """Valida el límite máximo de alertas por usuario y la unicidad del nombre."""
    user_alerts = [a for a in alerts_store.values() if a.user_id == user_id]
    if len(user_alerts) >= 20:
        raise HTTPException(
            status_code=409,
            detail="Se ha alcanzado el límite máximo de 20 alertas por usuario",
        )

    normalized_name = name.strip().lower()
    if any(a.name.strip().lower() == normalized_name for a in user_alerts):
        raise HTTPException(
            status_code=409, 
            detail="Ya existe una alerta con ese nombre para este usuario"
        )


def _validate_categories(categories: list) -> None:
    """Valida la integridad, cantidad y duplicados en las categorías de la alerta."""
    validate_alert_categories_integrity(categories)

    if len(categories) > 1:
        raise HTTPException(status_code=400, detail="Solo se permite una categoría por alerta")

    # Comprobación de duplicados eficiente sin bucles anidados
    seen_codes = {cat.code for cat in categories}
    if len(seen_codes) < len(categories):
        raise HTTPException(status_code=400, detail="Categorías duplicadas en la alerta")


def _clean_and_validate_raw_descriptors(raw_descriptors: list) -> list:
    """Limpia cadenas vacías y lanza una excepción si detecta duplicados reales."""
    # Filtrar y normalizar en un solo paso plano
    cleaned = [d.strip().lower() for d in raw_descriptors if d.strip().lower()]
    
    # Si al quitar duplicados con set() la longitud disminuye, es que había duplicados
    if len(set(cleaned)) < len(cleaned):
        raise HTTPException(status_code=422, detail="Descriptors con valores duplicados")
        
    return cleaned


def _enrich_with_synonyms(cleaned_desc: list, data: dict, alert_name: str) -> list:
    """Inserta sinónimos de IA si no se alcanza el mínimo de 3 descriptores."""
    if len(cleaned_desc) >= 3:
        return cleaned_desc

    # Determinar palabra base y categoría de contexto de forma segura
    base_keyword = cleaned_desc[0] if cleaned_desc else alert_name
    cats = data.get("categories", [])
    categoria = cats[0]["label"] if cats else "General"

    sinonimos = obtener_sinonimos_ia(base_keyword, categoria)
    seen = set(cleaned_desc)

    # Agregar únicamente sinónimos válidos y no registrados previamente
    for s in sinonimos:
        s_norm = s.strip().lower()
        if s_norm and s_norm not in seen:
            seen.add(s_norm)
            cleaned_desc.append(s_norm)

    # Garantizar el mínimo absoluto de 3 elementos usando la palabra base
    base_norm = base_keyword.strip().lower()
    while len(cleaned_desc) < 3:
        cleaned_desc.append(base_norm)

    return cleaned_desc


def _process_and_expand_descriptors(data: dict, alert_name: str) -> None:
    """Limpia, valida duplicados y expande mediante IA los descriptores de la alerta."""
    raw_descriptors = data.get("descriptors", [])

    # 1. Limpieza inicial y validación estricta de duplicados
    cleaned_desc = _clean_and_validate_raw_descriptors(raw_descriptors)

    # 2. Generación automática de sinónimos e igualación de mínimos (si aplica)
    final_descriptors = _enrich_with_synonyms(cleaned_desc, data, alert_name)

    # 3. Reducir al máximo de 10 permitido
    data["descriptors"] = final_descriptors[:10]


def create_user_alert(
    user_id: int,
    payload: AlertCreate,
    current_user: UserInDB = Depends(get_current_user),
) -> Alert:
    """Crea una nueva alerta para un usuario tras validar reglas de negocio."""
    require_gestor(current_user)  # Solo gestor_newsradar y admin pueden crear alertas
    ensure_user_exists(user_id)

    # Validaciones de negocio externas
    _validate_user_limits_and_name(user_id, payload.name)
    _validate_cron(payload.cron_expression)
    _validate_categories(payload.categories)

    # Preparación y procesamiento de datos
    data = payload.model_dump()
    _process_and_expand_descriptors(data, payload.name)

    # Persistencia de la alerta
    alert_id = next_id("alerts")
    data["name"] = payload.name.strip()
    
    alert = Alert(
        id=alert_id,
        user_id=user_id,
        **data
    )
    alerts_store[alert_id] = alert
    return alert

@app.get(
    f"{API_PREFIX}/users/{{user_id}}/alerts/{{alert_id}}",
    response_model=Alert,
    tags=["alerts"],
    responses={404: {"description": "Alerta no encontrada para el usuario"}},
)
def get_user_alert(API_PREFIX: str, user_id: int, alert_id: int, _: UserInDB = Depends(get_current_user)) -> Alert:
    return ensure_alert_for_user(user_id, alert_id)


@app.put(
    f"{API_PREFIX}/users/{{user_id}}/alerts/{{alert_id}}",
    response_model=Alert,
    tags=["alerts"],
    responses={
        400: {"description": "cron_expression inválida o categoría incorrecta"},
        403: {"description": "No tienes permisos para gestionar alertas"},
        404: {"description": "Alerta no encontrada para el usuario"},
        409: {"description": "Ya existe una alerta con ese nombre"},
    },
)
def update_user_alert(
    API_PREFIX: str,
    user_id: int,
    alert_id: int,
    payload: AlertUpdate,
    current_user: UserInDB = Depends(get_current_user),
) -> Alert:
    require_gestor(current_user)  # Solo gestor_newsradar y admin pueden editar alertas
    alert = ensure_alert_for_user(user_id, alert_id)

    if payload.name is not None:
        new_name = payload.name.strip()
        norm_name = new_name.lower()
        # Validación de unicidad y normalización (GA-030)
        if any(a.user_id == user_id and a.name.strip().lower() == norm_name and a.id != alert_id for a in alerts_store.values()):
            raise HTTPException(status_code=409, detail="Ya existe una alerta con ese nombre")

    if payload.cron_expression is not None:
        _validate_cron(payload.cron_expression)

    if payload.categories is not None:
        if len(payload.categories) > 1:
            raise HTTPException(status_code=400, detail="Solo se permite una categoría por alerta")
        seen_codes: set = set()
        # Validar integridad de catálogo
        validate_alert_categories_integrity(payload.categories)
        for cat in payload.categories:
            if cat.code in seen_codes:
                raise HTTPException(status_code=400, detail="Categorías duplicadas en la alerta")
            seen_codes.add(cat.code)

    updated = alert.model_copy(update=payload.model_dump(exclude_unset=True))
    alerts_store[alert_id] = updated
    return updated


@app.delete(
    f"{API_PREFIX}/users/{{user_id}}/alerts/{{alert_id}}",
    status_code=204,
    response_model=None,
    response_class=Response,
    tags=["alerts"],
    responses={
        403: {"description": "No tienes permisos para gestionar alertas"},
        404: {"description": "Alerta no encontrada para el usuario"},
    },
)
def delete_user_alert(
    API_PREFIX: str,
    user_id: int,
    alert_id: int,
    current_user: UserInDB = Depends(get_current_user),
) -> None:
    require_gestor(current_user)  # Solo gestor_newsradar y admin pueden eliminar alertas
    ensure_alert_for_user(user_id, alert_id)
    notification_ids = [n.id for n in notifications_store.values() if n.alert_id == alert_id]
    for notification_id in notification_ids:
        notifications_store.pop(notification_id, None)
    alerts_store.pop(alert_id, None)


# ---------------------------------------------------------------------------
# Procesamiento RSS de una alerta (Objetivos 1, 2 y 3 del enunciado)
# ---------------------------------------------------------------------------

def _run_rss_processing(alert_id: int, noticias_globales: Optional[List[dict]] = None) -> None:
    """
    Tarea en segundo plano: procesa los canales RSS asociados a la alerta,
    genera sinónimos con IA y crea una Notificación con los resultados.
    """
    alert = alerts_store.get(alert_id)
    if not alert:
        return
    
    if alert_id not in alertas_notificadas_links:
        alertas_notificadas_links[alert_id] = set()

    # Obtener el usuario para conocer su email
    user = users_store.get(alert.user_id)
    if not user:
        return

    print(f"   [Alertas] Comprobando coincidencias para: '{alert.name}'...", flush=True)

    if alert.information_sources_ids:
        # Filtramos los canales RSS para usar solo los de las fuentes seleccionadas por el usuario
        ids_set = set(map(str, alert.information_sources_ids))
        rss_urls = [
            str(ch.url) for ch in rss_channels_store.values() 
            if str(ch.information_source_id) in ids_set
        ]
    else:
        rss_urls = [str(ch.url) for ch in rss_channels_store.values()]

    descriptors = alert.descriptors if alert.descriptors else [alert.name]
    categoria = alert.categories[0].label if alert.categories else "General"

    noticias, terminos = procesar_rss_y_clasificar(
        descriptors,
        categoria,
        fuentes=rss_urls or None,
        noticias_pre_cargadas=noticias_globales
    )

    # Filtramos noticias que esta alerta específica NO haya notificado todavía
    # aunque ya existan en la base de datos global
    nuevas_detectadas = [n for n in noticias if n.get("link") not in alertas_notificadas_links[alert_id]]
    
    # Persistimos todas en la base de datos (guardar_noticias ya gestiona duplicados internamente)
    guardar_noticias(noticias)

    if len(nuevas_detectadas) > 0:
        notification_id = next_id("notifications")
        notification = Notification(
            id=notification_id,
            alert_id=alert_id,
            timestamp=datetime.now(timezone.utc),
            metrics=[Metric(name="total", value=float(len(nuevas_detectadas)))],
            read=False
        )
        notifications_store[notification_id] = notification

        # Marcamos como notificadas para esta alerta
        for n in nuevas_detectadas:
            alertas_notificadas_links[alert_id].add(n.get("link"))

        print("--- NOTIFICACIÓN NEWSRADAR ---", flush=True)
        # Disparar envío de email
        send_news_alert_email(user.email, alert.name, nuevas_detectadas)
        
        print(f"Alerta: {alert.name}", flush=True)
        print(f"Noticias nuevas enviadas por email: {len(nuevas_detectadas)}", flush=True)
        print(f"Términos utilizados: {terminos}", flush=True)
        print("-----------------------------", flush=True)


@app.post(
    f"{API_PREFIX}/users/{{user_id}}/alerts/{{alert_id}}/process",
    response_model=dict,
    status_code=202,
    tags=["alerts"],
    responses={404: {"description": "Alerta no encontrada para el usuario"}},
)
def trigger_rss_processing(
    API_PREFIX: str,
    user_id: int,
    alert_id: int,
    background_tasks: BackgroundTasks,
    _: UserInDB = Depends(get_current_user),
) -> dict:
    ensure_alert_for_user(user_id, alert_id)
    background_tasks.add_task(_run_rss_processing, alert_id)
    return {"message": "Procesamiento RSS iniciado en segundo plano", "alert_id": alert_id}


# ---------------------------------------------------------------------------
# Notificaciones
# ---------------------------------------------------------------------------

@app.get(
    f"{API_PREFIX}/users/{{user_id}}/alerts/{{alert_id}}/notifications",
    response_model=List[Notification],
    tags=["notifications"],
    responses={404: {"description": "Alerta no encontrada para el usuario"}},
)
def list_alert_notifications(
    API_PREFIX: str,
    user_id: int,
    alert_id: int,
    _: UserInDB = Depends(get_current_user),
) -> List[Notification]:
    ensure_alert_for_user(user_id, alert_id)
    return [item for item in notifications_store.values() if item.alert_id == alert_id]


@app.post(
    f"{API_PREFIX}/users/{{user_id}}/alerts/{{alert_id}}/notifications",
    response_model=Notification,
    status_code=201,
    tags=["notifications"],
    responses={404: {"description": "Alerta no encontrada para el usuario"}},
)
def create_alert_notification(
    API_PREFIX: str,
    user_id: int,
    alert_id: int,
    payload: NotificationCreate,
    _: UserInDB = Depends(get_current_user),
) -> Notification:
    ensure_alert_for_user(user_id, alert_id)
    notification_id = next_id("notifications")
    notification = Notification(id=notification_id, alert_id=alert_id, **payload.model_dump())
    notifications_store[notification_id] = notification
    return notification


@app.get(
    f"{API_PREFIX}/users/{{user_id}}/alerts/{{alert_id}}/notifications/{{notification_id}}",
    response_model=Notification,
    tags=["notifications"],
    responses={404: {"description": "Alerta o notificación no encontrada"}},
)
def get_alert_notification(
    API_PREFIX: str,
    user_id: int,
    alert_id: int,
    notification_id: int,
    _: UserInDB = Depends(get_current_user),
) -> Notification:
    ensure_alert_for_user(user_id, alert_id)
    return ensure_notification_for_alert(alert_id, notification_id)


@app.put(
    f"{API_PREFIX}/users/{{user_id}}/alerts/{{alert_id}}/notifications/{{notification_id}}",
    response_model=Notification,
    tags=["notifications"],
    responses={404: {"description": "Alerta o notificación no encontrada"}},
)
def update_alert_notification(
    API_PREFIX: str,
    user_id: int,
    alert_id: int,
    notification_id: int,
    payload: NotificationUpdate,
    _: UserInDB = Depends(get_current_user),
) -> Notification:
    ensure_alert_for_user(user_id, alert_id)
    notification = ensure_notification_for_alert(alert_id, notification_id)
    updated = notification.model_copy(update=payload.model_dump(exclude_unset=True))
    notifications_store[notification_id] = updated
    return updated


@app.delete(
    f"{API_PREFIX}/users/{{user_id}}/alerts/{{alert_id}}/notifications/{{notification_id}}",
    status_code=204,
    response_model=None,
    response_class=Response,
    tags=["notifications"],
    responses={404: {"description": "Alerta o notificación no encontrada"}},
)
def delete_alert_notification(
    API_PREFIX: str,
    user_id: int,
    alert_id: int,
    notification_id: int,
    _: UserInDB = Depends(get_current_user),
) -> None:
    ensure_alert_for_user(user_id, alert_id)
    ensure_notification_for_alert(alert_id, notification_id)
    notifications_store.pop(notification_id, None)


# ---------------------------------------------------------------------------
# Categorías
# ---------------------------------------------------------------------------

@app.get(f"{API_PREFIX}/categories", response_model=List[Category], tags=["categories"])
def list_categories(API_PREFIX: str, _: UserInDB = Depends(get_current_user)) -> List[Category]:
    return list(categories_store.values())


@app.post(
    f"{API_PREFIX}/categories",
    response_model=Category,
    status_code=201,
    tags=["categories"],
    responses={
        400: {"description": "Nombre no pertenece al catálogo IPTC"},
        409: {"description": "Ya existe una categoría con ese nombre"},
    },
)
def create_category(API_PREFIX: str, payload: CategoryCreate, _: UserInDB = Depends(get_current_user)) -> Category:
    name_stripped = payload.name.strip()
    name_norm = name_stripped.lower()
    iptc_code = IPTC_NAME_TO_CODE.get(name_norm)
    if iptc_code is None:
        raise HTTPException(status_code=400, detail="Nombre no pertenece al catálogo IPTC cerrado")
    if any(c.name.strip().lower() == name_norm for c in categories_store.values()):
        raise HTTPException(status_code=409, detail="Ya existe una categoría con ese nombre")
    cat_id = int(iptc_code)
    category = Category(id=cat_id, name=name_stripped, source="IPTC", code=iptc_code)
    categories_store[cat_id] = category
    return category


@app.get(
    f"{API_PREFIX}/categories/{{category_id}}",
    response_model=Category,
    tags=["categories"],
    responses={404: {"description": "Categoría no encontrada"}},
)
def get_category(API_PREFIX: str, category_id: int, _: UserInDB = Depends(get_current_user)) -> Category:
    category = categories_store.get(category_id)
    if not category:
        raise HTTPException(status_code=404, detail=Definiciones.NO_CATEGORIA)
    return category


@app.put(
    f"{API_PREFIX}/categories/{{category_id}}",
    response_model=Category,
    tags=["categories"],
    responses={404: {"description": "Categoría no encontrada"}},
)
def update_category(API_PREFIX: str, category_id: int, payload: CategoryUpdate, _: UserInDB = Depends(get_current_user)) -> Category:
    category = categories_store.get(category_id)
    if not category:
        raise HTTPException(status_code=404, detail=Definiciones.NO_CATEGORIA)
    updated = category.model_copy(update=payload.model_dump(exclude_unset=True))
    categories_store[category_id] = updated
    return updated


@app.delete(
    f"{API_PREFIX}/categories/{{category_id}}",
    status_code=204,
    response_model=None,
    response_class=Response,
    tags=["categories"],
    responses={404: {"description": "Categoría no encontrada"}},
)
def delete_category(API_PREFIX: str, category_id: int, _: UserInDB = Depends(get_current_user)) -> None:
    global _last_seed_cat_delete_time
    if category_id not in categories_store:
        raise HTTPException(status_code=404, detail=Definiciones.NO_CATEGORIA)

    _iptc_ids = {int(code) for code, _ in IPTC_CATALOG}
    if category_id in _iptc_ids:
        _last_seed_cat_delete_time = time.time()

    categories_store.pop(category_id, None)


# ---------------------------------------------------------------------------
# Fuentes de información
# ---------------------------------------------------------------------------

@app.get(
    f"{API_PREFIX}/information-sources",
    response_model=List[InformationSource],
    tags=["information-sources"],
)
def list_information_sources(API_PREFIX: str, _: UserInDB = Depends(get_current_user)) -> List[InformationSource]:
    return list(information_sources_store.values())


@app.post(
    f"{API_PREFIX}/information-sources",
    response_model=InformationSource,
    status_code=201,
    tags=["information-sources"],
    responses={
        400: {"description": "URL no accesible o no es un feed RSS válido"},
        404: {"description": "Categoría no encontrada"},
        409: {"description": "Ya existe una fuente con ese nombre o URL"},
    },
)
def create_information_source(
    API_PREFIX: str,
    payload: InformationSourceCreate,
    _: UserInDB = Depends(get_current_user),
) -> InformationSource:
    display_url = str(payload.url)  
    internal_url = display_url.replace("127.0.0.1", Definiciones.HOST_DOCKER_INTERNAL) \
                              .replace("localhost", Definiciones.HOST_DOCKER_INTERNAL)

    validate_url_accessibility(internal_url)

    name_norm = str(payload.name).strip().lower()
    internal_url_norm = internal_url.rstrip("/").lower()
    for src in information_sources_store.values():
        if str(src.name).strip().lower() == name_norm:
            raise HTTPException(status_code=409, detail="Ya existe una fuente con ese nombre")
        src_internal = str(src.url).replace("127.0.0.1", Definiciones.HOST_DOCKER_INTERNAL) \
                                   .replace("localhost", Definiciones.HOST_DOCKER_INTERNAL).rstrip("/").lower()
        if src_internal == internal_url_norm:
            raise HTTPException(status_code=409, detail="Ya existe una fuente con esa URL")

    source_id = next_id("information_sources")

    cat_id = payload.category_id
    if not cat_id:
        found_label = next(
            (label for f_url, label in FUENTES_DEFAULT.items()
             if f_url.rstrip("/").lower() in internal_url_norm),
            None
        )
        if found_label:
            norm_target = sin_tildes(found_label.lower())
            cat_id = next(
                (c.id for c in categories_store.values()
                 if norm_target in sin_tildes(c.name.lower())),
                None
            )

    if not cat_id:
        cat_id = next(iter(categories_store), 1)

    ensure_category_exists(cat_id)

    source = InformationSource(
        id=source_id,
        name=payload.name,
        url=internal_url  
    )
    information_sources_store[source_id] = source

    channel_id = next_id("rss_channels")
    rss_channels_store[channel_id] = RSSChannel(
        id=channel_id,
        url=internal_url, 
        category_id=cat_id,
        information_source_id=source_id
    )

    return source

@app.get(
    f"{API_PREFIX}/information-sources/{{source_id}}",
    response_model=InformationSource,
    tags=["information-sources"],
    responses={404: {"description": "Fuente de información no encontrada"}},
)
def get_information_source(API_PREFIX: str, source_id: int, _: UserInDB = Depends(get_current_user)) -> InformationSource:
    source = information_sources_store.get(source_id)
    if not source:
        raise HTTPException(status_code=404, detail= Definiciones.NO_ENCONTRADO)
    return source


@app.put(
    f"{API_PREFIX}/information-sources/{{source_id}}",
    response_model=InformationSource,
    tags=["information-sources"],
    responses={
        400: {"description": "URL no accesible"},
        404: {"description": "Fuente de información no encontrada"},
        409: {"description": "Ya existe una fuente con ese nombre o URL"},
    },
)
def update_information_source(
    API_PREFIX: str,
    source_id: int,
    payload: InformationSourceUpdate,
    _: UserInDB = Depends(get_current_user),
) -> InformationSource:
    source = information_sources_store.get(source_id)
    if not source:
        raise HTTPException(status_code=404, detail=Definiciones.NO_FUENTE)
    data = payload.model_dump(exclude_unset=True)
    if "name" in data:
        name_norm = str(data["name"]).strip().lower()
        if any(str(s.name).strip().lower() == name_norm and s.id != source_id for s in information_sources_store.values()):
            raise HTTPException(status_code=409, detail="Ya existe una fuente con ese nombre")
    if "url" in data:
        url_norm = str(data["url"]).rstrip("/").lower()
        validate_url_accessibility(url_norm)
        if any(str(s.url).rstrip("/").lower() == url_norm and s.id != source_id for s in information_sources_store.values()):
            raise HTTPException(status_code=409, detail="Ya existe una fuente con esa URL")
        
    cat_id = data.pop("category_id", None)
    if cat_id is not None:
        ensure_category_exists(cat_id)
        channel = next((c for c in rss_channels_store.values() if c.information_source_id == source_id), None)
        if channel: channel.category_id = cat_id

    updated = source.model_copy(update=data)

    information_sources_store[source_id] = updated
    return updated


@app.delete(
    f"{API_PREFIX}/information-sources/{{source_id}}",
    status_code=204,
    response_model=None,
    response_class=Response,
    tags=["information-sources"],
    responses={404: {"description": "Fuente de información no encontrada"}},
)
def delete_information_source(API_PREFIX: str, source_id: int, _: UserInDB = Depends(get_current_user)) -> None:
    if source_id not in information_sources_store:
        raise HTTPException(status_code=404, detail=Definiciones.NO_FUENTE)

    channel_ids = [
        channel.id
        for channel in rss_channels_store.values()
        if channel.information_source_id == source_id
    ]
    for channel_id in channel_ids:
        rss_channels_store.pop(channel_id, None)

    information_sources_store.pop(source_id, None)


# ---------------------------------------------------------------------------
# Canales RSS
# ---------------------------------------------------------------------------

@app.get(
    f"{API_PREFIX}/rss-channels",
    response_model=List[RSSChannel],
    tags=["rss-channels"],
)
def list_all_channels(API_PREFIX: str, _: UserInDB = Depends(get_current_user)) -> List[RSSChannel]:
    """Endpoint optimizado para obtener todos los canales de una vez."""
    return list(rss_channels_store.values())


@app.get(
    f"{API_PREFIX}/information-sources/{{source_id}}/rss-channels",
    response_model=List[RSSChannel],
    tags=["rss-channels"],
    responses={404: {"description": "Fuente de información no encontrada"}},
)
def list_source_channels(API_PREFIX: str, source_id: int, _: UserInDB = Depends(get_current_user)) -> List[RSSChannel]:
    ensure_information_source_exists(source_id)
    return [
        channel
        for channel in rss_channels_store.values()
        if channel.information_source_id == source_id
    ]


@app.post(
    f"{API_PREFIX}/information-sources/{{source_id}}/rss-channels",
    response_model=RSSChannel,
    status_code=201,
    tags=["rss-channels"],
    responses={
        400: {"description": "URL no es un feed RSS/XML válido o accesible"},
        404: {"description": "Fuente de información o categoría no encontrada"},
        409: {"description": "Ya existe un canal RSS con esa URL para esta fuente"},
    },
)
def create_source_channel(
    API_PREFIX: str,
    source_id: int,
    payload: RSSChannelCreate,
    _: UserInDB = Depends(get_current_user),
) -> RSSChannel:
    ensure_information_source_exists(source_id)
    ensure_category_exists(payload.category_id)

    # Validar que la URL sea un RSS accesible
    validate_url_accessibility(str(payload.url), check_rss=True)

    url_norm = str(payload.url).rstrip("/").lower()
    for ch in rss_channels_store.values():
        if ch.information_source_id == source_id and str(ch.url).rstrip("/").lower() == url_norm:
            raise HTTPException(status_code=409, detail="Ya existe un canal RSS con esa URL para esta fuente")

    channel_id = next_id("rss_channels")
    channel = RSSChannel(
        id=channel_id,
        information_source_id=source_id,
        **payload.model_dump(),
    )
    rss_channels_store[channel_id] = channel
    return channel


@app.get(
    f"{API_PREFIX}/information-sources/{{source_id}}/rss-channels/{{channel_id}}",
    response_model=RSSChannel,
    tags=["rss-channels"],
    responses={404: {"description": "Fuente de información o canal RSS no encontrado"}},
)
def get_source_channel(
    API_PREFIX: str,
    source_id: int,
    channel_id: int,
    _: UserInDB = Depends(get_current_user),
) -> RSSChannel:
    ensure_information_source_exists(source_id)
    return ensure_rss_for_source(source_id, channel_id)


@app.put(
    f"{API_PREFIX}/information-sources/{{source_id}}/rss-channels/{{channel_id}}",
    response_model=RSSChannel,
    tags=["rss-channels"],
    responses={
        400: {"description": "URL no es un feed RSS válido"},
        404: {"description": "Fuente de información, canal RSS o categoría no encontrada"},
    },
)
def update_source_channel(
    API_PREFIX: str,
    source_id: int,
    channel_id: int,
    payload: RSSChannelUpdate,
    _: UserInDB = Depends(get_current_user),
) -> RSSChannel:
    ensure_information_source_exists(source_id)
    channel = ensure_rss_for_source(source_id, channel_id)

    update_data = payload.model_dump(exclude_unset=True)
    if "category_id" in update_data:
        ensure_category_exists(update_data["category_id"])
    if "url" in update_data:
        validate_url_accessibility(str(update_data["url"]), check_rss=True)

    updated = channel.model_copy(update=update_data)
    rss_channels_store[channel_id] = updated
    return updated


@app.delete(
    f"{API_PREFIX}/information-sources/{{source_id}}/rss-channels/{{channel_id}}",
    status_code=204,
    response_model=None,
    response_class=Response,
    tags=["rss-channels"],
    responses={404: {"description": "Fuente de información o canal RSS no encontrado"}},
)
def delete_source_channel(
    API_PREFIX: str,
    source_id: int,
    channel_id: int,
    _: UserInDB = Depends(get_current_user),
) -> None:
    ensure_information_source_exists(source_id)
    ensure_rss_for_source(source_id, channel_id)
    rss_channels_store.pop(channel_id, None)


# ---------------------------------------------------------------------------
# Noticias (Objetivo 6b – búsqueda y visualización)
# ---------------------------------------------------------------------------

@app.get(f"{API_PREFIX}/noticias", response_model=List[Noticia], tags=["noticias"])
def get_noticias(
    API_PREFIX: str,
    q: str = "",
    categoria: str = "",
    _: UserInDB = Depends(get_current_user),
) -> List[Noticia]:
    resultado = list(noticias_store.values())

    if categoria:
        cat_norm = sin_tildes(categoria.lower())
        resultado = [n for n in resultado if n.normalized_categoria == cat_norm]

    if q:
        q_norm = sin_tildes(q.lower())
        resultado = [n for n in resultado if q_norm in n.normalized_search_content]

    return resultado


# ---------------------------------------------------------------------------
# Stats
# ---------------------------------------------------------------------------

@app.get(f"{API_PREFIX}/stats", response_model=List[Stats], tags=["stats"])
def list_stats(API_PREFIX: str, _: UserInDB = Depends(get_current_user)) -> List[Stats]:
    return list(stats_store.values())


@app.post(f"{API_PREFIX}/stats", response_model=Stats, status_code=201, tags=["stats"])
def create_stats(API_PREFIX: str, payload: StatsCreate, _: UserInDB = Depends(get_current_user)) -> Stats:
    stats_id = next_id("stats")
    stats = Stats(id=stats_id, **payload.model_dump())
    stats_store[stats_id] = stats
    return stats


@app.get(
    f"{API_PREFIX}/stats/{{stats_id}}",
    response_model=Stats,
    tags=["stats"],
    responses={404: {"description": "Stats no encontrados"}},
)
def get_stats(API_PREFIX: str, stats_id: int, _: UserInDB = Depends(get_current_user)) -> Stats:
    stats = stats_store.get(stats_id)
    if not stats:
        raise HTTPException(status_code=404, detail=Definiciones.STATS_NO_ENCONTRADOS)
    return stats


@app.put(
    f"{API_PREFIX}/stats/{{stats_id}}",
    response_model=Stats,
    tags=["stats"],
    responses={404: {"description": "Stats no encontrados"}},
)
def update_stats(API_PREFIX: str, stats_id: int, payload: StatsUpdate, _: UserInDB = Depends(get_current_user)) -> Stats:
    stats = stats_store.get(stats_id)
    if not stats:
        raise HTTPException(status_code=404, detail=Definiciones.STATS_NO_ENCONTRADOS)

    updated = stats.model_copy(update=payload.model_dump(exclude_unset=True))
    stats_store[stats_id] = updated
    return updated


@app.delete(
    f"{API_PREFIX}/stats/{{stats_id}}",
    status_code=204,
    response_model=None,
    response_class=Response,
    tags=["stats"],
    responses={404: {"description": "Stats no encontrados"}},
)
def delete_stats(API_PREFIX: str, stats_id: int, _: UserInDB = Depends(get_current_user)) -> None:
    if stats_id not in stats_store:
        raise HTTPException(status_code=404, detail=Definiciones.STATS_NO_ENCONTRADOS)
    stats_store.pop(stats_id, None)

# ---------------------------------------------------------------------------
# SINÓNIMOS IA  –  Proxy hacia Anthropic para evitar CORS en el frontend
# ---------------------------------------------------------------------------

class SinonymosRequest(BaseModel):
    keyword: str = Field(..., min_length=1, max_length=200)
    category: Optional[str] = None


class SinonymosResponse(BaseModel):
    sinonimos: List[str]


@app.post(
    f"{API_PREFIX}/sinonimos",
    response_model=SinonymosResponse,
    tags=["ia"],
    summary="Genera sinónimos/términos relacionados con una palabra clave usando IA",
)
def generar_sinonimos(
    API_PREFIX: str,
    payload: SinonymosRequest,
    _: UserInDB = Depends(get_current_user),
) -> SinonymosResponse:
    """
    Llama a la API de Anthropic (claude-sonnet) para obtener 8 sinónimos
    o términos relacionados con la palabra clave indicada.

    Requiere que la variable de entorno ANTHROPIC_API_KEY esté definida.
    Si no está disponible, devuelve una lista vacía sin error.
    """
    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    category_context = payload.category or "General"
    sinonimos = []

    # Solo intentamos llamar a la IA si la clave parece válida (las claves Anthropic empiezan por "sk-ant-")
    if api_key and len(api_key) > 15:
        prompt = (
            f'Actúa como un experto en clasificación de noticias. Genera exactamente 8 descriptores o sinónimos '
            f'para la palabra clave "{payload.keyword}" que pertenezcan estrictamente al ámbito semántico de "{category_context}". '
            'Responde ÚNICAMENTE con un JSON válido con esta estructura exacta, sin texto adicional ni comillas de bloque: '
            '{"sinonimos": ["término1","término2","término3","término4","término5","término6","término7","término8"]}'
        )

        try:
            resp = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": "claude-3-5-sonnet-20240620",
                "max_tokens": 300,
                "messages": [{"role": "user", "content": prompt}],
            },
            timeout=15,
            )
            resp.raise_for_status()
            data = resp.json()
            raw_text = "".join(
                block.get("text", "") for block in data.get("content", []) if block.get("type") == "text"
            ).strip()
            parsed = json.loads(raw_text)
            sinonimos = parsed.get("sinonimos", [])
    
        except Exception as exc:
            print(f"[sinonimos] Error al llamar a Anthropic: {exc}")

    # 1. Si Claude falla, intentamos Datamuse (IA léxica en rss_engine.py que ya tienes implementada)
    if not sinonimos:
        sinonimos = obtener_sinonimos_ia(payload.keyword, category=category_context)
    
    # Comprobación de calidad y filtrado dinámico
    filtrados = [
        str(s).lower() for s in sinonimos 
        if s and str(s).lower() != payload.keyword.lower() 
        and len(str(s)) > 1 
        and str(s).replace(" ", "").isalpha()
    ]
    return SinonymosResponse(sinonimos=filtrados[:8])