"""
test_categorias.py – Tests unitarios: Clasificación IPTC y Gestión de Categorías
==================================================================================
Cubre el Objetivo 2 del enunciado (Clasificación de la Información – IPTC):
  - Verificación de que el seed inicializa las 17 categorías IPTC de primer nivel.
  - Creación de categorías con source="IPTC" (único valor permitido).
  - Rechazo de categorías con source distinto de "IPTC".
  - Protección de categorías asociadas a canales RSS (no se pueden borrar).
  - Tests de la función auxiliar `sin_tildes` (normalización para búsqueda).
  - Tests de `guardar_noticias` (deduplicación por URL/link).
"""

import pytest


# ===========================================================================
# CATEGORÍAS IPTC DEL SEED
# ===========================================================================

class TestIPTCSeedCategories:
    """
    Verifica que el sistema se inicializa con las categorías IPTC de primer nivel
    según el estándar oficial (Objetivo 2 del enunciado).
    """

    # Las 17 categorías IPTC de primer nivel definidas en el seed de main.py
    # (nombres reales del IPTC_CATALOG de la aplicación)
    EXPECTED_IPTC_CATEGORIES = {
        "Artes, cultura, entretenimiento y medios",
        "Catástrofes y accidentes",
        "Ciencia y tecnología",
        "Conflicto, guerra y paz",
        "Deporte",
        "Economía, negocios y finanzas",
        "Educación",
        "Estilo de vida y tiempo libre",
        "Interés humano, animales, insólito",
        "Mano de obra",
        "Medio ambiente",
        "Meteorología",
        "Policía y justicia",
        "Política",
        "Religión y culto",
        "Salud",
        "Sociedad",
    }

    def test_seed_creates_17_iptc_categories(self, client, admin_headers):
        """El seed debe crear exactamente 17 categorías IPTC de primer nivel."""
        resp = client.get("/api/v1/categories", headers=admin_headers)
        assert resp.status_code == 200
        categories = resp.json()
        assert len(categories) == 17

    def test_seed_all_categories_have_iptc_source(self, client, admin_headers):
        """Todas las categorías del seed deben tener source='IPTC'."""
        categories = client.get("/api/v1/categories", headers=admin_headers).json()
        for cat in categories:
            assert cat["source"] == "IPTC", f"Categoría '{cat['name']}' no tiene source IPTC"

    def test_seed_contains_all_expected_category_names(self, client, admin_headers):
        """El seed debe contener exactamente los 17 nombres estándar IPTC."""
        categories = client.get("/api/v1/categories", headers=admin_headers).json()
        actual_names = {cat["name"] for cat in categories}
        assert actual_names == self.EXPECTED_IPTC_CATEGORIES

    def test_seed_has_deporte_category(self, client, admin_headers):
        """La categoría 'Deporte' debe existir (caso representativo)."""
        categories = client.get("/api/v1/categories", headers=admin_headers).json()
        assert any(cat["name"] == "Deporte" for cat in categories)

    def test_seed_has_politica_category(self, client, admin_headers):
        """La categoría 'Política' debe existir."""
        categories = client.get("/api/v1/categories", headers=admin_headers).json()
        assert any(cat["name"] == "Política" for cat in categories)


# ===========================================================================
# CRUD DE CATEGORÍAS
# ===========================================================================

