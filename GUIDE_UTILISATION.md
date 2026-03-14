# 📖 Guide d'utilisation - RGE Scraper

## 🚀 Démarrage rapide

### 1. Ouvrir un terminal PowerShell

Ouvrez PowerShell et naviguez vers le dossier du projet :

```powershell
cd c:\Users\jimmy\Projet\Scraper-rge
```

### 2. Activer l'environnement (optionnel mais recommandé)

Si vous avez un environnement virtuel :

```powershell
.\venv\Scripts\Activate
```

### 3. Lancer Python en mode interactif

```powershell
python
```

Vous verrez apparaître `>>>` indiquant que Python est prêt.

---

## 🗄️ Extraction COMPLÈTE de la base RGE

### Script automatique (recommandé)

```powershell
# Export SQLite (base de données)
python examples/full_export.py --format sqlite --output data/rge.db --stats

# Export CSV
python examples/full_export.py --format csv --output data/rge.csv

# Export JSON Lines (streaming)
python examples/full_export.py --format jsonl --output data/rge.jsonl
```

### En Python interactif

```python
from rge_scraper import RGEClient

client = RGEClient()

# Extraire TOUTES les entreprises (~5 minutes)
all_data = client.scrape_all()
print(f"Total: {len(all_data)} entreprises")

# Exporter vers SQLite
from rge_scraper import RGEExporter
RGEExporter.to_sqlite(all_data, "data/rge_complet.db")
```

### Statistiques de la base complète

| Métrique       | Valeur   |
| -------------- | -------- |
| Entreprises    | ~61,500  |
| Qualifications | ~143,000 |
| Domaines       | 31       |
| Codes postaux  | ~5,700   |
| Taille SQLite  | ~33 MB   |

---

## 📋 Exemples d'utilisation

### Importer le client

```python
from rge_scraper import RGEClient
client = RGEClient()
```

### Rechercher par code postal

```python
# Toutes les entreprises RGE de Gardanne
results = client.search(postal_code="13120")
print(f"{len(results)} entreprises trouvées")
```

### Rechercher par département

```python
# Toutes les entreprises des Bouches-du-Rhône (préfixe 13)
results = client.search(postal_code="13")
print(f"{len(results)} entreprises dans le 13")
```

### Rechercher par ville

```python
# Entreprises à Marseille
results = client.search(city="Marseille")
```

### Rechercher par domaine de travaux

```python
# Lister d'abord les domaines disponibles
domaines = client.get_work_domains()
for d in domaines:
    print(d)

# Puis rechercher un domaine spécifique
results = client.search(
    work_domain="Isolation des combles perdus",
    postal_code="13"
)
```

### Rechercher par SIRET

```python
results = client.search(siret="12345678901234")
if results:
    entreprise = results[0]
    print(f"Nom: {entreprise.nom}")
    print(f"Ville: {entreprise.ville}")
```

### Combiner plusieurs filtres

```python
results = client.search(
    postal_code="13",
    city="Marseille",
    work_domain="Pompe à chaleur : chauffage",
    valid_only=True,  # Uniquement les certifications valides
    max_results=100   # Limiter à 100 résultats
)
```

### Exporter vers CSV

```python
# Rechercher et exporter
results = client.search(postal_code="13120")
client.export_to_csv(results, "output/entreprises_gardanne.csv")
print("Export terminé !")
```

Le fichier CSV est compatible Excel (UTF-8 avec BOM, séparateur point-virgule).

---

## 🔍 Afficher les détails d'une entreprise

```python
results = client.search(postal_code="13120")

for entreprise in results:
    print(f"=== {entreprise.nom} ===")
    print(f"SIRET: {entreprise.siret}")
    print(f"Adresse: {entreprise.adresse}")
    print(f"Ville: {entreprise.code_postal} {entreprise.ville}")
    print(f"Téléphone: {entreprise.telephone}")
    print(f"Email: {entreprise.email}")
    print(f"Domaines: {', '.join(entreprise.domaines_travaux)}")
    print(f"Valide jusqu'au: {entreprise.date_fin_validite}")
    print(f"Certification valide: {entreprise.is_valid()}")
    print()
```

---

## 🎯 Scripts prêts à l'emploi

### Exécuter les exemples

