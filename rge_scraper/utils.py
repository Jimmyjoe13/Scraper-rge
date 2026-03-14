"""Fonctions utilitaires pour le client RGE."""

import csv
import logging
import sys
from pathlib import Path
from typing import TextIO

from .models import RGEEnterprise


def setup_logging(
    level: int = logging.INFO,
    format_string: str | None = None,
    stream: TextIO | None = None,
) -> logging.Logger:
    """Configure le logging pour le module rge_scraper.

    Configure un logger avec un format standardisé incluant timestamp,
    niveau et message. Utile pour le débogage des requêtes API.

    Args:
        level: Niveau de logging (logging.DEBUG, logging.INFO, etc.).
        format_string: Format personnalisé pour les messages. Par défaut:
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        stream: Stream de sortie (par défaut sys.stderr).

    Returns:
        Le logger configuré pour le module rge_scraper.

    Example:
        >>> logger = setup_logging(logging.DEBUG)
        >>> logger.debug("Requête envoyée")
    """
    if format_string is None:
        format_string = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

    if stream is None:
        stream = sys.stderr

    logger = logging.getLogger("rge_scraper")
    logger.setLevel(level)

    # Évite les handlers dupliqués
    if not logger.handlers:
        handler = logging.StreamHandler(stream)
        handler.setLevel(level)
        formatter = logging.Formatter(format_string)
        handler.setFormatter(formatter)
        logger.addHandler(handler)

    return logger


def export_to_csv(
    enterprises: list[RGEEnterprise],
    filename: str | Path,
    delimiter: str = ";",
    include_header: bool = True,
) -> None:
    """Exporte une liste d'entreprises RGE vers un fichier CSV.

    Le fichier est encodé en UTF-8 avec BOM pour assurer la compatibilité
    avec Microsoft Excel. Le séparateur par défaut est le point-virgule,
    également pour la compatibilité Excel dans les locales françaises.

    Args:
        enterprises: Liste des entreprises à exporter.
        filename: Chemin du fichier de destination.
        delimiter: Séparateur de colonnes (par défaut ";").
        include_header: Si True, inclut une ligne d'en-tête.

    Raises:
        IOError: Si l'écriture du fichier échoue.

    Example:
        >>> enterprises = [...]  # Liste d'entreprises
        >>> export_to_csv(enterprises, "output.csv")
    """
    filepath = Path(filename)

    # Créer le répertoire parent si nécessaire
    filepath.parent.mkdir(parents=True, exist_ok=True)

    # En-têtes des colonnes
    fieldnames = [
        "siret",
        "nom",
        "adresse",
        "code_postal",
        "ville",
        "domaines_travaux",
        "organisme_certificateur",
        "date_debut_validite",
        "date_fin_validite",
        "telephone",
        "email",
        "site_internet",
        "travaille_particuliers",
        "latitude",
        "longitude",
    ]

    # Écriture avec UTF-8 BOM pour Excel
    with open(filepath, "w", newline="", encoding="utf-8-sig") as csvfile:
        writer = csv.DictWriter(
            csvfile,
            fieldnames=fieldnames,
            delimiter=delimiter,
            quoting=csv.QUOTE_MINIMAL,
        )

        if include_header:
            writer.writeheader()

        for enterprise in enterprises:
            writer.writerow(enterprise.to_dict())


def normalize_city_name(city: str) -> str:
    """Normalise un nom de ville pour la recherche API.

    L'API ADEME stocke les noms de villes en majuscules.
    Cette fonction convertit le nom en majuscules et supprime
    les espaces superflus.

    Args:
        city: Nom de la ville à normaliser.

    Returns:
        Nom de ville normalisé en majuscules.

    Example:
        >>> normalize_city_name("Saint-Étienne")
        "SAINT-ÉTIENNE"
    """
    return city.strip().upper()


def validate_siret(siret: str) -> bool:
    """Valide un numéro SIRET.

    Un SIRET valide contient exactement 14 chiffres.
    Cette fonction ne vérifie pas la validité algorithmique (Luhn).

    Args:
        siret: Numéro SIRET à valider.

    Returns:
        True si le format est valide, False sinon.

    Example:
        >>> validate_siret("12345678901234")
        True
        >>> validate_siret("1234")
        False
    """
    return len(siret) == 14 and siret.isdigit()


def validate_postal_code(code: str) -> bool:
    """Valide un code postal français.

    Un code postal valide contient 5 chiffres ou est un préfixe
    de département (2-3 chiffres).

    Args:
        code: Code postal à valider.

    Returns:
        True si le format est valide, False sinon.

    Example:
        >>> validate_postal_code("75001")
        True
        >>> validate_postal_code("13")
        True
    """
    return 2 <= len(code) <= 5 and code.isdigit()
