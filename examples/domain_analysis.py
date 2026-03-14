#!/usr/bin/env python3
"""
Exemple: Comparaison des entreprises RGE par domaine.

Ce script analyse la répartition des entreprises RGE
par domaine de travaux pour un département donné.

Usage:
    python examples/domain_analysis.py
"""

import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from rge_scraper import RGEClient


def analyze_department(department: str) -> None:
    """Analyse les entreprises RGE d'un département."""
    print(f"\n📊 Analyse RGE - Département {department}")
    print("=" * 60)

    with RGEClient() as client:
        # Récupérer toutes les entreprises valides
        print("Récupération des données...")
        enterprises = client.search(postal_code=department, valid_only=True)

        if not enterprises:
            print("❌ Aucune entreprise trouvée")
            return

        print(f"✅ {len(enterprises)} entreprises analysées\n")

        # Analyse par domaine
        domain_stats: dict[str, list[str]] = defaultdict(list)
        for enterprise in enterprises:
            for domaine in enterprise.domaines_travaux:
                domain_stats[domaine].append(enterprise.siret)

        # Affichage trié par nombre d'entreprises
        print("Répartition par domaine de travaux:")
        print("-" * 60)

        sorted_domains = sorted(
            domain_stats.items(),
            key=lambda x: len(x[1]),
            reverse=True,
        )

        for domaine, sirets in sorted_domains:
            bar_length = int(len(sirets) / len(enterprises) * 30)
            bar = "█" * bar_length + "░" * (30 - bar_length)
            pct = len(sirets) / len(enterprises) * 100
            print(f"{domaine[:40]:40} [{bar}] {len(sirets):4} ({pct:5.1f}%)")

        # Analyse de la polyvalence
        print("\n" + "-" * 60)
        print("Analyse de la polyvalence:")

        qualifications_per_enterprise = [
            len(e.domaines_travaux) for e in enterprises
        ]
        avg_qualif = sum(qualifications_per_enterprise) / len(enterprises)

        print(f"  - Moyenne de qualifications par entreprise: {avg_qualif:.1f}")
        print(f"  - Maximum: {max(qualifications_per_enterprise)}")
        print(f"  - Minimum: {min(qualifications_per_enterprise)}")

        # Top 5 entreprises les plus polyvalentes
        print("\n  Top 5 entreprises les plus polyvalentes:")
        top_enterprises = sorted(
            enterprises,
            key=lambda e: len(e.domaines_travaux),
            reverse=True,
        )[:5]

        for i, e in enumerate(top_enterprises, 1):
            print(f"    {i}. {e.nom[:35]:35} ({len(e.domaines_travaux)} domaines)")


def main() -> None:
    """Point d'entrée principal."""
    # Analyser quelques départements
    departments = ["13", "75", "69"]

    for dept in departments:
        try:
            analyze_department(dept)
        except Exception as e:
            print(f"❌ Erreur pour le département {dept}: {e}")

    print("\n✅ Analyse terminée!")


if __name__ == "__main__":
    main()
