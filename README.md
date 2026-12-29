# Veille Données Synthétiques

Outil de veille technologique sur la **génération de données synthétiques et la data augmentation**
(module Veille Technologique, Master 1 Big Data Analytics, USTHB, sujet 5).

L'outil automatise les étapes de la veille : il collecte des publications, filtre ce qui est hors
sujet, classe et résume le reste, puis diffuse des bulletins et des alertes.

![Tableau de bord](docs/captures/02-tableau-de-bord.png)

## Équipe

- Benreskallah Younes
- Mansour Mohamed Tahar
- Laidli Bahaa Mohamed
- Boussaid Louai
- Taghi Zeyd
- Kheirani Ayoub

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
l'outil s'ouvre avec des articles, sans connexion internet. Seules la collecte et la recherche en direct
ont besoin du réseau.

| Compte | Mot de passe | Rôle |
|---|---|---|
| information | Info123! | Collecte et sources |
| specialiste | Spec123! | Validation, thèmes, bulletins |
| decideur | Dec123! | Besoins, résultats validés, décisions |
| admin | Admin123! | Gestion des comptes |

Ces comptes servent à la démonstration : changez-les avant toute mise en ligne.

## Commandes utiles

| Commande | Effet |
|---|---|
| `flask --app run collect` | Lance une collecte complète (environ une minute) |
| `flask --app run classify` | Réanalyse tous les articles |
| `python -m pytest` | Lance les 107 tests |
| `python evaluation/evaluer.py -v` | Mesure la qualité du filtrage et liste les erreurs |

La collecte se lance aussi seule toutes les heures tant que l'application tourne. Chaque source a son propre
délai : une heure pour les actualités, un jour pour la recherche, une semaine pour les brevets.

## Options (variables d'environnement)

| Variable | Rôle | Défaut |
|---|---|---|
| `PORT`, `HOST` | Adresse du serveur | 5000, 127.0.0.1 |
| `COLLECT_EVERY` | Nombre d'heures entre deux collectes automatiques | 1 |
| `SCHEDULER` | `0` désactive la collecte automatique | 1 |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `MAIL_FROM` | Envoi réel des e-mails | aucun |
| `BEHIND_PROXY` | `1` pour un site en ligne en HTTPS, derrière un proxy | 0 |
| `NOTICE` | Message affiché en haut des pages | aucun |
| `SECRET_KEY` | Clé de session | générée dans `instance/` |

Sans `SMTP_HOST`, les e-mails sont écrits dans `data/outbox` (fichiers `.eml`, lisibles avec
Outlook ou Thunderbird).

Avec Gmail : `SMTP_HOST=smtp.gmail.com`, l'adresse dans `SMTP_USER` et `MAIL_FROM`, et un **mot de passe
d'application** dans `SMTP_PASSWORD`. Ne mettez jamais ce mot de passe dans le code. Les adresses de
démonstration en `.example` ne reçoivent pas d'e-mail : remplacez-les dans la page Utilisateurs.

## Organisation du code

```
app/services/collector.py    collecte : RSS, API publiques, plans de site, scraping
app/services/classifier.py   score de pertinence et choix du thème
app/services/summarizer.py   résumé automatique (principe de TextRank)
app/services/analytics.py    tendances et tableau comparatif
app/services/alerting.py     alertes
app/services/reporting.py    bulletins, PDF et newsletter
app/services/live.py         recherche en direct dans les bases scientifiques
app/services/pipeline.py     enchaînement des étapes
app/services/taxonomy.py     thèmes, mots-clés, technologies et sources de départ
app/routes/, app/templates/  interface web
evaluation/                  échantillon annoté et mesure de qualité
tests/                       tests unitaires et fonctionnels
```

## Documentation

- `docs/guide-utilisateur.md` : mode d'emploi pour chaque rôle
- `docs/analyse-besoins-et-choix.md` : besoins, choix technologiques et mesures
- `docs/sources.md` : les 23 sources et leur évaluation
- `docs/captures/` : captures d'écran de chaque page