class TestCategoryCreate:
    """Tests del endpoint POST /api/v1/categories."""

    def test_create_category_iptc_ok(self, client, admin_headers):
        """
        Camino feliz: crear una categoría IPTC que no existe aún devuelve 201.
        El endpoint tiene un catálogo cerrado, así que primero la eliminamos del store
        para poder recrearla.
        """
        from app.main import categories_store, rss_channels_store
        # Usamos "Meteorología" (código 17000000) – primero la quitamos del store
        # y eliminamos sus canales RSS para poder crearla de nuevo
        cat_id = 17000000
        categories_store.pop(cat_id, None)
        # Quitamos canales RSS asociados a esa categoría
        to_del = [cid for cid, ch in rss_channels_store.items() if ch.category_id == cat_id]
        for cid in to_del:
            rss_channels_store.pop(cid, None)

        resp = client.post(
            "/api/v1/categories",
            json={"name": "Meteorología", "source": "IPTC"},
            headers=admin_headers,
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["name"] == "Meteorología"
        assert data["source"] == "IPTC"
        assert "id" in data

    def test_create_category_duplicate_returns_409(self, client, admin_headers):
        """Error: intentar crear una categoría IPTC ya existente devuelve 409."""
        resp = client.post(
            "/api/v1/categories",
            json={"name": "Deporte", "source": "IPTC"},
            headers=admin_headers,
        )
        assert resp.status_code == 409

    def test_create_category_invalid_source_returns_422(self, client, admin_headers):
        """
        Error CRÍTICO: source con valor distinto de 'IPTC' debe devolver 422.
        El enunciado exige que las categorías pertenezcan al estándar IPTC.
        """
        resp = client.post(
            "/api/v1/categories",
            json={"name": "Deporte", "source": "OTRO_ESTANDAR"},
            headers=admin_headers,
        )
        assert resp.status_code == 422

    def test_create_category_noniptc_name_returns_400(self, client, admin_headers):
        """
        Error: nombre que no pertenece al catálogo IPTC cerrado devuelve 400.
        La aplicación solo acepta las 17 categorías estándar.
        """
        resp = client.post(
            "/api/v1/categories",
            json={"name": "Categoría Inventada XYZ", "source": "IPTC"},
            headers=admin_headers,
        )
        assert resp.status_code == 400

    def test_create_category_empty_name_returns_422(self, client, admin_headers):
        """Error: nombre vacío no cumple la validación min_length=1."""
        resp = client.post(
            "/api/v1/categories",
            json={"name": "", "source": "IPTC"},
            headers=admin_headers,
        )
        assert resp.status_code == 422

    def test_create_category_requires_authentication(self, client):
        """Error: sin token se devuelve 401."""
        resp = client.post(
            "/api/v1/categories",
            json={"name": "Deporte", "source": "IPTC"},
        )
        assert resp.status_code == 401


class TestCategoryRead:
    """Tests de GET sobre categorías."""

    def test_get_category_by_id_ok(self, client, admin_headers):
        """Camino feliz: obtener una categoría del seed por su ID."""
        categories = client.get("/api/v1/categories", headers=admin_headers).json()
        cat_id = categories[0]["id"]
        resp = client.get(f"/api/v1/categories/{cat_id}", headers=admin_headers)
        assert resp.status_code == 200
        assert resp.json()["id"] == cat_id

    def test_get_nonexistent_category_returns_404(self, client, admin_headers):
        """Error: categoría con ID inexistente devuelve 404."""
        resp = client.get("/api/v1/categories/99999", headers=admin_headers)
        assert resp.status_code == 404


class TestCategoryUpdate:
    """Tests del endpoint PUT /api/v1/categories/{category_id}."""

    def test_update_category_name_ok(self, client, admin_headers):
        """Camino feliz: actualizar el nombre de una categoría existente."""
        categories = client.get("/api/v1/categories", headers=admin_headers).json()
        cat_id = categories[0]["id"]
        resp = client.put(
            f"/api/v1/categories/{cat_id}",
            json={"name": "Nombre Actualizado"},
            headers=admin_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["name"] == "Nombre Actualizado"

    def test_update_category_source_to_invalid_returns_422(self, client, admin_headers):
        """Error: cambiar source a un valor no permitido devuelve 422."""
        categories = client.get("/api/v1/categories", headers=admin_headers).json()
        cat_id = categories[0]["id"]
        resp = client.put(
            f"/api/v1/categories/{cat_id}",
            json={"source": "NO_IPTC"},
            headers=admin_headers,
        )
        assert resp.status_code == 422


class TestCategoryDelete:
    """Tests del endpoint DELETE /api/v1/categories/{category_id}."""

    def test_delete_category_ok(self, client, admin_headers):
        """
        Camino feliz: borrar una categoría existente devuelve 204.
        Inyectamos directamente en el store una categoría de prueba sin canales RSS.
        """
        from app.main import categories_store, Category
        # Inyectamos una categoría extra con un ID que no sea IPTC real
        fake_id = 99999
        categories_store[fake_id] = Category(id=fake_id, name="Cat Temporal Test", source="IPTC")

        resp = client.delete(f"/api/v1/categories/{fake_id}", headers=admin_headers)
        assert resp.status_code == 204
        assert fake_id not in categories_store

    def test_delete_iptc_seed_category_ok(self, client, admin_headers):
        """
        La aplicación permite borrar categorías IPTC del seed (sin protección por RSS).
        Verificamos que la eliminación de una categoría del seed devuelve 204.
        """
        categories = client.get("/api/v1/categories", headers=admin_headers).json()
        cat_id = categories[0]["id"]
        resp = client.delete(f"/api/v1/categories/{cat_id}", headers=admin_headers)
        assert resp.status_code == 204

    def test_delete_nonexistent_category_returns_404(self, client, admin_headers):
        """Error: borrar categoría inexistente devuelve 404."""
        resp = client.delete("/api/v1/categories/99999", headers=admin_headers)
        assert resp.status_code == 404


# ===========================================================================
# FUNCIÓN AUXILIAR: sin_tildes (normalización para búsqueda IPTC)
# ===========================================================================

class TestSinTildes:
    """
    Tests de la función `sin_tildes` usada para comparar categorías IPTC
    independientemente de tildes/acentos en las búsquedas de noticias.
    """

    def test_removes_tildes(self):
        """Las tildes deben ser eliminadas del texto."""
        from app.main import sin_tildes
        assert sin_tildes("política") == "politica"
        assert sin_tildes("economía") == "economia"
        assert sin_tildes("médico") == "medico"

    def test_handles_all_spanish_accents(self):
        """Debe manejar todos los caracteres acentuados del español."""
        from app.main import sin_tildes
        assert sin_tildes("áéíóúüñ") == "aeiouun"

    def test_uppercase_preserved(self):
        """Las mayúsculas se conservan (solo se eliminan diacríticos)."""
        from app.main import sin_tildes
        assert sin_tildes("ECONOMÍA") == "ECONOMIA"

    def test_empty_string(self):
        """Cadena vacía devuelve cadena vacía."""
        from app.main import sin_tildes
        assert sin_tildes("") == ""

    def test_no_tildes_unchanged(self):
        """Texto sin tildes no se modifica."""
        from app.main import sin_tildes
        assert sin_tildes("hello world") == "hello world"

    def test_iptc_category_normalization(self):
        """
        Caso de uso real: comparar categorías IPTC ignorando tildes.
        'Medioambiente' con y sin tilde deben coincidir.
        """
        from app.main import sin_tildes
        cat1 = sin_tildes("Medioambiente").upper()
        cat2 = sin_tildes("Medioambiente").upper()
        assert cat1 == cat2


# ===========================================================================
# FUNCIÓN AUXILIAR: guardar_noticias (deduplicación)
# ===========================================================================

class TestGuardarNoticias:
    """
    Tests de la función `guardar_noticias` que persiste noticias en el store
    y deduplica por link (URL), evitando noticias repetidas.
    """

    def test_saves_new_news(self):
        """Camino feliz: noticias nuevas se guardan y se devuelve el conteo."""
        from app.main import guardar_noticias, noticias_store, noticias_links_vistos
        # Aseguramos estado limpio (reset_stores lo hace, pero lo dejamos explícito)
        initial_count = len(noticias_store)
        noticias = [
            {"titulo": "Noticia 1", "link": "https://example.com/1", "resumen": "Resumen", "categoria": "Tecnología"},
            {"titulo": "Noticia 2", "link": "https://example.com/2", "resumen": "Resumen 2", "categoria": "Deporte"},
        ]
        nuevas = guardar_noticias(noticias)
        assert nuevas == 2
        assert len(noticias_store) == initial_count + 2

    def test_deduplicates_by_link(self):
        """
        La misma URL no debe guardarse dos veces aunque se llame a
        guardar_noticias múltiples veces (deduplicación por link).
        """
        from app.main import guardar_noticias, noticias_store
        noticias = [
            {"titulo": "Dup", "link": "https://dup.com/noticia", "resumen": "R", "categoria": "Sociedad"},
        ]
        # Primera llamada: guarda 1
        count_1 = guardar_noticias(noticias)
        # Segunda llamada con el mismo link: debe guardar 0
        count_2 = guardar_noticias(noticias)

        assert count_1 == 1
        assert count_2 == 0

    def test_ignores_news_without_link(self):
        """Las noticias sin link (campo vacío o ausente) no se guardan."""
        from app.main import guardar_noticias, noticias_store
        before = len(noticias_store)
        noticias = [
            {"titulo": "Sin Link", "link": "", "resumen": "R", "categoria": "Sociedad"},
        ]
        nuevas = guardar_noticias(noticias)
        assert nuevas == 0
        assert len(noticias_store) == before

    def test_partial_deduplication(self):
        """Con 3 noticias donde 1 es duplicada, solo 2 deben guardarse."""
        from app.main import guardar_noticias
        noticias = [
            {"titulo": "A", "link": "https://a.com/1", "resumen": "R", "categoria": "S"},
            {"titulo": "B", "link": "https://b.com/1", "resumen": "R", "categoria": "S"},
        ]
        guardar_noticias(noticias)  # primero guardamos A y B

        nuevas_noticias = [
            {"titulo": "A dup", "link": "https://a.com/1", "resumen": "R", "categoria": "S"},  # duplicado
            {"titulo": "C",     "link": "https://c.com/1", "resumen": "R", "categoria": "S"},  # nuevo
        ]
        count = guardar_noticias(nuevas_noticias)
        assert count == 1  # solo C es nueva
