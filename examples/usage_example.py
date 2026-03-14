#!/usr/bin/env python3
"""
Exemples d'utilisation du client API ADEME RGE.

Ce script montre différents cas d'usage du client:
1. Recherche par code postal avec export CSV
2. Recherche par département et domaine de travaux
3. Listing des domaines disponibles
4. Recherche par SIRET
5. Recherche combinée avec filtres multiples

Prérequis:
    pip install -r requirements.txt

Usage:
    python examples/usage_example.py
"""

import logging
import sys
from pathlib import Path

# Ajouter le répertoire parent au path pour les imports en développement
sys.path.insert(0, str(Path(__file__).parent.parent))

from rge_scraper import RGEClient
from rge_scraper.utils import setup_logging


def example_search_by_postal_code() -> None:
    """Exemple 1: Recherche par code postal avec export CSV.

    Recherche toutes les entreprises RGE certifiées valides
    pour le code postal 13120 (Gardanne) et exporte vers CSV.
    """
    print("\n" + "=" * 60)
    print("EXEMPLE 1: Recherche par code postal")
    print("=" * 60)

    client = RGEClient()

    print("Recherche des entreprises RGE à Gardanne (13120)...")
    results = client.search(postal_code="13120", valid_only=True)

    print(f"✅ {len(results)} entreprises trouvées")

    if results:
        # Afficher les 5 premières
        print("\nTop 5 entreprises:")
        for i, enterprise in enumerate(results[:5], 1):
            print(f"  {i}. {enterprise.nom}")
            print(f"     SIRET: {enterprise.siret}")
            print(f"     Domaines: {', '.join(enterprise.domaines_travaux[:2])}")
            if len(enterprise.domaines_travaux) > 2:
                print(f"     ... et {len(enterprise.domaines_travaux) - 2} autres")
            print(f"     Valide jusqu'au: {enterprise.date_fin_validite}")
            print()

        # Export CSV
        output_file = "output/rge_gardanne.csv"
        client.export_to_csv(results, output_file)
        print(f"📁 Exporté vers: {output_file}")


def example_search_by_department_and_domain() -> None:
    """Exemple 2: Recherche par département et domaine.

    Recherche les entreprises RGE spécialisées en isolation des combles
    dans les Bouches-du-Rhône (département 13).
    """
    print("\n" + "=" * 60)
    print("EXEMPLE 2: Recherche par département et domaine")
    print("=" * 60)

    client = RGEClient()

    print("Recherche isolation des combles dans le 13...")
    results = client.search(
        postal_code="13",  # Préfixe département
        work_domain="Isolation des combles perdus",
        valid_only=True,
        max_results=100,  # Limiter pour l'exemple
    )

    print(f"✅ {len(results)} entreprises trouvées (max 100)")

    if results:
        # Statistiques par ville
        cities: dict[str, int] = {}
        for enterprise in results:
            city = enterprise.ville
            cities[city] = cities.get(city, 0) + 1

        print("\nRépartition par ville (top 10):")
        for city, count in sorted(cities.items(), key=lambda x: -x[1])[:10]:
            print(f"  - {city}: {count} entreprises")


def example_list_work_domains() -> None:
    """Exemple 3: Lister les domaines de travaux.

    Récupère et affiche tous les domaines de travaux disponibles
    dans l'API ADEME.
    """
    print("\n" + "=" * 60)
    print("EXEMPLE 3: Liste des domaines de travaux")
    print("=" * 60)

    client = RGEClient()

    print("Récupération des domaines disponibles...")
    domains = client.get_work_domains()

    print(f"✅ {len(domains)} domaines trouvés:\n")

    for i, domain in enumerate(domains, 1):
        print(f"  {i:2}. {domain}")


def example_search_by_siret() -> None:
    """Exemple 4: Recherche par SIRET.

    Recherche une entreprise spécifique par son numéro SIRET.
    """
    print("\n" + "=" * 60)
    print("EXEMPLE 4: Recherche par SIRET")
    print("=" * 60)

    client = RGEClient()

    # SIRET d'exemple (remplacer par un vrai SIRET pour tester)
    siret = "49048455700023"

    print(f"Recherche du SIRET {siret}...")
    results = client.search(siret=siret, valid_only=False)

    if results:
        enterprise = results[0]
        print(f"\n✅ Entreprise trouvée:")
        print(f"   Nom: {enterprise.nom}")
        print(f"   Adresse: {enterprise.adresse}")
        print(f"   {enterprise.code_postal} {enterprise.ville}")
        print(f"   Téléphone: {enterprise.telephone or 'N/A'}")
        print(f"   Email: {enterprise.email or 'N/A'}")
        print(f"   Certificateur: {enterprise.organisme_certificateur}")
        print(f"   Valide: {'Oui' if enterprise.is_valid() else 'Non'}")
        print(f"   Travaille avec particuliers: {'Oui' if enterprise.travaille_particuliers else 'Non'}")
        print(f"\n   Domaines ({len(enterprise.domaines_travaux)}):")
        for domain in enterprise.domaines_travaux:
            print(f"     - {domain}")
    else:
        print(f"❌ Aucune entreprise trouvée pour le SIRET {siret}")


def example_combined_search() -> None:
    """Exemple 5: Recherche combinée avec context manager.

    Utilise plusieurs filtres et le context manager pour
    une gestion propre des ressources.
    """
    print("\n" + "=" * 60)
    print("EXEMPLE 5: Recherche combinée")
    print("=" * 60)

    # Utilisation du context manager
    with RGEClient() as client:
        print("Recherche: PAC + Marseille (valides uniquement)...")

        results = client.search(
            city="Marseille",
            work_domain="Pompe à chaleur : chauffage",
            valid_only=True,
            max_results=50,
        )

        print(f"✅ {len(results)} entreprises trouvées")

        if results:
            # Compter celles qui travaillent avec les particuliers
            particuliers = sum(1 for e in results if e.travaille_particuliers)
            print(f"\n   Dont {particuliers} travaillent avec les particuliers")

            # Trouver celle avec le plus de domaines
            max_domains = max(results, key=lambda e: len(e.domaines_travaux))
            print(f"\n   Entreprise la plus polyvalente:")
            print(f"   - {max_domains.nom}")
            print(f"   - {len(max_domains.domaines_travaux)} domaines certifiés")


def main() -> None:
    """Point d'entrée principal."""
    # Configuration du logging (optionnel)
    # Décommenter pour voir les logs de debug:
    # setup_logging(logging.DEBUG)

    print("\n🏠 Client API ADEME RGE - Exemples d'utilisation")
    print("=" * 60)

    try:
        # Exécuter les exemples
        example_list_work_domains()
        example_search_by_postal_code()
        example_search_by_department_and_domain()
        example_search_by_siret()
        example_combined_search()

        print("\n" + "=" * 60)
        print("✅ Tous les exemples ont été exécutés avec succès!")
        print("=" * 60)

    except KeyboardInterrupt:
        print("\n\n⚠️ Interrompu par l'utilisateur")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Erreur: {e}")
        logging.exception("Erreur lors de l'exécution des exemples")
        sys.exit(1)


if __name__ == "__main__":
    main()
