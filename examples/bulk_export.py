#!/usr/bin/env python3
"""
Exemple avancé: Export en masse des entreprises RGE.

Ce script montre comment récupérer un grand volume de données
en respectant le rate limiting de l'API.

Usage:
    python examples/bulk_export.py --department 13 --output exports/rge_13.csv
"""

import argparse
import logging
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from rge_scraper import RGEClient
from rge_scraper.utils import setup_logging


def main() -> None:
    """Point d'entrée principal."""
    parser = argparse.ArgumentParser(
        description="Export en masse des entreprises RGE par département"
    )
    parser.add_argument(
        "--department",
        "-d",
        type=str,
        required=True,
        help="Code département (ex: 13, 75, 974)",
    )
    parser.add_argument(
        "--output",
        "-o",
        type=str,
        default=None,
        help="Fichier de sortie CSV (défaut: rge_<dept>.csv)",
    )
    parser.add_argument(
        "--valid-only",
        action="store_true",
        default=True,
        help="Ne garder que les certifications valides (défaut: oui)",
    )
    parser.add_argument(
        "--include-expired",
        action="store_true",
        help="Inclure les certifications expirées",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Activer les logs de debug",
    )

    args = parser.parse_args()

    # Configuration du logging
    level = logging.DEBUG if args.debug else logging.INFO
    setup_logging(level)

    # Déterminer valid_only
    valid_only = not args.include_expired

    # Fichier de sortie
    output_file = args.output or f"rge_{args.department}.csv"

    print(f"\n🏠 Export RGE - Département {args.department}")
    print("=" * 50)

    start_time = time.time()

    with RGEClient() as client:
        print(f"📡 Récupération des données (valides uniquement: {valid_only})...")

        results = client.search(
            postal_code=args.department,
            valid_only=valid_only,
        )

        elapsed = time.time() - start_time
        print(f"✅ {len(results)} entreprises récupérées en {elapsed:.1f}s")

        if results:
            # Statistiques
            domaines_count: dict[str, int] = {}
            for enterprise in results:
                for domaine in enterprise.domaines_travaux:
                    domaines_count[domaine] = domaines_count.get(domaine, 0) + 1

            print(f"\n📊 Statistiques:")
            print(f"   - Entreprises uniques: {len(results)}")
            print(f"   - Total qualifications: {sum(domaines_count.values())}")
            print(f"   - Avg qualifications/entreprise: {sum(domaines_count.values()) / len(results):.1f}")

            print(f"\n   Top 5 domaines:")
            for domaine, count in sorted(
                domaines_count.items(), key=lambda x: -x[1]
            )[:5]:
                print(f"     - {domaine}: {count}")

            # Export
            print(f"\n💾 Export vers {output_file}...")
            client.export_to_csv(results, output_file)
            print(f"✅ Export terminé!")

            # Taille du fichier
            file_size = Path(output_file).stat().st_size
            print(f"   Taille: {file_size / 1024:.1f} KB")

        else:
            print("❌ Aucun résultat trouvé")


if __name__ == "__main__":
    main()
