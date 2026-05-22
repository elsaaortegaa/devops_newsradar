"""
test_alertas.py – Tests unitarios: Gestión de Alertas
======================================================
Cubre el Objetivo 1 del enunciado (Gestión de Alertas):
  - Creación con validación del límite máximo de 20 alertas por usuario.
  - Control de permisos: solo gestor y admin pueden crear/editar/borrar.
  - Lectura de alertas por usuario (con comprobación de propiedad).
  - Actualización y eliminación de alertas con borrado en cascada de notificaciones.

Principio de aislamiento:
  - No se realizan llamadas reales a feeds RSS (se mockea `_run_rss_processing`).
  - Todos los datos persisten únicamente en los diccionarios in-memory reseteados
    por la fixture `reset_stores` de conftest.py.
"""

from unittest.mock import patch

import pytest


# ---------------------------------------------------------------------------
# Helpers locales
# ---------------------------------------------------------------------------

ALERT_PAYLOAD_BASE = {
    "name": "Alerta de prueba",
    "descriptors": ["tecnología", "IA"],
    "categories": [{"code": "13000000", "label": "Ciencia y tecnología"}],  # código IPTC real
    "rss_channels_ids": [],
    "information_sources_ids": [],
    "cron_expression": "0 8 * * *",
}


def _get_admin_id(client, admin_headers):
    """Devuelve el ID del usuario admin del seed."""
    users = client.get("/api/v1/users", headers=admin_headers).json()
    return next(u["id"] for u in users if u["email"] == "admin@newsradar.com")


# ===========================================================================
# CREACIÓN DE ALERTAS
# ===========================================================================

