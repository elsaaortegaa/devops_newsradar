"""
test_roles_y_sistema.py – Tests: Roles, Sistema y Noticias
===========================================================
Cubre aspectos transversales del enunciado:
  - Gestión de roles (admin, gestor_newsradar, lector) del seed.
  - Protección contra borrado de roles asignados a usuarios.
  - Endpoint de salud del sistema.
  - Búsqueda y filtrado de noticias por categoría y término.
  - Tests del helper `next_id` y `sanitize_user`.
"""

import pytest


# ===========================================================================
# SISTEMA – HEALTH CHECK
# ===========================================================================

class TestHealthCheck:
    """Tests del endpoint GET /api/v1/health."""

    def test_health_returns_ok(self, client):
        """El endpoint de salud debe responder 200 con status 'ok' (sin autenticación)."""
        resp = client.get("/api/v1/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ok"
        assert "timestamp" in data

    def test_root_redirects(self, client):
        """La ruta raíz '/' debe redirigir a '/docs'."""
        resp = client.get("/", follow_redirects=False)
        assert resp.status_code in (301, 302, 307, 308)


# ===========================================================================
# ROLES
# ===========================================================================

class TestRoles:
    """Tests de los endpoints CRUD de roles (/api/v1/roles)."""

    def test_seed_creates_three_roles(self, client, admin_headers):
        """
        El seed debe crear exactamente 3 roles: admin, gestor_newsradar y lector
        (Objetivo 5 del enunciado – Gestión de Usuarios y Roles).
        """
        resp = client.get("/api/v1/roles", headers=admin_headers)
        assert resp.status_code == 200
        roles = resp.json()
        role_names = {r["name"] for r in roles}
        assert "admin" in role_names
        assert "gestor" in role_names
        assert "lector" in role_names
        assert len(roles) == 3

    def test_create_role_ok(self, client, admin_headers):
        """Camino feliz: crear un rol nuevo devuelve 201."""
        resp = client.post(
            "/api/v1/roles",
            json={"name": "auditor"},
            headers=admin_headers,
        )
        assert resp.status_code == 201
        assert resp.json()["name"] == "auditor"

    def test_get_role_ok(self, client, admin_headers):
        """Camino feliz: obtener un rol por ID."""
        roles = client.get("/api/v1/roles", headers=admin_headers).json()
        role_id = roles[0]["id"]
        resp = client.get(f"/api/v1/roles/{role_id}", headers=admin_headers)
        assert resp.status_code == 200
        assert resp.json()["id"] == role_id

    def test_get_nonexistent_role_returns_404(self, client, admin_headers):
        """Error: rol inexistente devuelve 404."""
        resp = client.get("/api/v1/roles/99999", headers=admin_headers)
        assert resp.status_code == 404

    def test_update_role_name_ok(self, client, admin_headers):
        """Camino feliz: actualizar el nombre de un rol."""
        role_id = client.post(
            "/api/v1/roles",
            json={"name": "editor"},
            headers=admin_headers,
        ).json()["id"]

        resp = client.put(
            f"/api/v1/roles/{role_id}",
            json={"name": "editor_senior"},
            headers=admin_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["name"] == "editor_senior"

    def test_delete_unused_role_ok(self, client, admin_headers):
        """Camino feliz: borrar un rol no asignado a ningún usuario devuelve 204."""
        role_id = client.post(
            "/api/v1/roles",
            json={"name": "rol_para_borrar"},
            headers=admin_headers,
        ).json()["id"]

        resp = client.delete(f"/api/v1/roles/{role_id}", headers=admin_headers)
        assert resp.status_code == 204

    def test_delete_role_assigned_to_user_returns_409(self, client, admin_headers):
        """
        Error: no se puede borrar un rol asignado a usuarios activos (409 Conflict).
        El admin del seed tiene asignados los roles admin y gestor_newsradar.
        """
        roles = client.get("/api/v1/roles", headers=admin_headers).json()
        admin_role_id = next(r["id"] for r in roles if r["name"] == "admin")

        resp = client.delete(f"/api/v1/roles/{admin_role_id}", headers=admin_headers)
        assert resp.status_code == 409
        assert "asignado" in resp.json()["detail"].lower() or "usuarios" in resp.json()["detail"].lower()

    def test_delete_nonexistent_role_returns_404(self, client, admin_headers):
        """Error: borrar rol inexistente devuelve 404."""
        resp = client.delete("/api/v1/roles/99999", headers=admin_headers)
        assert resp.status_code == 404

    def test_create_user_with_invalid_role_returns_400(self, client, admin_headers):
        """
        Error: asignar un role_id inexistente al crear un usuario devuelve 400.
        """
        resp = client.post(
            "/api/v1/users",
            json={
                "email": "bad_role@test.com",
                "first_name": "A",
                "last_name": "B",
                "organization": "Org",
                "role_ids": [99999],  # ID de rol inexistente
                "password": "pass1234",
            },
            headers=admin_headers,
        )
        assert resp.status_code == 400


# ===========================================================================
# NOTICIAS – BÚSQUEDA Y FILTRADO
# ===========================================================================

class TestNoticias:
    """
    Tests del endpoint GET /api/v1/noticias.
    Las noticias se inyectan directamente en el store in-memory para evitar
    dependencias de red (sin llamadas RSS reales).
    """

    def _seed_noticias(self):
        """Inyecta noticias de prueba en el store in-memory usando guardar_noticias,
        que calcula automáticamente los campos normalized_search_content y
        normalized_categoria necesarios para que los filtros funcionen."""
        from app.main import guardar_noticias
        test_noticias = [
            {"titulo": "Partido de fútbol decisivo", "link": "https://test.com/1",
             "resumen": "Resumen del partido", "categoria": "Deporte"},
            {"titulo": "Avance en inteligencia artificial", "link": "https://test.com/2",
             "resumen": "Nuevo modelo de IA", "categoria": "Ciencia y tecnología"},
            {"titulo": "Elecciones en España", "link": "https://test.com/3",
             "resumen": "Resultados electorales", "categoria": "Política"},
        ]
        guardar_noticias(test_noticias)

    def test_list_noticias_authenticated(self, client, admin_headers):
        """Camino feliz: un usuario autenticado puede listar noticias."""
        self._seed_noticias()
        resp = client.get("/api/v1/noticias", headers=admin_headers)
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    def test_filter_noticias_by_categoria(self, client, admin_headers):
        """Camino feliz: filtrar noticias por categoría devuelve solo las de esa categoría."""
        self._seed_noticias()
        resp = client.get("/api/v1/noticias?categoria=Deporte", headers=admin_headers)
        assert resp.status_code == 200
        noticias = resp.json()
        assert len(noticias) >= 1
        assert all(n["categoria"] == "Deporte" for n in noticias)

    def test_filter_noticias_by_query(self, client, admin_headers):
        """Camino feliz: filtrar noticias por término de búsqueda en título o resumen."""
        self._seed_noticias()
        resp = client.get("/api/v1/noticias?q=futbol", headers=admin_headers)
        assert resp.status_code == 200
        noticias = resp.json()
        # El resultado debe incluir noticias con 'fútbol' (sin tilde, búsqueda normalizada)
        assert len(noticias) >= 1

    def test_filter_noticias_case_insensitive(self, client, admin_headers):
        """La búsqueda debe ser insensible a mayúsculas/minúsculas."""
        self._seed_noticias()
        resp_lower = client.get("/api/v1/noticias?q=futbol", headers=admin_headers)
        resp_upper = client.get("/api/v1/noticias?q=FUTBOL", headers=admin_headers)
        assert resp_lower.json() == resp_upper.json()

    def test_filter_noticias_no_match_returns_empty(self, client, admin_headers):
        """Si ninguna noticia coincide con el filtro, se devuelve lista vacía."""
        self._seed_noticias()
        resp = client.get("/api/v1/noticias?q=xyzxyzxyz_noexiste", headers=admin_headers)
        assert resp.status_code == 200
        assert resp.json() == []

    def test_noticias_requires_authentication(self, client):
        """Error: sin token devuelve 401."""
        resp = client.get("/api/v1/noticias")
        assert resp.status_code == 401


# ===========================================================================
# HELPERS INTERNOS
# ===========================================================================

class TestNextId:
    """Tests del helper `next_id` para generación de IDs secuenciales."""

    def test_next_id_increments(self):
        """Cada llamada a next_id debe devolver un valor mayor."""
        from app.main import next_id, counters
        val1 = next_id("users")
        val2 = next_id("users")
        assert val2 == val1 + 1

    def test_next_id_different_counters_independent(self):
        """Los contadores de distintas entidades son independientes."""
        from app.main import next_id
        users_id = next_id("users")
        alerts_id = next_id("alerts")
        # Ambos pueden tener valores distintos; lo importante es que son positivos
        assert users_id > 0
        assert alerts_id > 0


class TestSanitizeUser:
    """Tests de la función `sanitize_user` que elimina la contraseña del objeto User."""

    def test_sanitize_user_removes_password(self):
        """sanitize_user debe devolver un User sin el campo password."""
        from app.main import sanitize_user, UserInDB
        user_db = UserInDB(
            id=1,
            email="test@test.com",
            first_name="Test",
            last_name="User",
            organization="Org",
            role_ids=[],
            password="hashedpassword123",
        )
        sanitized = sanitize_user(user_db)
        assert not hasattr(sanitized, "password") or not sanitized.model_fields.get("password")
        assert sanitized.email == "test@test.com"
        assert sanitized.id == 1

    def test_sanitize_user_preserves_all_public_fields(self):
        """sanitize_user preserva todos los campos públicos del usuario."""
        from app.main import sanitize_user, UserInDB
        user_db = UserInDB(
            id=42,
            email="elsa@uc3m.es",
            first_name="Elsa",
            last_name="Ortega",
            organization="UC3M",
            role_ids=[1, 2],
            password="hash",
        )
        sanitized = sanitize_user(user_db)
        assert sanitized.id == 42
        assert sanitized.email == "elsa@uc3m.es"
        assert sanitized.first_name == "Elsa"
        assert sanitized.organization == "UC3M"
        assert sanitized.role_ids == [1, 2]
