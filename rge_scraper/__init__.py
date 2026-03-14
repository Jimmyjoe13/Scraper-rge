"""
RGE Scraper - Client Python pour l'API ADEME des entreprises RGE.

Ce package permet d'interroger l'API officielle de l'ADEME qui expose
la liste des entreprises certifiées RGE (Reconnu Garant de l'Environnement).

Exemple d'utilisation:
    >>> from rge_scraper import RGEClient
    >>> client = RGEClient()
    >>> results = client.search(postal_code="13120", valid_only=True)
    >>> client.export_to_csv(results, "enterprises.csv")

Pour extraire toutes les données:
    >>> all_data = client.scrape_all()  # ~3 minutes
    >>> print(f"Total: {len(all_data)} entreprises")
"""

from .client import RGEClient
from .models import RGEEnterprise
from .exporter import RGEExporter
from .exceptions import (
    RGEAPIError,
    RateLimitError,
    EndpointNotFoundError,
    APITimeoutError,
)

__all__ = [
    "RGEClient",
    "RGEEnterprise",
    "RGEExporter",
    "RGEAPIError",
    "RateLimitError",
    "EndpointNotFoundError",
    "APITimeoutError",
]

__version__ = "1.1.0"
