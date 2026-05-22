"""
test_notificaciones.py – Tests unitarios: Gestión de Notificaciones
====================================================================
Cubre el Objetivo 3 del enunciado (Gestión de Notificaciones):
  - Creación de notificaciones asociadas a una alerta.
  - Listado de notificaciones filtradas por alerta.
  - Marcado de notificaciones como leídas (read=True).
  - Eliminación de notificaciones individuales.
  - Validación de propiedad: una notificación pertenece a una alerta específica.

Principio de aislamiento:
  - Se inyectan datos directamente en los stores in-memory para evitar
    dependencias de red externas (sin llamadas RSS reales).
"""

from datetime import datetime, timezone

import pytest


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

ALERT_PAYLOAD = {
    "name": "Alerta Notificaciones Test",
    "descriptors": ["test"],
    "categories": [{"code": "14000000", "label": "Sociedad"}],
    "rss_channels_ids": [],
    "information_sources_ids": [],
    "cron_expression": "0 9 * * *",
}

NOTIFICATION_PAYLOAD = {
    "timestamp": "2025-01-15T10:00:00Z",
    "metrics": [{"name": "total", "value": 5.0}],
    "read": False,
}


def _create_user_and_alert(client, admin_headers):
    """Crea un usuario admin + una alerta y devuelve (user_id, alert_id)."""
    users = client.get("/api/v1/users", headers=admin_headers).json()
    user_id = next(u["id"] for u in users if u["email"] == "admin@newsradar.com")
    alert_resp = client.post(
        f"/api/v1/users/{user_id}/alerts",
        json=ALERT_PAYLOAD,
        headers=admin_headers,
    )
    return user_id, alert_resp.json()["id"]


# ===========================================================================
# CREACIÓN DE NOTIFICACIONES
# ===========================================================================

