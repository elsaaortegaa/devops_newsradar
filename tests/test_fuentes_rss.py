"""
test_fuentes_rss.py – Tests unitarios: Gestión de Fuentes RSS
==============================================================
Cubre el Objetivo 4 del enunciado (Gestión de Fuentes de Información RSS):
  - Creación de fuentes de información con auto-creación de canal RSS asociado.
  - Eliminación de fuentes con borrado en cascada de sus canales RSS.
  - CRUD de canales RSS dentro de una fuente.
  - Validación de URLs (HttpUrl de Pydantic).
  - Validación de que el canal RSS referencia una categoría existente.
  - Tests del motor RSS: `obtener_sinonimos_ia` y `_fallback_sinonimos_local`
    con mocks de red para aislamiento total.
"""

from unittest.mock import MagicMock, patch

import pytest


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

# URL que NO esté en FUENTES_DEFAULT del seed para evitar 409 por duplicado
SOURCE_PAYLOAD = {
    "name": "Fuente Test Unitario",
    "url": "https://www.newsradar-unit-test-source.com/rss",
}


def _get_first_category_id(client, admin_headers):
    """Devuelve el ID de la primera categoría IPTC del seed."""
    return client.get("/api/v1/categories", headers=admin_headers).json()[0]["id"]


# ===========================================================================
# FUENTES DE INFORMACIÓN – CRUD
# ===========================================================================