```powershell
# Depuis PowerShell, activer UTF-8 puis lancer
chcp 65001
python examples/usage_example.py
```

### Export en masse par département

```powershell
python examples/bulk_export.py --department 13 --output exports/rge_13.csv
```

Options disponibles :

- `--department` ou `-d` : Code département (obligatoire)
- `--output` ou `-o` : Fichier de sortie (optionnel)
- `--include-expired` : Inclure les certifications expirées
- `--debug` : Activer les logs détaillés

### Analyse par domaine

```powershell
python examples/domain_analysis.py
```

---

## 💡 Commandes rapides (one-liners)

Depuis PowerShell, sans ouvrir Python interactif :

```powershell
# Compter les entreprises d'un département
python -c "from rge_scraper import RGEClient; r = RGEClient().search(postal_code='13'); print(f'{len(r)} entreprises')"

# Lister les domaines
python -c "from rge_scraper import RGEClient; [print(d) for d in RGEClient().get_work_domains()]"

# Export rapide
python -c "from rge_scraper import RGEClient; c = RGEClient(); c.export_to_csv(c.search(postal_code='75'), 'paris.csv'); print('OK')"
```

---

## ⚠️ Erreurs courantes

### "can't open file"

❌ Vous avez tapé du code Python dans PowerShell directement.
✅ Lancez d'abord `python` pour entrer dans l'interpréteur, puis tapez le code.

### "ModuleNotFoundError: No module named 'rge_scraper'"

✅ Assurez-vous d'être dans le bon dossier :

```powershell
cd c:\Users\jimmy\Projet\Scraper-rge
```

### Caractères bizarres dans la console

✅ Activez UTF-8 avant de lancer Python :

```powershell
chcp 65001
```

---

## 📊 Paramètres de recherche

| Paramètre     | Type | Description                                | Exemple                          |
| ------------- | ---- | ------------------------------------------ | -------------------------------- |
| `postal_code` | str  | Code postal complet ou préfixe département | `"13120"` ou `"13"`              |
| `city`        | str  | Nom de la ville                            | `"Marseille"`                    |
| `work_domain` | str  | Domaine de travaux exact                   | `"Isolation des combles perdus"` |
| `siret`       | str  | Numéro SIRET (14 chiffres)                 | `"12345678901234"`               |
| `valid_only`  | bool | Filtrer sur certifications valides         | `True` (défaut)                  |
| `max_results` | int  | Limiter le nombre de résultats             | `500`                            |

---

## 🏢 Propriétés d'une entreprise

| Propriété                 | Description                            |
| ------------------------- | -------------------------------------- |
| `siret`                   | Numéro SIRET                           |
| `nom`                     | Raison sociale                         |
| `adresse`                 | Adresse postale                        |
| `code_postal`             | Code postal                            |
| `ville`                   | Ville (majuscules)                     |
| `domaines_travaux`        | Liste des domaines certifiés           |
| `organisme_certificateur` | Qualibat, Qualitenr, etc.              |
| `date_debut_validite`     | Date de début (YYYY-MM-DD)             |
| `date_fin_validite`       | Date de fin (YYYY-MM-DD)               |
| `telephone`               | Téléphone (peut être None)             |
| `email`                   | Email (peut être None)                 |
| `site_internet`           | URL (peut être None)                   |
| `travaille_particuliers`  | True/False                             |
| `is_valid()`              | Méthode: certification encore valide ? |

---

## 🔄 Workflow typique

```python
# 1. Importer et créer le client
from rge_scraper import RGEClient
client = RGEClient()

# 2. Rechercher les entreprises
results = client.search(
    postal_code="13",
    work_domain="Isolation des combles perdus",
    valid_only=True
)

# 3. Filtrer/analyser en Python
marseille = [e for e in results if e.ville == "MARSEILLE"]
print(f"{len(marseille)} entreprises à Marseille")

# 4. Exporter
client.export_to_csv(marseille, "isolation_marseille.csv")

# 5. Quitter Python
exit()
```

---

## 📞 Support

En cas de problème, vérifiez :

1. Vous êtes dans le bon dossier (`cd c:\Users\jimmy\Projet\Scraper-rge`)
2. Les dépendances sont installées (`pip install -r requirements.txt`)
3. Vous utilisez Python 3.11 ou supérieur (`python --version`)
