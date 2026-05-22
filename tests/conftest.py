"""
conftest.py – Fixtures compartidas para la suite de tests unitarios de NewsRadar.

Este archivo es el punto de arranque de pytest. Proporciona:
  - Un cliente HTTP de prueba (TestClient) preconfigurado.
  - Una fixture `reset_stores` que limpia todos los almacenes in-memory y
    vuelve a inyectar los datos semilla (seed) antes de cada test, garantizando
    el aislamiento total entre pruebas.
  - Helpers de autenticación reutilizables.
"""

import pytest
from fastapi.testclient import TestClient

# Importamos la app y todos los almacenes in-memory para poder resetearlos.
from app.main import (
    app,
    active_tokens,
    alerts_store,
    categories_store,
    counters,
    create_seed_data,
    information_sources_store,
    notifications_store,
    noticias_links_vistos,
    noticias_store,
    password_reset_tokens,
    roles_store,
    rss_channels_store,
    stats_store,
    users_store,
    verification_tokens,
)


# ---------------------------------------------------------------------------
# Fixture principal: aislamiento de estado entre tests
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def reset_stores():
    """
    Limpia TODOS los almacenes in-memory y reinicia los contadores antes
    de cada test. Después llama a create_seed_data() para reproducir el
    estado inicial definido en el enunciado (roles, admin, categorías IPTC,
    fuentes por defecto y estadísticas globales).

    Esta fixture se aplica automáticamente a TODOS los tests (autouse=True).
    """
    # --- Limpieza de almacenes ---
    roles_store.clear()
    users_store.clear()
    alerts_store.clear()
    categories_store.clear()
    notifications_store.clear()
    information_sources_store.clear()
    rss_channels_store.clear()
    stats_store.clear()
    noticias_store.clear()
    noticias_links_vistos.clear()
    active_tokens.clear()
    password_reset_tokens.clear()
    verification_tokens.clear()

    # --- Reinicio de contadores ---
    for key in list(counters.keys()):
        counters[key] = 1

    # --- Re-inyección del seed ---
    create_seed_data()

    yield  # aquí se ejecuta cada test

    # No hace falta teardown adicional: el próximo ciclo limpiará de nuevo.


# ---------------------------------------------------------------------------
# Cliente HTTP de prueba
# ---------------------------------------------------------------------------

@pytest.fixture
def client():
    """Devuelve un TestClient de FastAPI/Starlette para llamadas HTTP síncronas."""
    with TestClient(app) as c:
        yield c


# ---------------------------------------------------------------------------
# Helpers de autenticación
# ---------------------------------------------------------------------------

@pytest.fixture
def admin_token(client):
    """
    Inicia sesión con el usuario administrador creado por el seed y devuelve
    el Bearer token para usarlo en las cabeceras de peticiones protegidas.
    """
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@newsradar.com", "password": "admin123"},
    )
    assert response.status_code == 200, "El login del admin debe funcionar con las credenciales del seed"
    return response.json()["access_token"]


@pytest.fixture
def admin_headers(admin_token):
    """Devuelve el dict de cabeceras HTTP con el token de admin listo para usar."""
    return {"Authorization": f"Bearer {admin_token}"}


@pytest.fixture
def lector_user(client, admin_headers):
    """
    Crea un usuario con rol 'lector' y devuelve sus datos + token.
    Útil para probar restricciones de permisos.
    """
    # Obtenemos el ID del rol lector del seed
    roles = client.get("/api/v1/roles", headers=admin_headers).json()
    lector_role = next(r for r in roles if r["name"] == "lector")

    user_data = {
        "email": "lector@test.com",
        "first_name": "Lector",
        "last_name": "Test",
        "organization": "Org Test",
        "role_ids": [lector_role["id"]],
        "password": "lector123",
    }
    create_resp = client.post("/api/v1/users", json=user_data, headers=admin_headers)
    assert create_resp.status_code == 201

    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "lector@test.com", "password": "lector123"},
    )
    token = login_resp.json()["access_token"]
    return {
        "user": create_resp.json(),
        "token": token,
        "headers": {"Authorization": f"Bearer {token}"},
    }
