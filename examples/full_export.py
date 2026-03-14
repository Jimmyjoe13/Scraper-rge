#!/usr/bin/env python3
"""
Script d'extraction complète de la base RGE.

Ce script extrait TOUTES les entreprises RGE de l'API ADEME
et les exporte vers différents formats.

Usage:
    # Export CSV (défaut)
    python examples/full_export.py

    # Export SQLite
    python examples/full_export.py --format sqlite --output data/rge.db

    # Export JSON Lines
    python examples/full_export.py --format jsonl --output data/rge.jsonl

    # Inclure les certifications expirées
    python examples/full_export.py --include-expired

    # Afficher les statistiques
    python examples/full_export.py --stats
"""

import argparse
import sys
import time
from datetime import datetime
from pathlib import Path

# Ajouter le répertoire parent au path
sys.path.insert(0, str(Path(__file__).parent.parent))

from rge_scraper import RGEClient
from rge_scraper.exporter import RGEExporter


def format_size(size_bytes: int) -> str:
    """Formate une taille en bytes vers KB/MB."""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    else:
        return f"{size_bytes / (1024 * 1024):.1f} MB"


def main() -> None:
    """Point d'entrée principal."""
    parser = argparse.ArgumentParser(
        description="Extraction complète de la base RGE ADEME",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemples:
  python full_export.py                     # Export CSV
  python full_export.py -f sqlite -o rge.db # Export SQLite
  python full_export.py --include-expired   # Avec certifications expirées
        """,
    )

    parser.add_argument(
        "--format", "-f",
        choices=["csv", "jsonl", "sqlite"],
        default="csv",
        help="Format de sortie (défaut: csv)",
    )
    parser.add_argument(
        "--output", "-o",
        type=str,
        default=None,
        help="Fichier de sortie (défaut: data/rge_complet.<ext>)",
    )
    parser.add_argument(
        "--include-expired",
        action="store_true",
        help="Inclure les certifications expirées",
    )
    parser.add_argument(
        "--no-aggregate",
        action="store_true",
        help="Ne pas agréger par SIRET (une ligne = une qualification)",
    )
    parser.add_argument(
        "--stats",
        action="store_true",
        help="Afficher les statistiques après export",
    )
    parser.add_argument(
        "--quiet", "-q",
        action="store_true",
        help="Mode silencieux (pas de barre de progression)",
    )

    args = parser.parse_args()

    # Déterminer le fichier de sortie
    if args.output:
        output_path = args.output
    else:
        ext_map = {"csv": "csv", "jsonl": "jsonl", "sqlite": "db"}
        ext = ext_map[args.format]
        timestamp = datetime.now().strftime("%Y%m%d_%H%M")
        output_path = f"data/rge_complet_{timestamp}.{ext}"

    print("\n" + "=" * 60)
    print("🏠 Extraction complète RGE - ADEME")
    print("=" * 60)

    # Afficher les paramètres
    print(f"\n📋 Configuration:")
    print(f"   Format: {args.format.upper()}")
    print(f"   Sortie: {output_path}")
    print(f"   Certifications expirées: {'Oui' if args.include_expired else 'Non'}")
    print(f"   Agrégation SIRET: {'Non' if args.no_aggregate else 'Oui'}")

    # Créer le client et récupérer le total
    client = RGEClient()

    print("\n📡 Connexion à l'API ADEME...")
    total = client.get_total_count(include_expired=args.include_expired)
    print(f"   Total disponible: {total:,} lignes")

    # Estimation du temps
    estimated_requests = (total // 10000) + 1
    estimated_time = estimated_requests * 3  # ~3s par requête en moyenne
    print(f"   Requêtes estimées: {estimated_requests}")
    print(f"   Temps estimé: ~{estimated_time // 60}min {estimated_time % 60}s")

    # Confirmation
    print("\n" + "-" * 60)
    input("Appuyez sur Entrée pour démarrer l'extraction...")
    print()

    # Extraction
    start_time = time.time()

    enterprises = client.scrape_all(
        include_expired=args.include_expired,
        show_progress=not args.quiet,
        aggregate=not args.no_aggregate,
    )

    extraction_time = time.time() - start_time

    print(f"\n✅ Extraction terminée en {extraction_time:.1f}s")
    print(f"   Entreprises récupérées: {len(enterprises):,}")

    # Export
    print(f"\n💾 Export vers {output_path}...")
    export_start = time.time()

    exporter = RGEExporter()

    if args.format == "csv":
        count = exporter.to_csv(enterprises, output_path)
    elif args.format == "jsonl":
        count = exporter.to_jsonl(enterprises, output_path)
    elif args.format == "sqlite":
        count = exporter.to_sqlite(enterprises, output_path)
    else:
        raise ValueError(f"Format inconnu: {args.format}")

    export_time = time.time() - export_start

    # Taille du fichier
    file_size = Path(output_path).stat().st_size

    print(f"✅ Export terminé en {export_time:.1f}s")
    print(f"   Lignes exportées: {count:,}")
    print(f"   Taille fichier: {format_size(file_size)}")

    # Statistiques
    if args.stats:
        print("\n" + "-" * 60)
        print("📊 Statistiques:")

        if args.format == "sqlite":
            stats = exporter.get_sqlite_stats(output_path)
            print(f"   Entreprises: {stats['entreprises']:,}")
            print(f"   Qualifications: {stats['qualifications']:,}")
            print(f"   Domaines uniques: {stats['domaines_uniques']}")
            print(f"   Codes postaux: {stats['codes_postaux']:,}")
        else:
            # Stats générales
            domaines_count: dict[str, int] = {}
            codes_postaux: set[str] = set()

            for e in enterprises:
                codes_postaux.add(e.code_postal)
                for d in e.domaines_travaux:
                    domaines_count[d] = domaines_count.get(d, 0) + 1

            print(f"   Entreprises: {len(enterprises):,}")
            print(f"   Qualifications: {sum(domaines_count.values()):,}")
            print(f"   Domaines uniques: {len(domaines_count)}")
            print(f"   Codes postaux: {len(codes_postaux):,}")

            print("\n   Top 5 domaines:")
            for domaine, count in sorted(
                domaines_count.items(), key=lambda x: -x[1]
            )[:5]:
                print(f"     - {domaine}: {count:,}")

    # Résumé final
    total_time = time.time() - start_time
    print("\n" + "=" * 60)
    print(f"🎉 Terminé en {total_time:.1f}s total")
    print(f"   Fichier: {output_path}")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
