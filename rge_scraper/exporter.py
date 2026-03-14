"""Module d'export multi-format pour les données RGE."""

import csv
import json
import sqlite3
from pathlib import Path
from typing import Iterable

from .models import RGEEnterprise


class RGEExporter:
    """Exporteur de données RGE vers différents formats.

    Supporte l'export vers:
    - CSV (UTF-8 BOM, compatible Excel)
    - JSON Lines (streaming, une ligne par entreprise)
    - SQLite (base de données relationnelle)

    Example:
        >>> exporter = RGEExporter()
        >>> exporter.to_csv(enterprises, "output.csv")
        >>> exporter.to_sqlite(enterprises, "data.db")
    """

    @staticmethod
    def to_csv(
        enterprises: list[RGEEnterprise],
        path: str | Path,
        delimiter: str = ";",
    ) -> int:
        """Exporte vers CSV (UTF-8 BOM pour Excel).

        Args:
            enterprises: Liste des entreprises à exporter.
            path: Chemin du fichier de sortie.
            delimiter: Séparateur de colonnes.

        Returns:
            Nombre de lignes exportées.
        """
        filepath = Path(path)
        filepath.parent.mkdir(parents=True, exist_ok=True)

        fieldnames = [
            "siret", "nom", "adresse", "code_postal", "ville",
            "domaines_travaux", "organisme_certificateur",
            "date_debut_validite", "date_fin_validite",
            "telephone", "email", "site_internet",
            "travaille_particuliers", "latitude", "longitude",
        ]

        with open(filepath, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, delimiter=delimiter)
            writer.writeheader()
            for enterprise in enterprises:
                writer.writerow(enterprise.to_dict())

        return len(enterprises)

    @staticmethod
    def to_jsonl(
        enterprises: Iterable[RGEEnterprise],
        path: str | Path,
    ) -> int:
        """Exporte vers JSON Lines (une ligne JSON par entreprise).

        Format idéal pour le streaming et le traitement big data.

        Args:
            enterprises: Itérable d'entreprises à exporter.
            path: Chemin du fichier de sortie.

        Returns:
            Nombre de lignes exportées.
        """
        filepath = Path(path)
        filepath.parent.mkdir(parents=True, exist_ok=True)

        count = 0
        with open(filepath, "w", encoding="utf-8") as f:
            for enterprise in enterprises:
                json.dump(enterprise.to_dict(), f, ensure_ascii=False)
                f.write("\n")
                count += 1

        return count

    @staticmethod
    def to_sqlite(
        enterprises: list[RGEEnterprise],
        db_path: str | Path,
        table_name: str = "entreprises",
    ) -> int:
        """Exporte vers une base SQLite.

        Crée deux tables:
        - entreprises: données principales (une ligne par SIRET)
        - qualifications: domaines de travaux (plusieurs par entreprise)

        Args:
            enterprises: Liste des entreprises à exporter.
            db_path: Chemin de la base de données.
            table_name: Nom de la table principale.

        Returns:
            Nombre d'entreprises exportées.
        """
        filepath = Path(db_path)
        filepath.parent.mkdir(parents=True, exist_ok=True)

        conn = sqlite3.connect(filepath)
        cursor = conn.cursor()

        # Création des tables
        cursor.execute(f"""
            CREATE TABLE IF NOT EXISTS {table_name} (
                siret TEXT PRIMARY KEY,
                nom TEXT,
                adresse TEXT,
                code_postal TEXT,
                ville TEXT,
                telephone TEXT,
                email TEXT,
                site_internet TEXT,
                travaille_particuliers INTEGER,
                latitude REAL,
                longitude REAL,
                organisme_certificateur TEXT,
                date_debut_validite TEXT,
                date_fin_validite TEXT
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS qualifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                siret TEXT,
                domaine TEXT,
                FOREIGN KEY (siret) REFERENCES entreprises(siret)
            )
        """)

        # Index pour les recherches
        cursor.execute(f"CREATE INDEX IF NOT EXISTS idx_code_postal ON {table_name}(code_postal)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_domaine ON qualifications(domaine)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_siret_qual ON qualifications(siret)")

        # Insertion des données
        for enterprise in enterprises:
            cursor.execute(f"""
                INSERT OR REPLACE INTO {table_name} 
                (siret, nom, adresse, code_postal, ville, telephone, email, 
                 site_internet, travaille_particuliers, latitude, longitude,
                 organisme_certificateur, date_debut_validite, date_fin_validite)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                enterprise.siret,
                enterprise.nom,
                enterprise.adresse,
                enterprise.code_postal,
                enterprise.ville,
                enterprise.telephone,
                enterprise.email,
                enterprise.site_internet,
                1 if enterprise.travaille_particuliers else 0,
                enterprise.latitude,
                enterprise.longitude,
                enterprise.organisme_certificateur,
                enterprise.date_debut_validite,
                enterprise.date_fin_validite,
            ))

            # Insertion des qualifications
            cursor.execute("DELETE FROM qualifications WHERE siret = ?", (enterprise.siret,))
            for domaine in enterprise.domaines_travaux:
                cursor.execute(
                    "INSERT INTO qualifications (siret, domaine) VALUES (?, ?)",
                    (enterprise.siret, domaine)
                )

        conn.commit()
        conn.close()

        return len(enterprises)

    @staticmethod
    def get_sqlite_stats(db_path: str | Path) -> dict[str, int]:
        """Retourne des statistiques sur une base SQLite exportée.

        Args:
            db_path: Chemin de la base de données.

        Returns:
            Dictionnaire avec les comptages.
        """
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        stats = {}

        cursor.execute("SELECT COUNT(*) FROM entreprises")
        stats["entreprises"] = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM qualifications")
        stats["qualifications"] = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(DISTINCT domaine) FROM qualifications")
        stats["domaines_uniques"] = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(DISTINCT code_postal) FROM entreprises")
        stats["codes_postaux"] = cursor.fetchone()[0]

        conn.close()
        return stats
