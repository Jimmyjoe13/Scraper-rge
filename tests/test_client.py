"""Tests pour le client RGE."""

import json
import time
from pathlib import Path
from unittest.mock import patch
from urllib.parse import unquote

import pytest
import responses
from responses import matchers

from rge_scraper.client import RGEClient
from rge_scraper.exceptions import (
    APITimeoutError,
    EndpointNotFoundError,
    RateLimitError,
    RGEAPIError,
)


# Chemin vers les fixtures
FIXTURES_DIR = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> dict | list:
    """Charge une fixture JSON."""
    with open(FIXTURES_DIR / name, encoding="utf-8") as f:
        return json.load(f)  # type: ignore[no-any-return]


class TestRGEClientSearch:
    """Tests pour la méthode search()."""

    @responses.activate
    def test_search_basic(self) -> None:
        """Test une recherche simple sans filtre."""
        fixture = load_fixture("sample_response.json")

        responses.add(
            responses.GET,
            f"{RGEClient.BASE_URL}/lines",
            json=fixture,
            status=200,
        )

        client = RGEClient()
        results = client.search()

        assert len(results) == 2  # 3 lignes agrégées en 2 entreprises
        assert results[0].siret == "12345678901234"
        assert len(results[0].domaines_travaux) == 2  # 2 domaines agrégés

    @responses.activate
    def test_search_by_postal_code(self) -> None:
        """Test une recherche par code postal."""
        fixture = load_fixture("sample_response.json")

        responses.add(
            responses.GET,
            f"{RGEClient.BASE_URL}/lines",
            json=fixture,
            status=200,
            match=[
                matchers.query_param_matcher(
                    {"size": "10000", "qs": 'code_postal:"13120" AND lien_date_fin:>=2026-01-18'},
                    strict_match=False,
                )
            ],
        )

        with patch("rge_scraper.client.date") as mock_date:
            mock_date.today.return_value.isoformat.return_value = "2026-01-18"

            client = RGEClient()
            results = client.search(postal_code="13120")

            assert len(results) >= 1

    @responses.activate
    def test_search_by_department_prefix(self) -> None:
        """Test une recherche par préfixe de département."""
        fixture = load_fixture("sample_response.json")

        responses.add(
            responses.GET,
            f"{RGEClient.BASE_URL}/lines",
            json=fixture,
            status=200,
        )

        client = RGEClient()
        results = client.search(postal_code="13", valid_only=False)

        # Vérifie que la requête a été faite
        assert len(responses.calls) == 1
        url = unquote(responses.calls[0].request.url)
        assert 'code_postal:13*' in url

    @responses.activate
    def test_search_by_city(self) -> None:
        """Test une recherche par ville."""
        fixture = load_fixture("sample_response.json")

        responses.add(
            responses.GET,
            f"{RGEClient.BASE_URL}/lines",
            json=fixture,
            status=200,
        )

        client = RGEClient()
        results = client.search(city="Gardanne", valid_only=False)

        # Vérifie que la ville est en majuscules
        assert len(responses.calls) == 1
        url = unquote(responses.calls[0].request.url)
        assert 'commune:"GARDANNE"' in url

    @responses.activate
    def test_search_by_work_domain(self) -> None:
        """Test une recherche par domaine de travaux."""
        fixture = load_fixture("sample_response.json")

        responses.add(
            responses.GET,
            f"{RGEClient.BASE_URL}/lines",
            json=fixture,
            status=200,
        )

        client = RGEClient()
        results = client.search(
            work_domain="Isolation des combles perdus",
            valid_only=False,
        )

        assert len(responses.calls) == 1
        url = unquote(responses.calls[0].request.url)
        assert "domaine:" in url

    @responses.activate
    def test_search_by_siret(self) -> None:
        """Test une recherche par SIRET."""
        fixture = load_fixture("sample_response.json")

        responses.add(
            responses.GET,
            f"{RGEClient.BASE_URL}/lines",
            json=fixture,
            status=200,
        )

        client = RGEClient()
        results = client.search(siret="12345678901234", valid_only=False)

        assert len(responses.calls) == 1
        url = unquote(responses.calls[0].request.url)
        assert 'siret:"12345678901234"' in url

    @responses.activate
    def test_search_with_max_results(self) -> None:
        """Test la limite de résultats."""
        fixture = load_fixture("sample_response.json")

        responses.add(
            responses.GET,
            f"{RGEClient.BASE_URL}/lines",
            json=fixture,
            status=200,
        )

        client = RGEClient()
        results = client.search(max_results=1, valid_only=False)

        # Devrait limiter à 1 ligne avant agrégation
        assert len(results) <= 1

    @responses.activate
    def test_search_empty_results(self) -> None:
        """Test une recherche sans résultats."""
        fixture = load_fixture("empty_response.json")

        responses.add(
            responses.GET,
            f"{RGEClient.BASE_URL}/lines",
            json=fixture,
            status=200,
        )

        client = RGEClient()
        results = client.search(postal_code="99999", valid_only=False)

        assert results == []

    @responses.activate
    def test_search_aggregates_domains_by_siret(self) -> None:
        """Test que les domaines sont agrégés par SIRET."""
        fixture = load_fixture("sample_response.json")

        responses.add(
            responses.GET,
            f"{RGEClient.BASE_URL}/lines",
            json=fixture,
            status=200,
        )

        client = RGEClient()
        results = client.search(valid_only=False)

        # L'entreprise 12345678901234 a 2 lignes → 2 domaines
        enterprise = next(e for e in results if e.siret == "12345678901234")
        assert len(enterprise.domaines_travaux) == 2
        assert "Isolation des combles perdus" in enterprise.domaines_travaux
        assert "Isolation des murs par l'extérieur" in enterprise.domaines_travaux