class TestInformationSources:
    """Tests de los endpoints /api/v1/information-sources."""

    def test_list_sources_from_seed(self, client, admin_headers):
        """El seed debe haber creado fuentes por defecto (FUENTES_DEFAULT)."""
        resp = client.get("/api/v1/information-sources", headers=admin_headers)
        assert resp.status_code == 200
        sources = resp.json()
        assert len(sources) > 0  # El seed carga fuentes de FUENTES_DEFAULT

    def test_create_source_ok(self, client, admin_headers):
        """Camino feliz: crear una nueva fuente de información devuelve 201."""
        resp = client.post(
            "/api/v1/information-sources",
            json=SOURCE_PAYLOAD,
            headers=admin_headers,
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["name"] == "Fuente Test Unitario"
        assert "newsradar-unit-test-source" in data["url"]

    def test_create_source_auto_creates_rss_channel(self, client, admin_headers):
        """
        Al crear una fuente, debe generarse automáticamente un canal RSS asociado.
        Esto es parte del flujo integrado descrito en el Objetivo 4.
        """
        from app.main import rss_channels_store

        initial_channels = len(rss_channels_store)
        source_resp = client.post(
            "/api/v1/information-sources",
            json=SOURCE_PAYLOAD,
            headers=admin_headers,
        )
        source_id = source_resp.json()["id"]

        # Debe haber exactamente un canal RSS más
        assert len(rss_channels_store) == initial_channels + 1

        # Y ese canal debe estar asociado a la fuente recién creada
        associated_channel = next(
            (ch for ch in rss_channels_store.values() if ch.information_source_id == source_id),
            None,
        )
        assert associated_channel is not None, "Debe haberse creado un canal RSS automáticamente"

    def test_create_source_invalid_url_returns_422(self, client, admin_headers):
        """Error: URL malformada devuelve 422 (validación HttpUrl de Pydantic)."""
        resp = client.post(
            "/api/v1/information-sources",
            json={"name": "Fuente Inválida", "url": "esto-no-es-una-url"},
            headers=admin_headers,
        )
        assert resp.status_code == 422

    def test_create_source_empty_name_returns_422(self, client, admin_headers):
        """Error: nombre vacío no supera la validación min_length=1."""
        resp = client.post(
            "/api/v1/information-sources",
            json={"name": "", "url": "https://example.com/rss"},
            headers=admin_headers,
        )
        assert resp.status_code == 422

    def test_get_source_ok(self, client, admin_headers):
        """Camino feliz: obtener una fuente existente por ID."""
        source_id = client.post(
            "/api/v1/information-sources",
            json=SOURCE_PAYLOAD,
            headers=admin_headers,
        ).json()["id"]

        resp = client.get(f"/api/v1/information-sources/{source_id}", headers=admin_headers)
        assert resp.status_code == 200
        assert resp.json()["id"] == source_id

    def test_get_nonexistent_source_returns_404(self, client, admin_headers):
        """Error: fuente inexistente devuelve 404."""
        resp = client.get("/api/v1/information-sources/99999", headers=admin_headers)
        assert resp.status_code == 404

    def test_update_source_ok(self, client, admin_headers):
        """Camino feliz: actualizar el nombre de una fuente."""
        source_id = client.post(
            "/api/v1/information-sources",
            json=SOURCE_PAYLOAD,
            headers=admin_headers,
        ).json()["id"]

        resp = client.put(
            f"/api/v1/information-sources/{source_id}",
            json={"name": "El País Actualizado"},
            headers=admin_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["name"] == "El País Actualizado"

    def test_delete_source_cascades_rss_channels(self, client, admin_headers):
        """
        Al eliminar una fuente de información, sus canales RSS deben
        eliminarse en cascada (comportamiento definido en el Objetivo 4).
        """
        from app.main import rss_channels_store

        source_id = client.post(
            "/api/v1/information-sources",
            json=SOURCE_PAYLOAD,
            headers=admin_headers,
        ).json()["id"]

        # Verificamos que hay al menos un canal RSS para esta fuente
        channels_before = [
            ch for ch in rss_channels_store.values()
            if ch.information_source_id == source_id
        ]
        assert len(channels_before) >= 1

        # Eliminamos la fuente
        del_resp = client.delete(
            f"/api/v1/information-sources/{source_id}",
            headers=admin_headers,
        )
        assert del_resp.status_code == 204

        # Los canales RSS de esa fuente también deben haber desaparecido
        channels_after = [
            ch for ch in rss_channels_store.values()
            if ch.information_source_id == source_id
        ]
        assert len(channels_after) == 0

    def test_delete_nonexistent_source_returns_404(self, client, admin_headers):
        """Error: borrar fuente inexistente devuelve 404."""
        resp = client.delete("/api/v1/information-sources/99999", headers=admin_headers)
        assert resp.status_code == 404


# ===========================================================================
# CANALES RSS – CRUD
# ===========================================================================

class TestRSSChannels:
    """Tests de los endpoints /api/v1/information-sources/{source_id}/rss-channels."""

    def _create_source(self, client, admin_headers):
        """Helper: crea una fuente y devuelve su ID."""
        return client.post(
            "/api/v1/information-sources",
            json=SOURCE_PAYLOAD,
            headers=admin_headers,
        ).json()["id"]

    def test_list_channels_for_source(self, client, admin_headers):
        """Camino feliz: listar los canales RSS de una fuente."""
        source_id = self._create_source(client, admin_headers)
        resp = client.get(
            f"/api/v1/information-sources/{source_id}/rss-channels",
            headers=admin_headers,
        )
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    def test_create_rss_channel_ok(self, client, admin_headers):
        """Camino feliz: crear un canal RSS con categoría válida."""
        source_id = self._create_source(client, admin_headers)
        cat_id = _get_first_category_id(client, admin_headers)

        resp = client.post(
            f"/api/v1/information-sources/{source_id}/rss-channels",
            json={"url": "https://example.com/rss2", "category_id": cat_id},
            headers=admin_headers,
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["information_source_id"] == source_id
        assert data["category_id"] == cat_id

    def test_create_rss_channel_invalid_category_returns_404(self, client, admin_headers):
        """
        Error: crear un canal RSS con un category_id que no existe devuelve 404.
        Las categorías deben pertenecer al catálogo IPTC registrado.
        """
        source_id = self._create_source(client, admin_headers)
        resp = client.post(
            f"/api/v1/information-sources/{source_id}/rss-channels",
            json={"url": "https://example.com/rss3", "category_id": 99999},
            headers=admin_headers,
        )
        assert resp.status_code == 404

    def test_create_rss_channel_invalid_url_returns_422(self, client, admin_headers):
        """Error: URL del canal RSS malformada devuelve 422."""
        source_id = self._create_source(client, admin_headers)
        cat_id = _get_first_category_id(client, admin_headers)
        resp = client.post(
            f"/api/v1/information-sources/{source_id}/rss-channels",
            json={"url": "no-es-url", "category_id": cat_id},
            headers=admin_headers,
        )
        assert resp.status_code == 422

    def test_get_rss_channel_ok(self, client, admin_headers):
        """Camino feliz: obtener un canal RSS específico."""
        source_id = self._create_source(client, admin_headers)
        cat_id = _get_first_category_id(client, admin_headers)
        channel_id = client.post(
            f"/api/v1/information-sources/{source_id}/rss-channels",
            json={"url": "https://example.com/rss4", "category_id": cat_id},
            headers=admin_headers,
        ).json()["id"]

        resp = client.get(
            f"/api/v1/information-sources/{source_id}/rss-channels/{channel_id}",
            headers=admin_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["id"] == channel_id

    def test_get_channel_from_different_source_returns_404(self, client, admin_headers):
        """
        Error: acceder a un canal RSS con un source_id incorrecto (el canal no
        pertenece a esa fuente) devuelve 404.
        """
        source_id = self._create_source(client, admin_headers)
        cat_id = _get_first_category_id(client, admin_headers)
        channel_id = client.post(
            f"/api/v1/information-sources/{source_id}/rss-channels",
            json={"url": "https://example.com/rss5", "category_id": cat_id},
            headers=admin_headers,
        ).json()["id"]

        # Creamos otra fuente y usamos su ID para intentar acceder al canal
        source2_id = client.post(
            "/api/v1/information-sources",
            json={"name": "Otra Fuente", "url": "https://otra.com/rss"},
            headers=admin_headers,
        ).json()["id"]

        resp = client.get(
            f"/api/v1/information-sources/{source2_id}/rss-channels/{channel_id}",
            headers=admin_headers,
        )
        assert resp.status_code == 404

    def test_update_rss_channel_category_ok(self, client, admin_headers):
        """Camino feliz: cambiar la categoría de un canal RSS."""
        source_id = self._create_source(client, admin_headers)
        categories = client.get("/api/v1/categories", headers=admin_headers).json()
        cat_id_1 = categories[0]["id"]
        cat_id_2 = categories[1]["id"]

        channel_id = client.post(
            f"/api/v1/information-sources/{source_id}/rss-channels",
            json={"url": "https://example.com/rss6", "category_id": cat_id_1},
            headers=admin_headers,
        ).json()["id"]

        resp = client.put(
            f"/api/v1/information-sources/{source_id}/rss-channels/{channel_id}",
            json={"category_id": cat_id_2},
            headers=admin_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["category_id"] == cat_id_2

    def test_delete_rss_channel_ok(self, client, admin_headers):
        """Camino feliz: eliminar un canal RSS devuelve 204."""
        source_id = self._create_source(client, admin_headers)
        cat_id = _get_first_category_id(client, admin_headers)
        channel_id = client.post(
            f"/api/v1/information-sources/{source_id}/rss-channels",
            json={"url": "https://example.com/rss7", "category_id": cat_id},
            headers=admin_headers,
        ).json()["id"]

        resp = client.delete(
            f"/api/v1/information-sources/{source_id}/rss-channels/{channel_id}",
            headers=admin_headers,
        )
        assert resp.status_code == 204

        # Verificamos que ya no existe
        get_resp = client.get(
            f"/api/v1/information-sources/{source_id}/rss-channels/{channel_id}",
            headers=admin_headers,
        )
        assert get_resp.status_code == 404


# ===========================================================================
# MOTOR RSS – Generación de sinónimos (mock de red)
# ===========================================================================

class TestSinonimosEndpoint:
    """
    Tests del endpoint POST /api/v1/sinonimos.
    Se mockea la llamada a la API de Anthropic para evitar dependencia de red.
    """

    @patch("app.main.requests.post")
    def test_sinonimos_with_anthropic_api_ok(self, mock_post, client, admin_headers):
        """
        Camino feliz: cuando Anthropic responde correctamente, se devuelven
        los sinónimos generados por IA (respuesta mockeada).
        """
        import os
        # Simulamos que ANTHROPIC_API_KEY está configurada
        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": "sk-ant-test-key-1234567890"}):
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "content": [
                    {
                        "type": "text",
                        "text": '{"sinonimos": ["IA","ML","GPT","LLM","deep learning","red neuronal","algoritmo","modelo"]}',
                    }
                ]
            }
            mock_post.return_value = mock_response

            resp = client.post(
                "/api/v1/sinonimos",
                json={"keyword": "inteligencia artificial", "category": "Ciencia y tecnología"},
                headers=admin_headers,
            )
            assert resp.status_code == 200
            data = resp.json()
            assert "sinonimos" in data
            assert len(data["sinonimos"]) <= 8

    def test_sinonimos_fallback_when_no_api_key(self, client, admin_headers):
        """
        Cuando no hay ANTHROPIC_API_KEY, el endpoint usa el fallback local
        y devuelve sinónimos sin errores.
        """
        import os
        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": ""}):
            resp = client.post(
                "/api/v1/sinonimos",
                json={"keyword": "fútbol"},
                headers=admin_headers,
            )
            assert resp.status_code == 200
            data = resp.json()
            assert "sinonimos" in data
            assert isinstance(data["sinonimos"], list)

    def test_sinonimos_empty_keyword_returns_422(self, client, admin_headers):
        """Error: keyword vacía no pasa la validación Pydantic (min_length=1)."""
        resp = client.post(
            "/api/v1/sinonimos",
            json={"keyword": ""},
            headers=admin_headers,
        )
        assert resp.status_code == 422

    def test_sinonimos_requires_authentication(self, client):
        """Error: sin token Bearer devuelve 401."""
        resp = client.post(
            "/api/v1/sinonimos",
            json={"keyword": "tecnología"},
        )
        assert resp.status_code == 401

    @patch("app.main.requests.post")
    def test_sinonimos_fallback_when_anthropic_fails(self, mock_post, client, admin_headers):
        """
        Cuando Anthropic devuelve un error de red, el endpoint debe usar el
        fallback local en lugar de propagar el error (comportamiento resiliente).
        """
        import os
        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": "sk-ant-test-key-1234567890"}):
            mock_post.side_effect = Exception("Connection error")

            resp = client.post(
                "/api/v1/sinonimos",
                json={"keyword": "política"},
                headers=admin_headers,
            )
            # El endpoint debe seguir respondiendo 200, usando el fallback
            assert resp.status_code == 200
            assert "sinonimos" in resp.json()
