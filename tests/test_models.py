"""Tests pour le modèle RGEEnterprise."""

from datetime import date, timedelta

import pytest

from rge_scraper.models import RGEEnterprise


class TestRGEEnterprise:
    """Tests unitaires pour RGEEnterprise."""

    def test_create_enterprise_with_required_fields(self) -> None:
        """Test la création avec les champs obligatoires."""
        enterprise = RGEEnterprise(
            siret="12345678901234",
            nom="Test Enterprise",
            adresse="123 Rue Test",
            code_postal="75001",
            ville="PARIS",
        )

        assert enterprise.siret == "12345678901234"
        assert enterprise.nom == "Test Enterprise"
        assert enterprise.adresse == "123 Rue Test"
        assert enterprise.code_postal == "75001"
        assert enterprise.ville == "PARIS"
        assert enterprise.domaines_travaux == []
        assert enterprise.telephone is None
        assert enterprise.email is None

    def test_create_enterprise_with_all_fields(self) -> None:
        """Test la création avec tous les champs."""
        enterprise = RGEEnterprise(
            siret="12345678901234",
            nom="Test Enterprise",
            adresse="123 Rue Test",
            code_postal="75001",
            ville="PARIS",
            domaines_travaux=["Isolation", "Chauffage"],
            organisme_certificateur="qualibat",
            date_debut_validite="2024-01-01",
            date_fin_validite="2027-01-01",
            telephone="01 23 45 67 89",
            email="contact@test.fr",
            site_internet="https://test.fr",
            travaille_particuliers=True,
            latitude=48.8566,
            longitude=2.3522,
        )

        assert enterprise.domaines_travaux == ["Isolation", "Chauffage"]
        assert enterprise.organisme_certificateur == "qualibat"
        assert enterprise.telephone == "01 23 45 67 89"
        assert enterprise.travaille_particuliers is True
        assert enterprise.latitude == 48.8566

    def test_is_valid_with_future_date(self) -> None:
        """Test is_valid() avec une date future."""
        future_date = (date.today() + timedelta(days=365)).isoformat()
        enterprise = RGEEnterprise(
            siret="12345678901234",
            nom="Test",
            adresse="Test",
            code_postal="75001",
            ville="PARIS",
            date_fin_validite=future_date,
        )

        assert enterprise.is_valid() is True

    def test_is_valid_with_past_date(self) -> None:
        """Test is_valid() avec une date passée."""
        past_date = (date.today() - timedelta(days=1)).isoformat()
        enterprise = RGEEnterprise(
            siret="12345678901234",
            nom="Test",
            adresse="Test",
            code_postal="75001",
            ville="PARIS",
            date_fin_validite=past_date,
        )

        assert enterprise.is_valid() is False

    def test_is_valid_with_today_date(self) -> None:
        """Test is_valid() avec la date du jour."""
        today = date.today().isoformat()
        enterprise = RGEEnterprise(
            siret="12345678901234",
            nom="Test",
            adresse="Test",
            code_postal="75001",
            ville="PARIS",
            date_fin_validite=today,
        )

        assert enterprise.is_valid() is True

    def test_is_valid_with_empty_date(self) -> None:
        """Test is_valid() sans date de fin."""
        enterprise = RGEEnterprise(
            siret="12345678901234",
            nom="Test",
            adresse="Test",
            code_postal="75001",
            ville="PARIS",
            date_fin_validite="",
        )

        assert enterprise.is_valid() is False

    def test_is_valid_with_invalid_date_format(self) -> None:
        """Test is_valid() avec un format de date invalide."""
        enterprise = RGEEnterprise(
            siret="12345678901234",
            nom="Test",
            adresse="Test",
            code_postal="75001",
            ville="PARIS",
            date_fin_validite="01/01/2027",  # Format invalide
        )

        with pytest.raises(ValueError, match="Format de date invalide"):
            enterprise.is_valid()

    def test_from_api_response(self) -> None:
        """Test la création depuis une réponse API."""
        api_data = {
            "siret": "12345678901234",
            "nom_entreprise": "API Enterprise",
            "adresse": "456 Avenue API",
            "code_postal": "13001",
            "commune": "MARSEILLE",
            "domaine": "Isolation des combles perdus",
            "organisme": "qualibat",
            "lien_date_debut": "2024-01-15",
            "lien_date_fin": "2027-01-15",
            "telephone": "04 91 00 00 00",
            "email": "api@test.fr",
            "site_internet": "https://api.test.fr",
            "particulier": True,
            "latitude": 43.2965,
            "longitude": 5.3698,
        }

        enterprise = RGEEnterprise.from_api_response(api_data)

        assert enterprise.siret == "12345678901234"
        assert enterprise.nom == "API Enterprise"
        assert enterprise.ville == "MARSEILLE"
        assert enterprise.domaines_travaux == ["Isolation des combles perdus"]
        assert enterprise.organisme_certificateur == "qualibat"
        assert enterprise.date_fin_validite == "2027-01-15"
        assert enterprise.travaille_particuliers is True

    def test_from_api_response_with_null_fields(self) -> None:
        """Test la création depuis une réponse API avec des champs null."""
        api_data = {
            "siret": "12345678901234",
            "nom_entreprise": None,
            "adresse": None,
            "code_postal": "75001",
            "commune": "PARIS",
            "domaine": None,
            "organisme": None,
            "lien_date_debut": None,
            "lien_date_fin": None,
            "telephone": None,
            "email": None,
            "site_internet": None,
            "particulier": False,
        }

        enterprise = RGEEnterprise.from_api_response(api_data)

        assert enterprise.siret == "12345678901234"
        assert enterprise.nom == ""
        assert enterprise.adresse == ""
        assert enterprise.domaines_travaux == []
        assert enterprise.telephone is None

    def test_from_api_response_with_domain_list(self) -> None:
        """Test la création avec une liste de domaines pré-agrégée."""
        api_data = {
            "siret": "12345678901234",
            "nom_entreprise": "Test",
            "adresse": "Test",
            "code_postal": "75001",
            "commune": "PARIS",
            "domaine": ["Isolation", "Chauffage"],
            "organisme": "qualibat",
            "lien_date_debut": "2024-01-01",
            "lien_date_fin": "2027-01-01",
        }

        enterprise = RGEEnterprise.from_api_response(api_data)

        assert enterprise.domaines_travaux == ["Isolation", "Chauffage"]

    def test_to_dict(self) -> None:
        """Test la conversion en dictionnaire."""
        enterprise = RGEEnterprise(
            siret="12345678901234",
            nom="Test Enterprise",
            adresse="123 Rue Test",
            code_postal="75001",
            ville="PARIS",
            domaines_travaux=["Isolation", "Chauffage"],
            organisme_certificateur="qualibat",
            date_debut_validite="2024-01-01",
            date_fin_validite="2027-01-01",
            telephone="01 23 45 67 89",
            email="contact@test.fr",
            travaille_particuliers=True,
        )

        result = enterprise.to_dict()

        assert result["siret"] == "12345678901234"
        assert result["nom"] == "Test Enterprise"
        assert result["domaines_travaux"] == "Isolation; Chauffage"
        assert result["travaille_particuliers"] is True
        assert result["site_internet"] == ""  # None converti en ""

    def test_to_dict_with_empty_domains(self) -> None:
        """Test to_dict() avec liste de domaines vide."""
        enterprise = RGEEnterprise(
            siret="12345678901234",
            nom="Test",
            adresse="Test",
            code_postal="75001",
            ville="PARIS",
            domaines_travaux=[],
        )

        result = enterprise.to_dict()

        assert result["domaines_travaux"] == ""
