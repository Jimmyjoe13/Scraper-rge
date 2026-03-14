"""Modèles de données pour les entreprises RGE."""

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any


@dataclass
class RGEEnterprise:
    """Représente une entreprise certifiée RGE.

    Cette dataclass contient toutes les informations d'une entreprise
    telles que retournées par l'API ADEME, avec les domaines de travaux
    agrégés (une entreprise peut avoir plusieurs certifications).

    Attributes:
        siret: Numéro SIRET de l'entreprise (14 chiffres).
        nom: Raison sociale de l'entreprise.
        adresse: Adresse postale complète.
        code_postal: Code postal (5 chiffres).
        ville: Nom de la commune (en majuscules dans l'API).
        domaines_travaux: Liste des domaines de travaux certifiés.
        organisme_certificateur: Nom de l'organisme certificateur.
        date_debut_validite: Date de début de la certification (ISO 8601).
        date_fin_validite: Date de fin de la certification (ISO 8601).
        telephone: Numéro de téléphone (optionnel).
        email: Adresse email (optionnel).
        site_internet: URL du site web (optionnel).
        travaille_particuliers: Indique si l'entreprise travaille avec les particuliers.
        latitude: Latitude GPS (optionnel).
        longitude: Longitude GPS (optionnel).

    Example:
        >>> enterprise = RGEEnterprise(
        ...     siret="12345678901234",
        ...     nom="Mon Entreprise",
        ...     adresse="123 Rue Exemple",
        ...     code_postal="75001",
        ...     ville="PARIS",
        ...     domaines_travaux=["Isolation des combles perdus"],
        ...     organisme_certificateur="qualibat",
        ...     date_debut_validite="2024-01-01",
        ...     date_fin_validite="2027-01-01"
        ... )
        >>> enterprise.is_valid()
        True
    """

    siret: str
    nom: str
    adresse: str
    code_postal: str
    ville: str
    domaines_travaux: list[str] = field(default_factory=list)
    organisme_certificateur: str = ""
    date_debut_validite: str = ""
    date_fin_validite: str = ""
    telephone: str | None = None
    email: str | None = None
    site_internet: str | None = None
    travaille_particuliers: bool = False
    latitude: float | None = None
    longitude: float | None = None

    def is_valid(self) -> bool:
        """Vérifie si la certification de l'entreprise est encore valide.

        Compare la date de fin de validité avec la date du jour.

        Returns:
            True si la certification est encore valide, False sinon.

        Raises:
            ValueError: Si le format de date est invalide.
        """
        if not self.date_fin_validite:
            return False

        try:
            end_date = datetime.strptime(self.date_fin_validite, "%Y-%m-%d").date()
            return end_date >= date.today()
        except ValueError as e:
            raise ValueError(
                f"Format de date invalide: {self.date_fin_validite}"
            ) from e

    @classmethod
    def from_api_response(cls, data: dict[str, Any]) -> "RGEEnterprise":
        """Crée une instance RGEEnterprise depuis une réponse API.

        Cette méthode transforme les données brutes de l'API en une instance
        du modèle, en gérant les champs manquants et les conversions de type.

        Args:
            data: Dictionnaire contenant les données d'une ligne API.

        Returns:
            Une nouvelle instance de RGEEnterprise.

        Example:
            >>> api_data = {
            ...     "siret": "12345678901234",
            ...     "nom_entreprise": "Mon Entreprise",
            ...     "adresse": "123 Rue",
            ...     "code_postal": "75001",
            ...     "commune": "PARIS",
            ...     "domaine": "Isolation",
            ...     "organisme": "qualibat",
            ...     "lien_date_debut": "2024-01-01",
            ...     "lien_date_fin": "2027-01-01"
            ... }
            >>> enterprise = RGEEnterprise.from_api_response(api_data)
        """
        # Gestion du domaine: peut être une string ou déjà une liste
        domaine = data.get("domaine", "")
        if isinstance(domaine, str) and domaine:
            domaines = [domaine]
        elif isinstance(domaine, list):
            domaines = domaine
        else:
            domaines = []

        return cls(
            siret=data.get("siret", ""),
            nom=data.get("nom_entreprise", "") or "",
            adresse=data.get("adresse", "") or "",
            code_postal=data.get("code_postal", "") or "",
            ville=data.get("commune", "") or "",
            domaines_travaux=domaines,
            organisme_certificateur=data.get("organisme", "") or "",
            date_debut_validite=data.get("lien_date_debut", "") or "",
            date_fin_validite=data.get("lien_date_fin", "") or "",
            telephone=data.get("telephone") or None,
            email=data.get("email") or None,
            site_internet=data.get("site_internet") or None,
            travaille_particuliers=bool(data.get("particulier", False)),
            latitude=data.get("latitude"),
            longitude=data.get("longitude"),
        )

    def to_dict(self) -> dict[str, Any]:
        """Convertit l'entreprise en dictionnaire.

        Utile pour l'export vers CSV ou JSON. Les domaines de travaux
        sont joints par un point-virgule.

        Returns:
            Dictionnaire avec toutes les propriétés de l'entreprise.
        """
        return {
            "siret": self.siret,
            "nom": self.nom,
            "adresse": self.adresse,
            "code_postal": self.code_postal,
            "ville": self.ville,
            "domaines_travaux": "; ".join(self.domaines_travaux),
            "organisme_certificateur": self.organisme_certificateur,
            "date_debut_validite": self.date_debut_validite,
            "date_fin_validite": self.date_fin_validite,
            "telephone": self.telephone or "",
            "email": self.email or "",
            "site_internet": self.site_internet or "",
            "travaille_particuliers": self.travaille_particuliers,
            "latitude": self.latitude or "",
            "longitude": self.longitude or "",
        }