class TestCreateNotification:
    """Tests del endpoint POST /api/v1/users/{user_id}/alerts/{alert_id}/notifications."""

    def test_create_notification_ok(self, client, admin_headers):
        """Camino feliz: crear una notificación para una alerta existente."""
        user_id, alert_id = _create_user_and_alert(client, admin_headers)
        resp = client.post(
            f"/api/v1/users/{user_id}/alerts/{alert_id}/notifications",
            json=NOTIFICATION_PAYLOAD,
            headers=admin_headers,
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["alert_id"] == alert_id
        assert data["read"] is False
        assert data["metrics"][0]["name"] == "total"
        assert data["metrics"][0]["value"] == 5.0

    def test_create_notification_for_nonexistent_alert_returns_404(self, client, admin_headers):
        """Error: crear notificación para una alerta inexistente devuelve 404."""
        users = client.get("/api/v1/users", headers=admin_headers).json()
        user_id = next(u["id"] for u in users if u["email"] == "admin@newsradar.com")
        resp = client.post(
            f"/api/v1/users/{user_id}/alerts/99999/notifications",
            json=NOTIFICATION_PAYLOAD,
            headers=admin_headers,
        )
        assert resp.status_code == 404

    def test_create_notification_wrong_user_returns_404(self, client, admin_headers):
        """
        Error: crear notificación bajo un user_id incorrecto (la alerta no pertenece
        a ese usuario) devuelve 404.
        """
        user_id, alert_id = _create_user_and_alert(client, admin_headers)
        resp = client.post(
            f"/api/v1/users/99999/alerts/{alert_id}/notifications",
            json=NOTIFICATION_PAYLOAD,
            headers=admin_headers,
        )
        assert resp.status_code == 404

    def test_create_multiple_notifications_for_same_alert(self, client, admin_headers):
        """Una alerta puede tener múltiples notificaciones."""
        user_id, alert_id = _create_user_and_alert(client, admin_headers)
        for i in range(3):
            payload = {**NOTIFICATION_PAYLOAD, "metrics": [{"name": "total", "value": float(i)}]}
            resp = client.post(
                f"/api/v1/users/{user_id}/alerts/{alert_id}/notifications",
                json=payload,
                headers=admin_headers,
            )
            assert resp.status_code == 201

        # Listamos y verificamos que hay 3
        list_resp = client.get(
            f"/api/v1/users/{user_id}/alerts/{alert_id}/notifications",
            headers=admin_headers,
        )
        assert len(list_resp.json()) == 3


# ===========================================================================
# LECTURA DE NOTIFICACIONES
# ===========================================================================

class TestReadNotifications:
    """Tests de GET sobre notificaciones."""

    def test_list_notifications_empty(self, client, admin_headers):
        """Camino feliz: una alerta nueva no tiene notificaciones."""
        user_id, alert_id = _create_user_and_alert(client, admin_headers)
        resp = client.get(
            f"/api/v1/users/{user_id}/alerts/{alert_id}/notifications",
            headers=admin_headers,
        )
        assert resp.status_code == 200
        assert resp.json() == []

    def test_get_specific_notification_ok(self, client, admin_headers):
        """Camino feliz: obtener una notificación específica por ID."""
        user_id, alert_id = _create_user_and_alert(client, admin_headers)
        create_resp = client.post(
            f"/api/v1/users/{user_id}/alerts/{alert_id}/notifications",
            json=NOTIFICATION_PAYLOAD,
            headers=admin_headers,
        )
        notif_id = create_resp.json()["id"]

        resp = client.get(
            f"/api/v1/users/{user_id}/alerts/{alert_id}/notifications/{notif_id}",
            headers=admin_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["id"] == notif_id

    def test_get_notification_of_other_alert_returns_404(self, client, admin_headers):
        """
        Error: una notificación pertenece a una alerta concreta.
        Acceder con un alert_id incorrecto devuelve 404.
        """
        user_id, alert_id = _create_user_and_alert(client, admin_headers)
        notif_id = client.post(
            f"/api/v1/users/{user_id}/alerts/{alert_id}/notifications",
            json=NOTIFICATION_PAYLOAD,
            headers=admin_headers,
        ).json()["id"]

        # Creamos una segunda alerta y la usamos como contexto incorrecto
        alert2_id = client.post(
            f"/api/v1/users/{user_id}/alerts",
            json={**ALERT_PAYLOAD, "name": "Alerta 2"},
            headers=admin_headers,
        ).json()["id"]

        resp = client.get(
            f"/api/v1/users/{user_id}/alerts/{alert2_id}/notifications/{notif_id}",
            headers=admin_headers,
        )
        assert resp.status_code == 404

    def test_list_notifications_only_for_own_alert(self, client, admin_headers):
        """
        Las notificaciones listadas deben pertenecer únicamente a la alerta indicada,
        no a otras alertas del mismo usuario.
        """
        user_id, alert_id_1 = _create_user_and_alert(client, admin_headers)
        alert_id_2 = client.post(
            f"/api/v1/users/{user_id}/alerts",
            json={**ALERT_PAYLOAD, "name": "Alerta 2"},
            headers=admin_headers,
        ).json()["id"]

        # Notificación en alerta 1
        client.post(
            f"/api/v1/users/{user_id}/alerts/{alert_id_1}/notifications",
            json=NOTIFICATION_PAYLOAD,
            headers=admin_headers,
        )
        # Notificación en alerta 2
        client.post(
            f"/api/v1/users/{user_id}/alerts/{alert_id_2}/notifications",
            json=NOTIFICATION_PAYLOAD,
            headers=admin_headers,
        )

        # Al listar alerta 1, solo debe aparecer 1 notificación
        list_resp = client.get(
            f"/api/v1/users/{user_id}/alerts/{alert_id_1}/notifications",
            headers=admin_headers,
        )
        notifications = list_resp.json()
        assert len(notifications) == 1
        assert all(n["alert_id"] == alert_id_1 for n in notifications)


# ===========================================================================
# ACTUALIZACIÓN DE NOTIFICACIONES (marcar como leída)
# ===========================================================================

class TestUpdateNotification:
    """Tests del endpoint PUT para notificaciones (principalmente marcar como leída)."""

    def test_mark_notification_as_read(self, client, admin_headers):
        """
        Camino feliz: marcar una notificación como leída (read=True).
        Caso de uso real: el usuario revisar sus alertas en el dashboard.
        """
        user_id, alert_id = _create_user_and_alert(client, admin_headers)
        notif_id = client.post(
            f"/api/v1/users/{user_id}/alerts/{alert_id}/notifications",
            json=NOTIFICATION_PAYLOAD,
            headers=admin_headers,
        ).json()["id"]

        resp = client.put(
            f"/api/v1/users/{user_id}/alerts/{alert_id}/notifications/{notif_id}",
            json={"read": True},
            headers=admin_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["read"] is True

    def test_update_notification_metrics(self, client, admin_headers):
        """Camino feliz: actualizar las métricas de una notificación existente."""
        user_id, alert_id = _create_user_and_alert(client, admin_headers)
        notif_id = client.post(
            f"/api/v1/users/{user_id}/alerts/{alert_id}/notifications",
            json=NOTIFICATION_PAYLOAD,
            headers=admin_headers,
        ).json()["id"]

        resp = client.put(
            f"/api/v1/users/{user_id}/alerts/{alert_id}/notifications/{notif_id}",
            json={"metrics": [{"name": "total", "value": 42.0}, {"name": "nuevas", "value": 10.0}]},
            headers=admin_headers,
        )
        assert resp.status_code == 200
        metrics = resp.json()["metrics"]
        assert any(m["name"] == "total" and m["value"] == 42.0 for m in metrics)

    def test_update_nonexistent_notification_returns_404(self, client, admin_headers):
        """Error: actualizar notificación inexistente devuelve 404."""
        user_id, alert_id = _create_user_and_alert(client, admin_headers)
        resp = client.put(
            f"/api/v1/users/{user_id}/alerts/{alert_id}/notifications/99999",
            json={"read": True},
            headers=admin_headers,
        )
        assert resp.status_code == 404


# ===========================================================================
# ELIMINACIÓN DE NOTIFICACIONES
# ===========================================================================

class TestDeleteNotification:
    """Tests del endpoint DELETE para notificaciones."""

    def test_delete_notification_ok(self, client, admin_headers):
        """Camino feliz: eliminar una notificación existente devuelve 204."""
        user_id, alert_id = _create_user_and_alert(client, admin_headers)
        notif_id = client.post(
            f"/api/v1/users/{user_id}/alerts/{alert_id}/notifications",
            json=NOTIFICATION_PAYLOAD,
            headers=admin_headers,
        ).json()["id"]

        del_resp = client.delete(
            f"/api/v1/users/{user_id}/alerts/{alert_id}/notifications/{notif_id}",
            headers=admin_headers,
        )
        assert del_resp.status_code == 204

        # Verificamos que ya no existe
        get_resp = client.get(
            f"/api/v1/users/{user_id}/alerts/{alert_id}/notifications/{notif_id}",
            headers=admin_headers,
        )
        assert get_resp.status_code == 404

    def test_delete_removes_from_store(self, client, admin_headers):
        """Verificación interna: la notificación debe eliminarse del almacén in-memory."""
        from app.main import notifications_store
        user_id, alert_id = _create_user_and_alert(client, admin_headers)
        notif_id = client.post(
            f"/api/v1/users/{user_id}/alerts/{alert_id}/notifications",
            json=NOTIFICATION_PAYLOAD,
            headers=admin_headers,
        ).json()["id"]

        assert notif_id in notifications_store
        client.delete(
            f"/api/v1/users/{user_id}/alerts/{alert_id}/notifications/{notif_id}",
            headers=admin_headers,
        )
        assert notif_id not in notifications_store

    def test_delete_nonexistent_notification_returns_404(self, client, admin_headers):
        """Error: borrar una notificación que no existe devuelve 404."""
        user_id, alert_id = _create_user_and_alert(client, admin_headers)
        resp = client.delete(
            f"/api/v1/users/{user_id}/alerts/{alert_id}/notifications/99999",
            headers=admin_headers,
        )
        assert resp.status_code == 404
