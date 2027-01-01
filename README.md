# Arbre généalogique Centrale Lille — parrains / fillots

Plateforme publique pour consulter les lignées parrain → fillot des étudiants de Centrale Lille :
on cherche un étudiant, on voit sa famille (ancêtres, frères et sœurs, descendants).

Site : https://arbre-parrains-centralelille.github.io/ (dépôt dans l'organisation GitHub `arbre-parrains-centralelille`).
Couleurs et formes : charte graphique Centrale Lille (oct. 2022), palette de l'École Centrale. Règles de design (arbre, carte, mini-carte) : voir `DESIGN.md`.

## Architecture

```
[Grist : saisie par le BDE]  →  [GitHub Action + Python : export, validation, JSON]  →  [Site statique (GitHub Pages)]
```

- **Grist** est la source de vérité (tables `Promos` et `Personnes`, le parrain est une référence).
- Le **site ne lit jamais Grist directement** : il lit un JSON validé, produit par le script Python.
- **Promo** = année d'entrée + 3 (année de diplôme supposée). Ex. : entrée en sept. 2023 → promo 2026.

## Organisation du dépôt

| Dossier | Rôle |
|---|---|
| `data/exemple/` | Données fictives pour les tests et l'essai en local |
| `pipeline/` | `sources.py` lit Grist (ou les CSV d'exemple), `validation.py` vérifie les règles, `exporter.py` écrit `site/data/arbre.json` |
| `site/` | Site statique : `index.html`, `style.css`, `app.js`, d3 dans `vendor/`, image d'aperçu `apercu.png` ; `data/arbre.json` est généré, jamais versionné |
| `outils/` | `installer_import_rentree.py` : installe dans Grist la table `Import_rentree` (saisie de rentrée du BDE) |
| `tests/` | Tests de la validation (`python -m unittest`) |
| `.github/workflows/publier.yml` | Chaque nuit / à la demande : export Grist → validation → GitHub Pages |

## Commandes utiles

```
python -m unittest                          # tests
python -m pipeline.exporter --source csv    # export des données fictives (sans Grist)
python -m pipeline.exporter --source grist  # export depuis Grist (variables dans .env, voir .env.example)
python -m http.server 8765 -d site          # voir le site sur http://localhost:8765
```

## Configuration GitHub

- **Settings → Pages → Source : GitHub Actions**
- **Settings → Secrets and variables → Actions** :
  variable `GRIST_DOC_ID` (et `GRIST_SERVEUR` si ce n'est pas `https://docs.getgrist.com`),
  secret `GRIST_API_KEY`. Les deux sont obligatoires.

## Données personnelles

Seuls prénom, nom, promo et liens de parrainage sont publiés. Responsable : le BDE de Centrale Lille.
Aucun nom réel ne doit entrer dans ce dépôt public, ni dans les fichiers ni dans les messages de commit : il resterait dans
l'historique après un retrait. Le rapport de validation de GitHub Actions est public lui aussi : il ne cite que les numéros
de ligne Grist (pour le détail avec les noms, lancer l'export en local). Toute demande de retrait passe par le contact du site.
