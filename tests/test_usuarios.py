"""
test_usuarios.py – Tests unitarios: Gestión de Usuarios y Autenticación
========================================================================
Cubre el Objetivo 5 del enunciado (Gestión de Usuarios):
  - Registro de nuevos usuarios con validación de email y contraseña.
  - Login con credenciales correctas e incorrectas.
  - Recuperación y restablecimiento de contraseña (token 24h).
  - CRUD de usuarios (creación, lectura, actualización, eliminación en cascada).
  - Control de acceso basado en token Bearer.

Principio de aislamiento:
  - El envío real de correos (smtplib) se mockea para no requerir servidor SMTP.
  - No hay base de datos; el almacén in-memory se reinicia en conftest.py.
"""

from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import pytest


# ===========================================================================
# UTILIDADES INTERNAS
# ===========================================================================

class TestHashPassword:
    """Valida la función de hash SHA-256 de contraseñas."""

    def test_hash_is_deterministic(self):
        """El mismo input siempre produce el mismo hash (propiedad determinista)."""
        from app.main import hash_password
        assert hash_password("admin123") == hash_password("admin123")

    def test_different_passwords_produce_different_hashes(self):
        """Contraseñas distintas no deben colisionar."""
        from app.main import hash_password
        assert hash_password("abc123") != hash_password("xyz456")

    def test_hash_is_hex_string(self):
        """El resultado debe ser una cadena hexadecimal de 64 caracteres (SHA-256)."""
        from app.main import hash_password
        result = hash_password("test")
        assert len(result) == 64
        assert all(c in "0123456789abcdef" for c in result)


# ===========================================================================
# AUTENTICACIÓN – LOGIN
# ===========================================================================