class TestCreateAlert:
    """Tests del endpoint POST /api/v1/users/{user_id}/alerts."""

    def test_create_alert_ok(self, client, admin_headers):
        """Camino feliz: un gestor puede crear una alerta para un usuario."""
        user_id = _get_admin_id(client, admin_headers)
        resp = client.post(
            f"/api/v1/users/{user_id}/alerts",
            json=ALERT_PAYLOAD_BASE,
            headers=admin_headers,
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["name"] == "Alerta de prueba"
        assert data["user_id"] == user_id
        assert "id" in data

    def test_create_alert_requires_authentication(self, client, admin_headers):
        """Error: sin token se devuelve 401."""
        user_id = _get_admin_id(client, admin_headers)
        resp = client.post(
            f"/api/v1/users/{user_id}/alerts",
            json=ALERT_PAYLOAD_BASE,
        )
        assert resp.status_code == 401

    def test_create_alert_lector_forbidden(self, client, lector_user, admin_headers):
        """
        Error: un usuario con rol 'lector' no puede crear alertas (403 Forbidden).
        Objetivo 5 del enunciado: el lector solo tiene acceso en modo lectura.
        """
        user_id = _get_admin_id(client, admin_headers)
        resp = client.post(
            f"/api/v1/users/{user_id}/alerts",
            json=ALERT_PAYLOAD_BASE,
            headers=lector_user["headers"],
        )
        assert resp.status_code == 403
        assert "permisos" in resp.json()["detail"].lower() or "gestor" in resp.json()["detail"].lower()

    def test_create_alert_for_nonexistent_user_returns_404(self, client, admin_headers):
        """Error: crear alerta para un usuario inexistente devuelve 404."""
        resp = client.post(
            "/api/v1/users/99999/alerts",
            json=ALERT_PAYLOAD_BASE,
            headers=admin_headers,
        )
        assert resp.status_code == 404

    def test_create_alert_missing_required_fields_returns_422(self, client, admin_headers):
        """Error: payload sin campos obligatorios ('name', 'cron_expression') devuelve 422."""
        user_id = _get_admin_id(client, admin_headers)
        resp = client.post(
            f"/api/v1/users/{user_id}/alerts",
            json={"descriptors": ["test"]},  # faltan 'name' y 'cron_expression'
            headers=admin_headers,
        )
        assert resp.status_code == 422

    # -----------------------------------------------------------------------
    # LÍMITE MÁXIMO DE 20 ALERTAS (Objetivo 1 – regla de negocio clave)
    # -----------------------------------------------------------------------

    def test_alert_limit_exactly_20_allowed(self, client, admin_headers):
        """
        Camino feliz: se pueden crear exactamente 20 alertas para un usuario.
        La vigesima alerta debe crearse con éxito (201).
        """
        user_id = _get_admin_id(client, admin_headers)
        for i in range(20):
            payload = {**ALERT_PAYLOAD_BASE, "name": f"Alerta {i+1}"}
            resp = client.post(
                f"/api/v1/users/{user_id}/alerts",
                json=payload,
                headers=admin_headers,
            )
            assert resp.status_code == 201, f"La alerta {i+1} debería crearse bien"

    def test_alert_limit_21st_returns_409(self, client, admin_headers):
        """
        Error CRÍTICO: intentar crear la alerta número 21 debe devolver 409.
        Requisito explícito del Objetivo 1: máximo 20 alertas por usuario.
        """
        user_id = _get_admin_id(client, admin_headers)
        # Creamos 20 alertas
        for i in range(20):
            client.post(
                f"/api/v1/users/{user_id}/alerts",
                json={**ALERT_PAYLOAD_BASE, "name": f"Alerta {i+1}"},
                headers=admin_headers,
            )
        # La 21ª debe fallar
        resp = client.post(
            f"/api/v1/users/{user_id}/alerts",
            json={**ALERT_PAYLOAD_BASE, "name": "Alerta 21 – debe fallar"},
            headers=admin_headers,
        )
        assert resp.status_code == 409
        assert "20" in resp.json()["detail"]  # El mensaje debe mencionar el límite

    def test_alert_limit_independent_per_user(self, client, admin_headers):
        """
        El límite de 20 alertas es por usuario. Otro usuario tiene su propio contador.
        """
        roles = client.get("/api/v1/roles", headers=admin_headers).json()
        gestor_id = next(r["id"] for r in roles if r["name"] == "gestor")

        # Creamos un segundo usuario gestor
        user2_resp = client.post(
            "/api/v1/users",
            json={
                "email": "gestor2@test.com",
                "first_name": "G2",
                "last_name": "U2",
                "organization": "Org",
                "role_ids": [gestor_id],
                "password": "pass1234",
            },
            headers=admin_headers,
        )
        user2_id = user2_resp.json()["id"]

        admin_id = _get_admin_id(client, admin_headers)

        # Llenamos las 20 alertas del admin
        for i in range(20):
            client.post(
                f"/api/v1/users/{admin_id}/alerts",
                json={**ALERT_PAYLOAD_BASE, "name": f"Alerta Admin {i+1}"},
                headers=admin_headers,
            )

        # El segundo usuario aún puede crear alertas
        resp = client.post(
            f"/api/v1/users/{user2_id}/alerts",
            json={**ALERT_PAYLOAD_BASE, "name": "Alerta User2"},
            headers=admin_headers,
        )
        assert resp.status_code == 201


# ===========================================================================
# LECTURA DE ALERTAS
# ===========================================================================

class TestReadAlerts:
    """Tests de los endpoints GET para alertas."""

    def test_list_user_alerts_empty(self, client, admin_headers):
        """Camino feliz: un usuario sin alertas devuelve lista vacía."""
        user_id = _get_admin_id(client, admin_headers)
        resp = client.get(f"/api/v1/users/{user_id}/alerts", headers=admin_headers)
        assert resp.status_code == 200
        assert resp.json() == []

    def test_list_user_alerts_after_creation(self, client, admin_headers):
        """Camino feliz: tras crear alertas, se listan correctamente."""
        user_id = _get_admin_id(client, admin_headers)
        client.post(
            f"/api/v1/users/{user_id}/alerts",
            json={**ALERT_PAYLOAD_BASE, "name": "Alerta A"},
            headers=admin_headers,
        )
        client.post(
            f"/api/v1/users/{user_id}/alerts",
            json={**ALERT_PAYLOAD_BASE, "name": "Alerta B"},
            headers=admin_headers,
        )
        resp = client.get(f"/api/v1/users/{user_id}/alerts", headers=admin_headers)
        assert resp.status_code == 200
        assert len(resp.json()) == 2

    def test_get_specific_alert_ok(self, client, admin_headers):
        """Camino feliz: obtener una alerta específica por ID."""
        user_id = _get_admin_id(client, admin_headers)
        create_resp = client.post(
            f"/api/v1/users/{user_id}/alerts",
            json=ALERT_PAYLOAD_BASE,
            headers=admin_headers,
        )
        alert_id = create_resp.json()["id"]

        resp = client.get(
            f"/api/v1/users/{user_id}/alerts/{alert_id}",
            headers=admin_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["id"] == alert_id

    def test_get_alert_wrong_user_returns_404(self, client, admin_headers):
        """
        Error: obtener la alerta de un usuario usando el ID de otro usuario devuelve 404.
        Garantiza el aislamiento de datos entre usuarios.
        """
        from app.main import alerts_store, Alert
        admin_id = _get_admin_id(client, admin_headers)
        create_resp = client.post(
            f"/api/v1/users/{admin_id}/alerts",
            json=ALERT_PAYLOAD_BASE,
            headers=admin_headers,
        )
        alert_id = create_resp.json()["id"]

        # Intentamos acceder a esa alerta con un user_id incorrecto (9999)
        resp = client.get(
            f"/api/v1/users/9999/alerts/{alert_id}",
            headers=admin_headers,
        )
        assert resp.status_code == 404


# ===========================================================================
# ACTUALIZACIÓN DE ALERTAS
# ===========================================================================

class TestUpdateAlert:
    """Tests del endpoint PUT /api/v1/users/{user_id}/alerts/{alert_id}."""

    def test_update_alert_ok(self, client, admin_headers):
        """Camino feliz: el gestor puede modificar el nombre de una alerta."""
        user_id = _get_admin_id(client, admin_headers)
        alert_id = client.post(
            f"/api/v1/users/{user_id}/alerts",
            json=ALERT_PAYLOAD_BASE,
            headers=admin_headers,
        ).json()["id"]

        resp = client.put(
            f"/api/v1/users/{user_id}/alerts/{alert_id}",
            json={
                "name": "Alerta Actualizada",
                "rss_channels_ids": [],
                "information_sources_ids": [],
            },
            headers=admin_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["name"] == "Alerta Actualizada"

    def test_update_alert_lector_forbidden(self, client, lector_user, admin_headers):
        """Error: el lector no puede actualizar alertas (403)."""
        user_id = _get_admin_id(client, admin_headers)
        alert_id = client.post(
            f"/api/v1/users/{user_id}/alerts",
            json=ALERT_PAYLOAD_BASE,
            headers=admin_headers,
        ).json()["id"]

        resp = client.put(
            f"/api/v1/users/{user_id}/alerts/{alert_id}",
            json={"name": "Intento de cambio", "rss_channels_ids": [], "information_sources_ids": []},
            headers=lector_user["headers"],
        )
        assert resp.status_code == 403


# ===========================================================================
# ELIMINACIÓN DE ALERTAS
# ===========================================================================

class TestDeleteAlert:
    """Tests del endpoint DELETE /api/v1/users/{user_id}/alerts/{alert_id}."""

    def test_delete_alert_ok(self, client, admin_headers):
        """Camino feliz: el gestor puede eliminar una alerta."""
        user_id = _get_admin_id(client, admin_headers)
        alert_id = client.post(
            f"/api/v1/users/{user_id}/alerts",
            json=ALERT_PAYLOAD_BASE,
            headers=admin_headers,
        ).json()["id"]

        resp = client.delete(
            f"/api/v1/users/{user_id}/alerts/{alert_id}",
            headers=admin_headers,
        )
        assert resp.status_code == 204

        # Verificamos que ya no existe
        get_resp = client.get(
            f"/api/v1/users/{user_id}/alerts/{alert_id}",
            headers=admin_headers,
        )
        assert get_resp.status_code == 404

    def test_delete_alert_cascades_notifications(self, client, admin_headers):
        """Al borrar una alerta, sus notificaciones deben borrarse en cascada."""
        from app.main import notifications_store, Notification
        from datetime import datetime, timezone

        user_id = _get_admin_id(client, admin_headers)
        alert_id = client.post(
            f"/api/v1/users/{user_id}/alerts",
            json=ALERT_PAYLOAD_BASE,
            headers=admin_headers,
        ).json()["id"]

        # Creamos una notificación para esa alerta directamente en el store
        from app.main import notifications_store, counters
        notif_id = counters["notifications"]
        counters["notifications"] += 1
        notifications_store[notif_id] = Notification(
            id=notif_id,
            alert_id=alert_id,
            timestamp=datetime.now(timezone.utc),
            metrics=[],
            read=False,
        )

        # Borramos la alerta
        client.delete(
            f"/api/v1/users/{user_id}/alerts/{alert_id}",
            headers=admin_headers,
        )

        # La notificación también debe haber desaparecido
        assert notif_id not in notifications_store

    def test_delete_alert_lector_forbidden(self, client, lector_user, admin_headers):
        """Error: el lector no puede eliminar alertas (403)."""
        user_id = _get_admin_id(client, admin_headers)
        alert_id = client.post(
            f"/api/v1/users/{user_id}/alerts",
            json=ALERT_PAYLOAD_BASE,
            headers=admin_headers,
        ).json()["id"]

        resp = client.delete(
            f"/api/v1/users/{user_id}/alerts/{alert_id}",
            headers=lector_user["headers"],
        )
        assert resp.status_code == 403

    def test_delete_nonexistent_alert_returns_404(self, client, admin_headers):
        """Error: borrar alerta inexistente devuelve 404."""
        user_id = _get_admin_id(client, admin_headers)
        resp = client.delete(
            f"/api/v1/users/{user_id}/alerts/99999",
            headers=admin_headers,
        )
        assert resp.status_code == 404