class TestRGEClientGetWorkDomains:
    """Tests pour la méthode get_work_domains()."""

    @responses.activate
    def test_get_work_domains(self) -> None:
        """Test la récupération des domaines."""
        fixture = load_fixture("domains_response.json")

        responses.add(
            responses.GET,
            f"{RGEClient.BASE_URL}/values/domaine",
            json=fixture,
            status=200,
        )

        client = RGEClient()
        domains = client.get_work_domains()

        assert len(domains) == 15
        assert "Architecte" in domains
        assert "Isolation des combles perdus" in domains

    @responses.activate
    def test_get_work_domains_sorted(self) -> None:
        """Test que les domaines sont triés."""
        fixture = ["Zoning", "Architecte", "Isolation"]

        responses.add(
            responses.GET,
            f"{RGEClient.BASE_URL}/values/domaine",
            json=fixture,
            status=200,
        )

        client = RGEClient()
        domains = client.get_work_domains()

        assert domains == ["Architecte", "Isolation", "Zoning"]


class TestRGEClientErrorHandling:
    """Tests pour la gestion des erreurs."""

    @responses.activate
    def test_rate_limit_error(self) -> None:
        """Test l'erreur 429 (rate limit)."""
        responses.add(
            responses.GET,
            f"{RGEClient.BASE_URL}/lines",
            json={"error": "Too many requests"},
            status=429,
        )

        client = RGEClient()

        with pytest.raises(RateLimitError) as exc_info:
            client.search()

        assert exc_info.value.status_code == 429

    @responses.activate
    def test_endpoint_not_found_error(self) -> None:
        """Test l'erreur 404."""
        responses.add(
            responses.GET,
            f"{RGEClient.BASE_URL}/lines",
            json={"error": "Not found"},
            status=404,
        )

        client = RGEClient()

        with pytest.raises(EndpointNotFoundError) as exc_info:
            client.search()

        assert exc_info.value.status_code == 404

    @responses.activate
    def test_timeout_error(self) -> None:
        """Test l'erreur de timeout."""
        from requests.exceptions import Timeout

        responses.add(
            responses.GET,
            f"{RGEClient.BASE_URL}/lines",
            body=Timeout("Connection timed out"),
        )

        client = RGEClient(timeout=5, max_retries=1)

        with pytest.raises(APITimeoutError) as exc_info:
            client.search()

        assert exc_info.value.timeout_seconds == 5

    @responses.activate
    def test_retry_on_server_error(self) -> None:
        """Test le retry sur erreur 500."""
        # Première tentative: erreur 500
        responses.add(
            responses.GET,
            f"{RGEClient.BASE_URL}/lines",
            json={"error": "Internal server error"},
            status=500,
        )
        # Deuxième tentative: succès
        responses.add(
            responses.GET,
            f"{RGEClient.BASE_URL}/lines",
            json={"total": 0, "results": []},
            status=200,
        )

        client = RGEClient(max_retries=2)
        results = client.search()

        assert len(responses.calls) == 2
        assert results == []

    @responses.activate
    def test_max_retries_exceeded(self) -> None:
        """Test quand toutes les tentatives échouent."""
        # Toutes les tentatives échouent
        for _ in range(3):
            responses.add(
                responses.GET,
                f"{RGEClient.BASE_URL}/lines",
                json={"error": "Internal server error"},
                status=500,
            )

        client = RGEClient(max_retries=3)

        with pytest.raises(RGEAPIError, match="Échec après 3 tentatives"):
            client.search()

    @responses.activate
    def test_client_error_no_retry(self) -> None:
        """Test que les erreurs 4xx (sauf 429) ne sont pas retryées."""
        responses.add(
            responses.GET,
            f"{RGEClient.BASE_URL}/lines",
            json={"error": "Bad request"},
            status=400,
        )

        client = RGEClient(max_retries=3)

        with pytest.raises(RGEAPIError) as exc_info:
            client.search()

        # Une seule tentative
        assert len(responses.calls) == 1
        assert exc_info.value.status_code == 400


