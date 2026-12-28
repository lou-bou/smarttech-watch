# SmartTech Watch

Outil de veille technologique sur la **génération de données synthétiques et la data augmentation**
(module Veille Technologique, Master 1 Big Data Analytics, USTHB, sujet 5).

L'outil automatise les étapes de la veille : il collecte des publications, filtre ce qui est hors
sujet, classe et résume le reste, puis diffuse des bulletins et des alertes.

## Installation

Il faut Python 3.11 ou plus récent.

**Windows**

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

**Linux ou macOS**

```
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Démarrage

```
flask --app run init
python run.py
```

`init` crée les comptes, les thèmes et les sources ; on peut la relancer sans risque.
Ouvrez ensuite http://127.0.0.1:5000. Si le dossier `data` contient déjà `smarttech.db`,
l'outil s'ouvre avec des articles, sans connexion internet.

| Compte | Mot de passe | Rôle |
|---|---|---|
| information | Info123! | Collecte et sources |
| specialiste | Spec123! | Validation, thèmes, bulletins |
| decideur | Dec123! | Consultation des résultats validés |

Ces comptes servent à la démonstration : changez-les avant toute mise en ligne.

## Commandes utiles

| Commande | Effet |
|---|---|
| `flask --app run collect` | Lance une collecte (environ 30 secondes) |
| `flask --app run classify` | Réanalyse tous les articles |
| `python -m pytest` | Lance les 59 tests |
| `python evaluation/evaluer.py -v` | Mesure la qualité du filtrage et liste les erreurs |

La collecte se lance aussi seule chaque jour à 7 h tant que l'application tourne.

## Options (variables d'environnement)

| Variable | Rôle | Défaut |
|---|---|---|
| `PORT`, `HOST` | Adresse du serveur | 5000, 127.0.0.1 |
| `COLLECT_HOUR` | Heure de la collecte automatique | 7 |
| `SCHEDULER` | `0` désactive la collecte automatique | 1 |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `MAIL_FROM` | Envoi réel des e-mails | aucun |
| `SECRET_KEY` | Clé de session | générée dans `instance/` |

Sans `SMTP_HOST`, les e-mails sont écrits dans `data/outbox` (fichiers `.eml`, lisibles avec
Outlook ou Thunderbird).

## Organisation du code

```
app/services/collector.py    collecte : RSS, API arXiv et Crossref, scraping
app/services/classifier.py   score de pertinence et choix du thème
app/services/summarizer.py   résumé automatique (principe de TextRank)
app/services/analytics.py    tendances et tableau comparatif
app/services/alerting.py     alertes
app/services/reporting.py    bulletins, PDF et newsletter
app/services/pipeline.py     enchaînement des étapes
app/services/taxonomy.py     thèmes, mots-clés, technologies et sources de départ
app/routes/, app/templates/  interface web
evaluation/                  échantillon annoté et mesure de qualité
tests/                       tests unitaires et fonctionnels
```

Le mode d'emploi est dans `docs/guide-utilisateur.md`.