class TestLogin:
    """Tests del endpoint POST /api/v1/auth/login."""

    def test_login_admin_seed_ok(self, client):
        """Camino feliz: el admin del seed puede iniciar sesión."""
        resp = client.post(
            "/api/v1/auth/login",
            json={"email": "admin@newsradar.com", "password": "admin123"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert len(data["access_token"]) > 10

    def test_login_wrong_password(self, client):
        """Error: contraseña incorrecta debe devolver 401."""
        resp = client.post(
            "/api/v1/auth/login",
            json={"email": "admin@newsradar.com", "password": "wrong"},
        )
        assert resp.status_code == 401
        assert "credenciales" in resp.json()["detail"].lower()

    def test_login_nonexistent_user(self, client):
        """Error: email no registrado debe devolver 401."""
        resp = client.post(
            "/api/v1/auth/login",
            json={"email": "noexiste@test.com", "password": "cualquiera"},
        )
        assert resp.status_code == 401

    def test_login_empty_password(self, client):
        """Error: contraseña vacía no debe autenticar."""
        resp = client.post(
            "/api/v1/auth/login",
            json={"email": "admin@newsradar.com", "password": ""},
        )
        assert resp.status_code in (401, 422)  # 422 si falla validación Pydantic

    def test_token_allows_protected_endpoint(self, client, admin_headers):
        """Un token válido permite acceder a rutas protegidas."""
        resp = client.get("/api/v1/users", headers=admin_headers)
        assert resp.status_code == 200

    def test_no_token_returns_401(self, client):
        """Sin token Bearer, los endpoints protegidos devuelven 401."""
        resp = client.get("/api/v1/users")
        assert resp.status_code == 401

    def test_invalid_token_returns_401(self, client):
        """Un token aleatorio/inválido devuelve 401."""
        resp = client.get(
            "/api/v1/users",
            headers={"Authorization": "Bearer tokeninvalido12345"},
        )
        assert resp.status_code == 401


# ===========================================================================
# AUTENTICACIÓN – REGISTRO
# ===========================================================================

class TestRegister:
    """Tests del endpoint POST /api/v1/auth/register."""

    @patch("app.main.send_verification_email", return_value=True)
    def test_register_new_user_ok(self, mock_email, client, admin_headers):
        """Camino feliz: registro de nuevo usuario con datos válidos."""
        roles = client.get("/api/v1/roles", headers=admin_headers).json()
        lector_id = next(r["id"] for r in roles if r["name"] == "lector")

        resp = client.post(
            "/api/v1/auth/register",
            json={
                "email": "nuevo@test.com",
                "first_name": "Nuevo",
                "last_name": "Usuario",
                "organization": "UC3M",
                "role_ids": [lector_id],
                "password": "segura123",
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["email"] == "nuevo@test.com"
        assert "password" not in data  # La contraseña NO debe aparecer en la respuesta

    @patch("app.main.send_verification_email", return_value=True)
    def test_register_duplicate_email_returns_409(self, mock_email, client, admin_headers):
        """Error: registrar el mismo email dos veces devuelve 409 Conflict."""
        roles = client.get("/api/v1/roles", headers=admin_headers).json()
        lector_id = next(r["id"] for r in roles if r["name"] == "lector")
        payload = {
            "email": "duplicado@test.com",
            "first_name": "Dup",
            "last_name": "Lic",
            "organization": "UC3M",
            "role_ids": [lector_id],
            "password": "pass123",
        }
        # Primer registro: OK
        client.post("/api/v1/auth/register", json=payload)
        # Segundo registro: debe fallar
        resp = client.post("/api/v1/auth/register", json=payload)
        assert resp.status_code == 409

    def test_register_invalid_email_returns_422(self, client):
        """Error: email malformado debe devolver 422 Unprocessable Entity (validación Pydantic)."""
        resp = client.post(
            "/api/v1/auth/register",
            json={
                "email": "esto-no-es-un-email",
                "first_name": "X",
                "last_name": "Y",
                "organization": "Z",
                "role_ids": [],
                "password": "pass123",
            },
        )
        assert resp.status_code == 422

    def test_register_short_password_returns_422(self, client):
        """Error: contraseña < 6 caracteres debe devolver 422."""
        resp = client.post(
            "/api/v1/auth/register",
            json={
                "email": "corto@test.com",
                "first_name": "X",
                "last_name": "Y",
                "organization": "Z",
                "role_ids": [],
                "password": "123",  # < 6 chars
            },
        )
        assert resp.status_code == 422

    @patch("app.main.send_verification_email", return_value=True)
    def test_register_sends_verification_email(self, mock_email, client, admin_headers):
        """El registro debe disparar el envío de email de verificación (función mockeada)."""
        roles = client.get("/api/v1/roles", headers=admin_headers).json()
        lector_id = next(r["id"] for r in roles if r["name"] == "lector")

        client.post(
            "/api/v1/auth/register",
            json={
                "email": "verify@test.com",
                "first_name": "V",
                "last_name": "U",
                "organization": "UC3M",
                "role_ids": [lector_id],
                "password": "pass123",
            },
        )
        # Verificamos que se llamó a la función de envío exactamente una vez
        mock_email.assert_called_once()
        # Y que el primer argumento es el email correcto
        assert mock_email.call_args[0][0] == "verify@test.com"


# ===========================================================================
# VERIFICACIÓN DE EMAIL
# ===========================================================================

class TestVerifyEmail:
    """Tests del endpoint GET /api/v1/auth/verify-email."""

    def test_verify_valid_token_ok(self, client):
        """Camino feliz: token válido verifica el email correctamente."""
        from app.main import users_store, verification_tokens
        # Inyectamos manualmente un token de verificación
        user_id = list(users_store.keys())[0]  # admin del seed
        test_token = "test_verification_token_abc123"
        verification_tokens[test_token] = {
            "user_id": user_id,
            "expires_at": datetime.now(timezone.utc) + timedelta(hours=24),
        }
        resp = client.get(f"/api/v1/auth/verify-email?token={test_token}")
        assert resp.status_code == 200
        assert "verificado" in resp.json()["message"].lower()

    def test_verify_expired_token_returns_400(self, client):
        """Error: token de verificación expirado (>24h) devuelve 400."""
        from app.main import users_store, verification_tokens
        user_id = list(users_store.keys())[0]
        test_token = "expired_token_xyz"
        verification_tokens[test_token] = {
            "user_id": user_id,
            "expires_at": datetime.now(timezone.utc) - timedelta(hours=1),  # ya expiró
        }
        resp = client.get(f"/api/v1/auth/verify-email?token={test_token}")
        assert resp.status_code == 400
        assert "expirado" in resp.json()["detail"].lower()

    def test_verify_nonexistent_token_returns_400(self, client):
        """Error: token que no existe devuelve 400."""
        resp = client.get("/api/v1/auth/verify-email?token=tokenquenoeexiste99")
        assert resp.status_code == 400

    def test_verify_token_deleted_after_use(self, client):
        """Tras la verificación, el token debe quedar eliminado (uso único)."""
        from app.main import users_store, verification_tokens
        user_id = list(users_store.keys())[0]
        test_token = "one_time_token"
        verification_tokens[test_token] = {
            "user_id": user_id,
            "expires_at": datetime.now(timezone.utc) + timedelta(hours=24),
        }
        # Primera verificación: OK
        client.get(f"/api/v1/auth/verify-email?token={test_token}")
        # Segunda verificación: debe fallar (token ya consumido)
        resp = client.get(f"/api/v1/auth/verify-email?token={test_token}")
        assert resp.status_code == 400


# ===========================================================================
# RECUPERACIÓN DE CONTRASEÑA
# ===========================================================================

class TestPasswordReset:
    """Tests de los endpoints forgot-password y reset-password/confirm."""

    @patch("app.main.send_reset_email", return_value=True)
    def test_forgot_password_known_email(self, mock_email, client):
        """Camino feliz: solicitar reset para email existente devuelve 200."""
        resp = client.post(
            "/api/v1/auth/forgot-password",
            json={"email": "admin@newsradar.com"},
        )
        assert resp.status_code == 200

    @patch("app.main.send_reset_email", return_value=True)
    def test_forgot_password_unknown_email_still_200(self, mock_email, client):
        """
        Seguridad: el endpoint no debe revelar si un email está o no registrado.
        Siempre devuelve 200 con el mismo mensaje genérico.
        """
        resp = client.post(
            "/api/v1/auth/forgot-password",
            json={"email": "noexiste@test.com"},
        )
        assert resp.status_code == 200
        assert "recibirás" in resp.json()["message"].lower() or "registrado" in resp.json()["message"].lower()

    def test_reset_confirm_valid_token_ok(self, client):
        """Camino feliz: token válido actualiza la contraseña."""
        from app.main import users_store, password_reset_tokens
        user_id = list(users_store.keys())[0]
        token = "valid_reset_token_123"
        password_reset_tokens[token] = {
            "user_id": user_id,
            "expires_at": datetime.now(timezone.utc) + timedelta(minutes=30),
        }
        resp = client.post(
            "/api/v1/auth/reset-password/confirm",
            json={"token": token, "new_password": "nuevapass123"},
        )
        assert resp.status_code == 200
        assert "actualizada" in resp.json()["message"].lower()

        # Verificamos que la nueva contraseña funciona para login
        from app.main import hash_password
        user = users_store[user_id]
        assert user.password == hash_password("nuevapass123")

    def test_reset_confirm_expired_token_returns_400(self, client):
        """Error: token de reset expirado devuelve 400."""
        from app.main import users_store, password_reset_tokens
        user_id = list(users_store.keys())[0]
        token = "expired_reset_token"
        password_reset_tokens[token] = {
            "user_id": user_id,
            "expires_at": datetime.now(timezone.utc) - timedelta(minutes=1),  # expirado
        }
        resp = client.post(
            "/api/v1/auth/reset-password/confirm",
            json={"token": token, "new_password": "nuevapass123"},
        )
        assert resp.status_code == 400
        assert "expirado" in resp.json()["detail"].lower()

    def test_reset_confirm_invalid_token_returns_400(self, client):
        """Error: token inexistente devuelve 400."""
        resp = client.post(
            "/api/v1/auth/reset-password/confirm",
            json={"token": "tokenfalso", "new_password": "pass123456"},
        )
        assert resp.status_code == 400

    def test_reset_confirm_token_deleted_after_use(self, client):
        """El token de reset debe eliminarse tras su uso (no reutilizable)."""
        from app.main import users_store, password_reset_tokens
        user_id = list(users_store.keys())[0]
        token = "single_use_reset_token"
        password_reset_tokens[token] = {
            "user_id": user_id,
            "expires_at": datetime.now(timezone.utc) + timedelta(minutes=30),
        }
        client.post(
            "/api/v1/auth/reset-password/confirm",
            json={"token": token, "new_password": "pass1111111"},
        )
        resp = client.post(
            "/api/v1/auth/reset-password/confirm",
            json={"token": token, "new_password": "pass2222222"},
        )
        assert resp.status_code == 400


# ===========================================================================
# CRUD DE USUARIOS
# ===========================================================================

class TestUserCRUD:
    """Tests del CRUD de usuarios (rutas /api/v1/users)."""

    def test_list_users_authenticated(self, client, admin_headers):
        """Camino feliz: un usuario autenticado puede listar usuarios."""
        resp = client.get("/api/v1/users", headers=admin_headers)
        assert resp.status_code == 200
        users = resp.json()
        assert isinstance(users, list)
        assert len(users) >= 1  # al menos el admin del seed

    def test_get_admin_user_ok(self, client, admin_headers):
        """Camino feliz: se puede obtener el usuario admin por su ID."""
        users = client.get("/api/v1/users", headers=admin_headers).json()
        admin = next(u for u in users if u["email"] == "admin@newsradar.com")
        resp = client.get(f"/api/v1/users/{admin['id']}", headers=admin_headers)
        assert resp.status_code == 200
        assert resp.json()["email"] == "admin@newsradar.com"

    def test_get_nonexistent_user_returns_404(self, client, admin_headers):
        """Error: usuario con ID inexistente devuelve 404."""
        resp = client.get("/api/v1/users/99999", headers=admin_headers)
        assert resp.status_code == 404

    def test_create_user_ok(self, client, admin_headers):
        """Camino feliz: creación de usuario con datos válidos."""
        roles = client.get("/api/v1/roles", headers=admin_headers).json()
        lector_id = next(r["id"] for r in roles if r["name"] == "lector")
        resp = client.post(
            "/api/v1/users",
            json={
                "email": "nuevo2@test.com",
                "first_name": "Ana",
                "last_name": "García",
                "organization": "UC3M",
                "role_ids": [lector_id],
                "password": "pass1234",
            },
            headers=admin_headers,
        )
        assert resp.status_code == 201
        assert resp.json()["email"] == "nuevo2@test.com"

    def test_create_user_duplicate_email_409(self, client, admin_headers):
        """Error: email duplicado devuelve 409."""
        payload = {
            "email": "dup2@test.com",
            "first_name": "A",
            "last_name": "B",
            "organization": "Org",
            "role_ids": [],
            "password": "pass1234",
        }
        client.post("/api/v1/users", json=payload, headers=admin_headers)
        resp = client.post("/api/v1/users", json=payload, headers=admin_headers)
        assert resp.status_code == 409

    def test_update_user_ok(self, client, admin_headers):
        """Camino feliz: actualizar el nombre de un usuario existente."""
        users = client.get("/api/v1/users", headers=admin_headers).json()
        admin_id = next(u["id"] for u in users if u["email"] == "admin@newsradar.com")
        resp = client.put(
            f"/api/v1/users/{admin_id}",
            json={"first_name": "SuperAdmin"},
            headers=admin_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["first_name"] == "SuperAdmin"

    def test_delete_user_cascades_alerts(self, client, admin_headers):
        """
        Al eliminar un usuario, sus alertas y notificaciones asociadas también
        deben eliminarse (eliminación en cascada).
        """
        from app.main import alerts_store, notifications_store, users_store

        # Creamos un usuario para borrar
        roles = client.get("/api/v1/roles", headers=admin_headers).json()
        gestor_id = next(r["id"] for r in roles if r["name"] == "gestor")
        user_resp = client.post(
            "/api/v1/users",
            json={
                "email": "borrar@test.com",
                "first_name": "B",
                "last_name": "U",
                "organization": "Org",
                "role_ids": [gestor_id],
                "password": "pass1234",
            },
            headers=admin_headers,
        )
        user_id = user_resp.json()["id"]

        # Creamos una alerta para ese usuario
        alert_resp = client.post(
            f"/api/v1/users/{user_id}/alerts",
            json={
                "name": "Alerta Temp",
                "descriptors": ["temp"],
                "categories": [],
                "rss_channels_ids": [],
                "information_sources_ids": [],
                "cron_expression": "0 * * * *",
            },
            headers=admin_headers,
        )
        alert_id = alert_resp.json()["id"]

        # Eliminamos el usuario
        del_resp = client.delete(f"/api/v1/users/{user_id}", headers=admin_headers)
        assert del_resp.status_code == 204

        # Verificamos cascada
        assert user_id not in users_store
        assert alert_id not in alerts_store

    def test_delete_nonexistent_user_returns_404(self, client, admin_headers):
        """Error: borrar usuario inexistente devuelve 404."""
        resp = client.delete("/api/v1/users/99999", headers=admin_headers)
        assert resp.status_code == 404

    def test_password_not_exposed_in_response(self, client, admin_headers):
        """El campo 'password' nunca debe aparecer en respuestas de usuario."""
        users = client.get("/api/v1/users", headers=admin_headers).json()
        for user in users:
            assert "password" not in user
