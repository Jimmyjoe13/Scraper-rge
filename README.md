# 🏠 RGE Scraper - Client API ADEME

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

Client Python pour interroger l'API officielle de l'ADEME exposant la liste des entreprises certifiées **RGE** (Reconnu Garant de l'Environnement).

## ✨ Fonctionnalités

- 🔍 **Recherche multicritère** : code postal, ville, domaine de travaux, SIRET
- 📄 **Pagination automatique** : gère les grands volumes de données
- ⏱️ **Rate limiting** : respecte la limite de 10 requêtes/seconde
- 🔄 **Retry automatique** : backoff exponentiel en cas d'erreur
- 📊 **Export CSV** : compatible Excel (UTF-8 BOM)
- 🏢 **Agrégation SIRET** : combine les qualifications par entreprise

## 📦 Installation

```bash
# Cloner le repo
git clone <repo-url>
cd rge_scraper

# Créer un environnement virtuel (recommandé)
python -m venv venv
venv\Scripts\activate  # Windows
# ou
source venv/bin/activate  # Linux/Mac

# Installer les dépendances
pip install -r requirements.txt
```

## 🚀 Quickstart

### Recherche simple

```python
from rge_scraper import RGEClient

client = RGEClient()

# Rechercher les entreprises RGE à Gardanne (13120)
results = client.search(postal_code="13120", valid_only=True)
print(f"{len(results)} entreprises trouvées")

# Exporter vers CSV
client.export_to_csv(results, "rge_gardanne.csv")
```

### Recherche par domaine

```python
# Entreprises spécialisées en isolation dans les Bouches-du-Rhône
results = client.search(
    postal_code="13",  # Préfixe département
    work_domain="Isolation des combles perdus",
    max_results=500
)
```

### Lister les domaines disponibles

```python
domains = client.get_work_domains()
for domain in domains:
    print(domain)
```

### Recherche par SIRET

```python
results = client.search(siret="12345678901234")
if results:
    enterprise = results[0]
    print(f"Nom: {enterprise.nom}")
    print(f"Valide: {enterprise.is_valid()}")
```

### Utilisation avec context manager

```python
with RGEClient() as client:
    results = client.search(city="Marseille")
    # La session HTTP est automatiquement fermée
```

## 📚 API Reference

### `RGEClient`

#### `search(postal_code, city, work_domain, siret, valid_only, max_results)`

Recherche des entreprises RGE.

| Paramètre     | Type          | Description                                          |
| ------------- | ------------- | ---------------------------------------------------- |
| `postal_code` | `str \| None` | Code postal ou préfixe département ("13" ou "13120") |
| `city`        | `str \| None` | Nom de la ville (converti en majuscules)             |
| `work_domain` | `str \| None` | Domaine de travaux exact                             |
| `siret`       | `str \| None` | Numéro SIRET (14 chiffres)                           |
| `valid_only`  | `bool`        | Filtrer sur certifications valides (défaut: `True`)  |
| `max_results` | `int \| None` | Limite de résultats                                  |

**Retourne:** `List[RGEEnterprise]`

#### `get_work_domains()`

Récupère la liste des domaines de travaux disponibles.

**Retourne:** `List[str]` (triée alphabétiquement)

#### `export_to_csv(enterprises, filename)`

Exporte les entreprises vers un fichier CSV (UTF-8 BOM, séparateur `;`).

### `RGEEnterprise`

Dataclass représentant une entreprise RGE.

| Attribut                  | Type          | Description                           |
| ------------------------- | ------------- | ------------------------------------- |
| `siret`                   | `str`         | Numéro SIRET                          |
| `nom`                     | `str`         | Raison sociale                        |
| `adresse`                 | `str`         | Adresse postale                       |
| `code_postal`             | `str`         | Code postal                           |
| `ville`                   | `str`         | Commune (majuscules)                  |
| `domaines_travaux`        | `List[str]`   | Domaines certifiés                    |
| `organisme_certificateur` | `str`         | Organisme (qualibat, qualitenr, etc.) |
| `date_debut_validite`     | `str`         | Date début (YYYY-MM-DD)               |
| `date_fin_validite`       | `str`         | Date fin (YYYY-MM-DD)                 |
| `telephone`               | `str \| None` | Téléphone                             |
| `email`                   | `str \| None` | Email                                 |
| `site_internet`           | `str \| None` | URL site web                          |
| `travaille_particuliers`  | `bool`        | Travaille avec particuliers           |

#### `is_valid() -> bool`

Vérifie si la certification est encore valide (date_fin >= aujourd'hui).

## 🎯 Domaines de travaux

L'API propose 30 domaines de travaux, dont:

- Isolation des combles perdus
- Isolation des murs par l'extérieur
- Pompe à chaleur : chauffage
- Chaudière bois
- Panneaux solaires photovoltaïques
- Audit énergétique Maison individuelle
- ... et plus

Utilisez `get_work_domains()` pour la liste complète.

## ⚠️ Gestion des erreurs

```python
from rge_scraper import RGEClient, RateLimitError, EndpointNotFoundError, APITimeoutError

client = RGEClient()

try:
    results = client.search(postal_code="13")
except RateLimitError:
    print("Rate limit dépassé, réessayez plus tard")
except EndpointNotFoundError:
    print("L'API n'est pas disponible")
except APITimeoutError as e:
    print(f"Timeout après {e.timeout_seconds}s")
```

## ⚡ Performance

- **Rate limit**: 10 requêtes/seconde (respecté automatiquement)
- **Pagination**: max 10 000 résultats par requête
- **Retry**: 3 tentatives avec backoff exponentiel (1s → 2s → 4s)
- **Timeout**: 30 secondes par défaut

Pour traiter 10 000 entreprises:

```
Temps estimé: ~5-10 secondes (selon le réseau)
```

## 🧪 Tests

```bash
# Exécuter les tests
pytest tests/ -v

# Avec couverture
pytest tests/ -v --cov=rge_scraper --cov-report=term-missing

# Vérifier le typage
mypy rge_scraper/ --strict

# Vérifier le style
black --check rge_scraper/ tests/
flake8 rge_scraper/ tests/
```

## 📁 Structure du projet

```
rge_scraper/
├── rge_scraper/
│   ├── __init__.py      # Exports publics
│   ├── client.py        # RGEClient
│   ├── models.py        # RGEEnterprise
│   ├── exceptions.py    # Exceptions personnalisées
│   └── utils.py         # Export CSV, helpers
├── tests/
│   ├── fixtures/        # Données de test
│   ├── test_client.py
│   ├── test_models.py
│   └── test_utils.py
├── examples/
│   ├── usage_example.py
│   ├── bulk_export.py
│   └── domain_analysis.py
├── requirements.txt
├── README.md
└── .env.example
```

## 📄 License

MIT License - voir le fichier [LICENSE](LICENSE) pour plus de détails.

## 🔗 Liens utiles

- [API ADEME Data](https://data.ademe.fr/datasets/liste-des-entreprises-rge-2)
- [France Rénov'](https://france-renov.gouv.fr/)
- [Qu'est-ce que le RGE ?](https://www.economie.gouv.fr/particuliers/aides-renovation-energetique#rge)
