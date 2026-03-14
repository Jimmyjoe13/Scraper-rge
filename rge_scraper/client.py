"""Client pour l'API ADEME des entreprises RGE."""

import logging
import time
from datetime import date
from typing import Any

import requests
from requests.exceptions import HTTPError, Timeout

from .exceptions import (
    APITimeoutError,
    EndpointNotFoundError,
    RateLimitError,
    RGEAPIError,
)
from .models import RGEEnterprise
from .utils import export_to_csv as utils_export_to_csv
from .utils import normalize_city_name


class RGEClient:
    """Client pour interroger l'API ADEME des entreprises RGE.

    Ce client permet de rechercher des entreprises certifiées RGE
    (Reconnu Garant de l'Environnement) via l'API officielle de l'ADEME.

    Le client implémente:
    - Rate limiting (10 requêtes/seconde max)
    - Retry automatique avec backoff exponentiel
    - Pagination automatique pour les grands volumes
    - Agrégation des domaines par SIRET

    Attributes:
        BASE_URL: URL de base de l'API ADEME.
        MAX_SIZE: Nombre maximum de résultats par requête (10000).
        RATE_LIMIT_DELAY: Délai minimum entre requêtes (100ms).
        DEFAULT_TIMEOUT: Timeout par défaut des requêtes (30s).
        MAX_RETRIES: Nombre maximum de tentatives en cas d'erreur.

    Example:
        >>> client = RGEClient()
        >>> results = client.search(postal_code="13120", valid_only=True)
        >>> print(f"Trouvé {len(results)} entreprises")
        >>> client.export_to_csv(results, "output.csv")
    """

    BASE_URL = "https://data.ademe.fr/data-fair/api/v1/datasets/liste-des-entreprises-rge-2"
    MAX_SIZE = 10000
    RATE_LIMIT_DELAY = 0.1  # 100ms = 10 req/s
    DEFAULT_TIMEOUT = 30
    MAX_RETRIES = 3
    BACKOFF_FACTOR = 2

    def __init__(
        self,
        timeout: int | None = None,
        max_retries: int | None = None,
        logger: logging.Logger | None = None,
    ) -> None:
        """Initialise le client RGE.

        Args:
            timeout: Timeout des requêtes en secondes (défaut: 30).
            max_retries: Nombre de tentatives max (défaut: 3).
            logger: Logger personnalisé (optionnel).
        """
        self.timeout = timeout or self.DEFAULT_TIMEOUT
        self.max_retries = max_retries or self.MAX_RETRIES
        self.logger = logger or logging.getLogger("rge_scraper")
        self._last_request_time: float = 0.0
        self._session = requests.Session()

    def search(
        self,
        postal_code: str | None = None,
        city: str | None = None,
        work_domain: str | None = None,
        siret: str | None = None,
        valid_only: bool = True,
        max_results: int | None = None,
    ) -> list[RGEEnterprise]:
        """Recherche des entreprises RGE avec filtres.

        Cette méthode effectue une recherche paginée et agrège les résultats
        par SIRET (une entreprise peut avoir plusieurs certifications).

        Args:
            postal_code: Code postal ou préfixe département (ex: "13" ou "13120").
            city: Nom de la ville (sera converti en majuscules).
            work_domain: Domaine de travaux (ex: "Isolation des combles perdus").
            siret: Numéro SIRET exact (14 chiffres).
            valid_only: Si True, filtre sur les certifications encore valides.
            max_results: Limite le nombre de résultats retournés.

        Returns:
            Liste d'entreprises RGE correspondant aux critères.

        Raises:
            RateLimitError: Si le rate limit est dépassé.
            EndpointNotFoundError: Si l'endpoint est introuvable.
            APITimeoutError: Si la requête timeout.
            RGEAPIError: Pour toute autre erreur API.

        Example:
            >>> client = RGEClient()
            >>> # Recherche par code postal
            >>> results = client.search(postal_code="13120")
            >>> # Recherche par département et domaine
            >>> results = client.search(
            ...     postal_code="13",
            ...     work_domain="Isolation des combles perdus"
            ... )
        """
        self.logger.debug(
            f"Recherche: postal_code={postal_code}, city={city}, "
            f"work_domain={work_domain}, siret={siret}, valid_only={valid_only}"
        )

        # Construction des filtres
        query_filter = self._build_query(
            postal_code=postal_code,
            city=city,
            work_domain=work_domain,
            siret=siret,
            valid_only=valid_only,
        )

        # Récupération des données avec pagination
        all_rows: list[dict[str, Any]] = []
        after_cursor: str | None = None
        total: int | None = None

        while True:
            params: dict[str, Any] = {"size": self.MAX_SIZE}

            if query_filter:
                params["qs"] = query_filter

            if after_cursor:
                params["after"] = after_cursor

            response = self._make_request(f"{self.BASE_URL}/lines", params)
            results = response.get("results", [])
            total = response.get("total", 0)

            self.logger.debug(f"Page reçue: {len(results)} lignes, total={total}")

            all_rows.extend(results)

            # Vérifier si on a atteint max_results
            if max_results and len(all_rows) >= max_results:
                all_rows = all_rows[:max_results]
                break

            # Vérifier s'il y a une page suivante
            next_url = response.get("next")
            if not next_url or len(results) < self.MAX_SIZE:
                break

            # Extraire le curseur 'after' de l'URL next
            after_cursor = self._extract_after_cursor(next_url)
            if not after_cursor:
                break

        self.logger.info(f"Total récupéré: {len(all_rows)} lignes")

        # Agrégation par SIRET
        enterprises = self._aggregate_by_siret(all_rows)
        self.logger.info(f"Entreprises uniques: {len(enterprises)}")

        return enterprises

    def scrape_all(
        self,
        include_expired: bool = False,
        show_progress: bool = True,
        aggregate: bool = True,
    ) -> list[RGEEnterprise]:
        """Extrait TOUTES les entreprises RGE de l'API.

        Cette méthode récupère l'intégralité de la base de données RGE
        avec pagination automatique et barre de progression.

        Args:
            include_expired: Si True, inclut les certifications expirées.
            show_progress: Si True, affiche une barre de progression.
            aggregate: Si True, agrège les domaines par SIRET.

        Returns:
            Liste complète des entreprises RGE.

        Example:
            >>> client = RGEClient()
            >>> all_data = client.scrape_all()
            >>> print(f"Total: {len(all_data)} entreprises")
        """
        try:
            from tqdm import tqdm
            has_tqdm = True
        except ImportError:
            has_tqdm = False
            show_progress = False

        self.logger.info("Démarrage de l'extraction complète...")

        # Première requête pour obtenir le total
        params: dict[str, Any] = {"size": self.MAX_SIZE}

        if not include_expired:
            today = date.today().isoformat()
            params["qs"] = f"lien_date_fin:>={today}"

        response = self._make_request(f"{self.BASE_URL}/lines", params)
        total = response.get("total", 0)
        results = response.get("results", [])

        self.logger.info(f"Total à récupérer: {total} lignes")

        all_rows: list[dict[str, Any]] = list(results)

        # Configuration de la barre de progression
        if show_progress and has_tqdm:
            pbar = tqdm(
                total=total,
                initial=len(all_rows),
                desc="Extraction RGE",
                unit=" lignes",
            )
        else:
            pbar = None

        # Pagination
        while True:
            next_url = response.get("next")
            if not next_url or len(results) < self.MAX_SIZE:
                break

            after_cursor = self._extract_after_cursor(next_url)
            if not after_cursor:
                break

            params["after"] = after_cursor
            response = self._make_request(f"{self.BASE_URL}/lines", params)
            results = response.get("results", [])

            all_rows.extend(results)

            if pbar:
                pbar.update(len(results))

            self.logger.debug(f"Récupéré: {len(all_rows)}/{total} lignes")

        if pbar:
            pbar.close()

        self.logger.info(f"Extraction terminée: {len(all_rows)} lignes")

        # Agrégation par SIRET
        if aggregate:
            enterprises = self._aggregate_by_siret(all_rows)
            self.logger.info(f"Entreprises uniques: {len(enterprises)}")
        else:
            # Retourner sans agrégation (une ligne = une qualification)
            enterprises = [RGEEnterprise.from_api_response(row) for row in all_rows]

        return enterprises

    def get_total_count(self, include_expired: bool = False) -> int:
        """Retourne le nombre total d'entrées dans l'API.

        Args:
            include_expired: Si True, compte aussi les certifications expirées.

        Returns:
            Nombre total de lignes dans l'API.
        """
        params: dict[str, Any] = {"size": 1}

        if not include_expired:
            today = date.today().isoformat()
            params["qs"] = f"lien_date_fin:>={today}"

        response = self._make_request(f"{self.BASE_URL}/lines", params)
        return response.get("total", 0)

    def get_work_domains(self) -> list[str]:
        """Récupère la liste des domaines de travaux disponibles.

        Cette méthode interroge l'endpoint /values/domaine de l'API
        pour obtenir toutes les valeurs distinctes du champ domaine.

        Returns:
            Liste triée des domaines de travaux.

        Raises:
            RGEAPIError: En cas d'erreur API.

        Example:
            >>> client = RGEClient()
            >>> domains = client.get_work_domains()
            >>> print(domains)
            ['Architecte', 'Audit énergétique Logement collectif', ...]
        """
        self.logger.debug("Récupération des domaines de travaux")

        response = self._make_request(
            f"{self.BASE_URL}/values/domaine",
            {"size": 100},
        )

        # La réponse est directement une liste
        if isinstance(response, list):
            domains = sorted(response)
        else:
            domains = sorted(response.get("results", []))

        self.logger.info(f"Domaines trouvés: {len(domains)}")
        return domains

    def export_to_csv(
        self,
        enterprises: list[RGEEnterprise],
        filename: str,
    ) -> None:
        """Exporte une liste d'entreprises vers un fichier CSV.

        Le fichier est encodé en UTF-8 avec BOM pour la compatibilité Excel.
        Le séparateur utilisé est le point-virgule.

        Args:
            enterprises: Liste des entreprises à exporter.
            filename: Chemin du fichier de destination.

        Example:
            >>> client = RGEClient()
            >>> results = client.search(postal_code="13120")
            >>> client.export_to_csv(results, "rge_13120.csv")
        """
        utils_export_to_csv(enterprises, filename)
        self.logger.info(f"Export terminé: {len(enterprises)} entreprises → {filename}")

    def _build_query(
        self,
        postal_code: str | None = None,
        city: str | None = None,
        work_domain: str | None = None,
        siret: str | None = None,
        valid_only: bool = True,
    ) -> str:
        """Construit la query string pour les filtres API.

        L'API utilise une syntaxe de requête spécifique:
        - Valeur exacte: field:"value"
        - Préfixe: field:"prefix*"
        - Comparaison date: field:>=2024-01-01

        Args:
            postal_code: Code postal ou préfixe.
            city: Nom de la ville.
            work_domain: Domaine de travaux.
            siret: Numéro SIRET.
            valid_only: Filtrer sur les certifications valides.

        Returns:
            Query string formatée pour l'API.
        """
        filters: list[str] = []

        if siret:
            filters.append(f'siret:"{siret}"')

        if postal_code:
            # Si c'est un département (2-3 chiffres), utiliser le préfixe
            # Note: l'API n'accepte pas les guillemets autour du wildcard
            if len(postal_code) < 5:
                filters.append(f"code_postal:{postal_code}*")
            else:
                filters.append(f'code_postal:"{postal_code}"')

        if city:
            normalized_city = normalize_city_name(city)
            filters.append(f'commune:"{normalized_city}"')

        if work_domain:
            filters.append(f'domaine:"{work_domain}"')

        if valid_only:
            today = date.today().isoformat()
            filters.append(f"lien_date_fin:>={today}")

        query = " AND ".join(filters)
        self.logger.debug(f"Query construite: {query}")
        return query

    def _make_request(
        self,
        url: str,
        params: dict[str, Any],
    ) -> dict[str, Any] | list[Any]:
        """Effectue une requête HTTP avec rate limiting et retry.

        Cette méthode implémente:
        - Rate limiting (100ms entre requêtes)
        - Retry avec backoff exponentiel (1s, 2s, 4s)
        - Gestion des erreurs HTTP

        Args:
            url: URL complète de l'endpoint.
            params: Paramètres de la requête.

        Returns:
            Réponse JSON parsée (dict ou list).

        Raises:
            RateLimitError: Si HTTP 429.
            EndpointNotFoundError: Si HTTP 404.
            APITimeoutError: Si timeout.
            RGEAPIError: Pour les autres erreurs.
        """
        # Rate limiting
        self._apply_rate_limit()

        last_exception: Exception | None = None

        for attempt in range(self.max_retries):
            try:
                self.logger.debug(
                    f"Requête (tentative {attempt + 1}): {url} params={params}"
                )

                self._last_request_time = time.time()
                response = self._session.get(
                    url,
                    params=params,
                    timeout=self.timeout,
                )

                response.raise_for_status()
                return response.json()  # type: ignore[no-any-return]

            except Timeout as e:
                last_exception = e
                self.logger.warning(f"Timeout (tentative {attempt + 1})")

            except HTTPError as e:
                status_code = e.response.status_code if e.response is not None else 0

                if status_code == 429:
                    self.logger.error("Rate limit atteint (429)")
                    raise RateLimitError() from e

                if status_code == 404:
                    self.logger.error(f"Endpoint introuvable: {url}")
                    raise EndpointNotFoundError(f"Endpoint introuvable: {url}") from e

                # Retry pour les erreurs 5xx
                if status_code >= 500:
                    last_exception = e
                    self.logger.warning(
                        f"Erreur serveur {status_code} (tentative {attempt + 1})"
                    )
                else:
                    # Erreur client (4xx), ne pas retry
                    raise RGEAPIError(str(e), status_code) from e

            except requests.RequestException as e:
                last_exception = e
                self.logger.warning(f"Erreur réseau (tentative {attempt + 1}): {e}")

            # Backoff exponentiel avant retry
            if attempt < self.max_retries - 1:
                delay = self.BACKOFF_FACTOR**attempt
                self.logger.debug(f"Attente {delay}s avant retry")
                time.sleep(delay)

        # Toutes les tentatives ont échoué
        if isinstance(last_exception, Timeout):
            raise APITimeoutError(self.timeout) from last_exception

        raise RGEAPIError(f"Échec après {self.max_retries} tentatives") from last_exception

    def _apply_rate_limit(self) -> None:
        """Applique le rate limiting entre les requêtes.

        Attend le temps nécessaire pour respecter la limite de 10 req/s.
        """
        if self._last_request_time > 0:
            elapsed = time.time() - self._last_request_time
            if elapsed < self.RATE_LIMIT_DELAY:
                sleep_time = self.RATE_LIMIT_DELAY - elapsed
                self.logger.debug(f"Rate limit: attente {sleep_time:.3f}s")
                time.sleep(sleep_time)

    def _extract_after_cursor(self, next_url: str) -> str | None:
        """Extrait le curseur 'after' d'une URL de pagination.

        Args:
            next_url: URL complète de la page suivante.

        Returns:
            Valeur du paramètre 'after', ou None si absent.
        """
        from urllib.parse import parse_qs, urlparse

        parsed = urlparse(next_url)
        params = parse_qs(parsed.query)
        after_list = params.get("after", [])
        return after_list[0] if after_list else None

    def _aggregate_by_siret(
        self,
        rows: list[dict[str, Any]],
    ) -> list[RGEEnterprise]:
        """Agrège les lignes API par SIRET.

        Une entreprise peut avoir plusieurs certifications (donc plusieurs
        lignes dans l'API). Cette méthode regroupe les lignes par SIRET
        et combine les domaines de travaux.

        Args:
            rows: Liste des lignes brutes de l'API.

        Returns:
            Liste d'entreprises avec domaines agrégés.
        """
        # Dictionnaire pour regrouper par SIRET
        enterprises_dict: dict[str, dict[str, Any]] = {}

        for row in rows:
            siret = row.get("siret", "")
            if not siret:
                continue

            if siret in enterprises_dict:
                # Ajouter le domaine s'il n'est pas déjà présent
                domain = row.get("domaine", "")
                if domain and domain not in enterprises_dict[siret]["domains"]:
                    enterprises_dict[siret]["domains"].append(domain)

                # Garder la date de fin la plus tardive
                new_end = row.get("lien_date_fin", "")
                current_end = enterprises_dict[siret]["data"].get("lien_date_fin", "")
                if new_end > current_end:
                    enterprises_dict[siret]["data"]["lien_date_fin"] = new_end

            else:
                domain = row.get("domaine", "")
                enterprises_dict[siret] = {
                    "data": row.copy(),
                    "domains": [domain] if domain else [],
                }

        # Conversion en RGEEnterprise
        result: list[RGEEnterprise] = []
        for siret, info in enterprises_dict.items():
            data = info["data"]
            # Remplacer domaine par la liste agrégée
            data["domaine"] = info["domains"]
            enterprise = RGEEnterprise.from_api_response(data)
            result.append(enterprise)

        return result

    def close(self) -> None:
        """Ferme la session HTTP.

        À appeler quand le client n'est plus utilisé pour libérer
        les ressources réseau.
        """
        self._session.close()

    def __enter__(self) -> "RGEClient":
        """Support du context manager."""
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: Any,
    ) -> None:
        """Ferme la session à la sortie du context manager."""
        self.close()
