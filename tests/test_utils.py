"""Tests pour les utilitaires RGE."""

import csv
from pathlib import Path

import pytest

from rge_scraper.models import RGEEnterprise
from rge_scraper.utils import (
    export_to_csv,
    normalize_city_name,
    validate_postal_code,
    validate_siret,
)


class TestExportToCSV:
    """Tests pour export_to_csv()."""

    def test_export_creates_file(self, tmp_path: Path) -> None:
        """Test que l'export crée le fichier."""
        enterprise = RGEEnterprise(
            siret="12345678901234",
            nom="Test Enterprise",
            adresse="123 Rue Test",
            code_postal="75001",
            ville="PARIS",
        )

        output_file = tmp_path / "test.csv"
        export_to_csv([enterprise], output_file)

        assert output_file.exists()

    def test_export_utf8_bom(self, tmp_path: Path) -> None:
        """Test l'encodage UTF-8 avec BOM."""
        enterprise = RGEEnterprise(
            siret="12345678901234",
            nom="Entreprise Énergie",
            adresse="123 Rue de l'énergie",
            code_postal="75001",
            ville="PARIS",
        )

        output_file = tmp_path / "test.csv"
        export_to_csv([enterprise], output_file)

        # Lecture avec BOM
        content = output_file.read_bytes()
        assert content.startswith(b"\xef\xbb\xbf")  # UTF-8 BOM

    def test_export_semicolon_delimiter(self, tmp_path: Path) -> None:
        """Test le séparateur point-virgule."""
        enterprise = RGEEnterprise(
            siret="12345678901234",
            nom="Test",
            adresse="Test",
            code_postal="75001",
            ville="PARIS",
        )

        output_file = tmp_path / "test.csv"
        export_to_csv([enterprise], output_file)

        content = output_file.read_text(encoding="utf-8-sig")
        assert ";" in content

    def test_export_with_header(self, tmp_path: Path) -> None:
        """Test l'inclusion de l'en-tête."""
        enterprise = RGEEnterprise(
            siret="12345678901234",
            nom="Test",
            adresse="Test",
            code_postal="75001",
            ville="PARIS",
        )

        output_file = tmp_path / "test.csv"
        export_to_csv([enterprise], output_file, include_header=True)

        content = output_file.read_text(encoding="utf-8-sig")
        assert "siret" in content.split("\n")[0]

    def test_export_without_header(self, tmp_path: Path) -> None:
        """Test sans en-tête."""
        enterprise = RGEEnterprise(
            siret="12345678901234",
            nom="Test",
            adresse="Test",
            code_postal="75001",
            ville="PARIS",
        )

        output_file = tmp_path / "test.csv"
        export_to_csv([enterprise], output_file, include_header=False)

        content = output_file.read_text(encoding="utf-8-sig")
        first_line = content.split("\n")[0]
        assert "12345678901234" in first_line  # Données, pas en-tête

    def test_export_creates_parent_directory(self, tmp_path: Path) -> None:
        """Test la création du répertoire parent."""
        enterprise = RGEEnterprise(
            siret="12345678901234",
            nom="Test",
            adresse="Test",
            code_postal="75001",
            ville="PARIS",
        )

        output_file = tmp_path / "subdir" / "nested" / "test.csv"
        export_to_csv([enterprise], output_file)

        assert output_file.exists()

    def test_export_multiple_enterprises(self, tmp_path: Path) -> None:
        """Test l'export de plusieurs entreprises."""
        enterprises = [
            RGEEnterprise(
                siret="12345678901234",
                nom="Enterprise 1",
                adresse="Test 1",
                code_postal="75001",
                ville="PARIS",
            ),
            RGEEnterprise(
                siret="98765432109876",
                nom="Enterprise 2",
                adresse="Test 2",
                code_postal="13001",
                ville="MARSEILLE",
            ),
        ]

        output_file = tmp_path / "test.csv"
        export_to_csv(enterprises, output_file)

        # Lire avec le module csv
        with open(output_file, encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f, delimiter=";")
            rows = list(reader)

        assert len(rows) == 2
        assert rows[0]["siret"] == "12345678901234"
        assert rows[1]["siret"] == "98765432109876"

    def test_export_domains_joined(self, tmp_path: Path) -> None:
        """Test que les domaines sont joints par point-virgule."""
        enterprise = RGEEnterprise(
            siret="12345678901234",
            nom="Test",
            adresse="Test",
            code_postal="75001",
            ville="PARIS",
            domaines_travaux=["Isolation", "Chauffage", "Ventilation"],
        )

        output_file = tmp_path / "test.csv"
        export_to_csv([enterprise], output_file)

        with open(output_file, encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f, delimiter=";")
            row = next(reader)

        assert row["domaines_travaux"] == "Isolation; Chauffage; Ventilation"


class TestNormalizeCityName:
    """Tests pour normalize_city_name()."""

    def test_to_uppercase(self) -> None:
        """Test la conversion en majuscules."""
        assert normalize_city_name("marseille") == "MARSEILLE"

    def test_mixed_case(self) -> None:
        """Test avec casse mixte."""
        assert normalize_city_name("Saint-Étienne") == "SAINT-ÉTIENNE"

    def test_strips_whitespace(self) -> None:
        """Test la suppression des espaces."""
        assert normalize_city_name("  Paris  ") == "PARIS"

    def test_accents_preserved(self) -> None:
        """Test que les accents sont préservés."""
        assert normalize_city_name("béziers") == "BÉZIERS"


class TestValidateSiret:
    """Tests pour validate_siret()."""

    def test_valid_siret(self) -> None:
        """Test un SIRET valide."""
        assert validate_siret("12345678901234") is True

    def test_too_short(self) -> None:
        """Test un SIRET trop court."""
        assert validate_siret("123456789") is False

    def test_too_long(self) -> None:
        """Test un SIRET trop long."""
        assert validate_siret("123456789012345") is False

    def test_with_letters(self) -> None:
        """Test un SIRET avec des lettres."""
        assert validate_siret("1234567890123A") is False

    def test_with_spaces(self) -> None:
        """Test un SIRET avec des espaces."""
        assert validate_siret("1234 5678 9012") is False


class TestValidatePostalCode:
    """Tests pour validate_postal_code()."""

    def test_full_postal_code(self) -> None:
        """Test un code postal complet."""
        assert validate_postal_code("75001") is True

    def test_department_prefix(self) -> None:
        """Test un préfixe de département."""
        assert validate_postal_code("13") is True
        assert validate_postal_code("974") is True  # DOM

    def test_too_short(self) -> None:
        """Test un code trop court."""
        assert validate_postal_code("1") is False

    def test_too_long(self) -> None:
        """Test un code trop long."""
        assert validate_postal_code("123456") is False

    def test_with_letters(self) -> None:
        """Test avec des lettres."""
        assert validate_postal_code("7500A") is False