class TestRGEClientRateLimiting:
    """Tests pour le rate limiting."""

    @responses.activate
    def test_rate_limiting_delay(self) -> None:
        """Test que le rate limiting ajoute un délai."""
        fixture = load_fixture("sample_response.json")

        responses.add(
            responses.GET,
            f"{RGEClient.BASE_URL}/lines",
            json=fixture,
            status=200,
        )
        responses.add(
            responses.GET,
            f"{RGEClient.BASE_URL}/lines",
            json=fixture,
            status=200,
        )

        client = RGEClient()

        # Première requête
        start = time.time()
        client.search(valid_only=False)

        # Deuxième requête immédiate
        client.search(valid_only=False)
        elapsed = time.time() - start

        # Au moins 100ms de délai
        assert elapsed >= 0.1


class TestRGEClientContextManager:
    """Tests pour le context manager."""

    @responses.activate
    def test_context_manager(self) -> None:
        """Test l'utilisation comme context manager."""
        fixture = load_fixture("sample_response.json")

        responses.add(
            responses.GET,
            f"{RGEClient.BASE_URL}/lines",
            json=fixture,
            status=200,
        )

        with RGEClient() as client:
            results = client.search(valid_only=False)
            assert len(results) >= 1


class TestRGEClientExportCSV:
    """Tests pour l'export CSV."""

    @responses.activate
    def test_export_to_csv(self, tmp_path: Path) -> None:
        """Test l'export vers CSV."""
        fixture = load_fixture("sample_response.json")

        responses.add(
            responses.GET,
            f"{RGEClient.BASE_URL}/lines",
            json=fixture,
            status=200,
        )

        client = RGEClient()
        results = client.search(valid_only=False)

        output_file = tmp_path / "output.csv"
        client.export_to_csv(results, str(output_file))

        assert output_file.exists()

        # Vérifier le contenu
        content = output_file.read_text(encoding="utf-8-sig")
        assert "siret" in content
        assert "12345678901234" in content

    @responses.activate
    def test_export_to_csv_creates_directory(self, tmp_path: Path) -> None:
        """Test que l'export crée le répertoire parent."""
        fixture = load_fixture("sample_response.json")

        responses.add(
            responses.GET,
            f"{RGEClient.BASE_URL}/lines",
            json=fixture,
            status=200,
        )

        client = RGEClient()
        results = client.search(valid_only=False)

        output_file = tmp_path / "subdir" / "output.csv"
        client.export_to_csv(results, str(output_file))

        assert output_file.exists()


class TestRGEClientQueryBuilder:
    """Tests pour la construction des requêtes."""

    def test_build_query_empty(self) -> None:
        """Test la construction sans filtres (sauf valid_only)."""
        client = RGEClient()
        query = client._build_query(valid_only=False)
        assert query == ""

    def test_build_query_postal_code_full(self) -> None:
        """Test avec un code postal complet."""
        client = RGEClient()
        query = client._build_query(postal_code="13120", valid_only=False)
        assert query == 'code_postal:"13120"'

    def test_build_query_postal_code_prefix(self) -> None:
        """Test avec un préfixe de département."""
        client = RGEClient()
        query = client._build_query(postal_code="13", valid_only=False)
        assert query == 'code_postal:13*'

    def test_build_query_city_uppercase(self) -> None:
        """Test que la ville est convertie en majuscules."""
        client = RGEClient()
        query = client._build_query(city="Marseille", valid_only=False)
        assert query == 'commune:"MARSEILLE"'

    def test_build_query_combined(self) -> None:
        """Test avec plusieurs filtres combinés."""
        client = RGEClient()
        query = client._build_query(
            postal_code="13120",
            city="Gardanne",
            work_domain="Isolation",
            valid_only=False,
        )

        assert 'code_postal:"13120"' in query
        assert 'commune:"GARDANNE"' in query
        assert 'domaine:"Isolation"' in query
        assert " AND " in query
