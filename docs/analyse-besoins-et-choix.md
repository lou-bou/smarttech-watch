# Analyse des besoins et choix technologiques

## 1. Besoin

**Question de veille.** Quels algorithmes et quelles plateformes génèrent des données synthétiques structurées
fidèles aux données réelles, sans exposer les personnes, et comment les secteurs régulés les utilisent-ils ?

**Périmètre.** Données tabulaires et structurées d'abord ; banque, santé, assurance et télécoms ; publications des
deux dernières années. L'outil surveille le domaine : il ne génère pas de données.

| Attente de l'énoncé | Réponse dans l'outil |
|---|---|
| Génération distribuée à grande échelle | Thème dédié, versions des outils, brevets |
| Fidélité et vie privée | Thème dédié, repérage des métriques (DCR, TSTR, inférence d'appartenance, etc.) |
| Cas d'usage sectoriels | Thème dédié, repérage des quatre secteurs, bulletin par secteur |
| Alertes sur la data augmentation | Règles d'alerte, collecte toutes les heures |
| Gretel, MOSTLY AI, YData, GAN tabulaires, modèles de diffusion | Repérage dans chaque article et tableau comparatif |

## 2. Acteurs et étapes

| Étape de la veille | Acteur | Dans l'outil |
|---|---|---|
| Définir le besoin | Décideur, avec l'équipe | Page Besoins |
| Trouver les sources et collecter | Professionnel de l'information | Pages Sources et Articles |
| Analyser et valider | Spécialiste du domaine | Pages Articles, Thèmes et Analyse |
| Diffuser | Spécialiste et professionnel de l'information | Bulletins, e-mails et alertes |
| Décider | Décideur stratégique | Page Besoins : décision enregistrée |

Un quatrième compte, l'administrateur, gère seulement les utilisateurs.

## 3. Choix technologiques

| Besoin | Choix | Raison | Autre option écartée |
|---|---|---|---|
| Interface web | Flask | Suffisant pour une dizaine de pages, simple à installer | Django, plus lourd pour ce volume |
| Mise en page | Feuille de style écrite pour le projet | Fonctionne hors connexion, légère, modes clair et sombre | Bootstrap, utilisé dans la première version |
| Stockage | SQLite | Un seul fichier, aucun serveur à installer | PostgreSQL, utile à partir de plusieurs équipes |
| Collecte | API publiques et RSS, puis BeautifulSoup | Une API change moins souvent qu'une page web | Scrapy, prévu pour des milliers de pages |
| Filtrage et classement | Mots-clés pondérés et TF-IDF (scikit-learn) | Résultat explicable et modifiable par le spécialiste | Grand modèle de langage : coût et décisions difficiles à justifier |
| Apprentissage | Régression logistique | Fonctionne avec quelques dizaines de validations | Réseau de neurones, qui demande plus d'exemples |
| Résumé | Extraction de phrases (principe de TextRank) | Ne peut pas inventer une information | Résumé génératif |
| Planification | APScheduler | Intégré à l'application, fonctionne aussi sous Windows | cron, absent de Windows |

## 4. Mesures

Le filtrage a été mesuré sur 60 articles tirés au sort dans la collecte du 28 décembre 2026. Ils ont été annotés
avant de regarder la réponse de l'outil.

| Mesure | Avant les derniers réglages | Après |
|---|---|---|
| Précision (articles gardés qui sont dans le sujet) | 93 % | 92 % |
| Rappel (articles du sujet qui sont gardés) | 83 % | 88 % |
| Thème correct | 58 % | 74 % |

Limites : 60 articles donnent un ordre de grandeur, pas une valeur exacte, et le thème reste faux environ une fois
sur quatre. C'est pourquoi le spécialiste valide chaque article et peut corriger son thème.
Les expressions sur le trafic réseau ont été ajoutées après cette mesure ; `python evaluation/evaluer.py` donne
les valeurs actuelles.

Le modèle appris a été activé le 29 décembre 2026, avec 20 articles validés et 20 rejetés. Sur les mêmes 60 articles,
dont aucun n'a servi à l'apprentissage, l'effet est faible mais positif.

| Mesure | Sans le modèle appris | Avec |
|---|---|---|
| Précision | 91 % | 91 % |
| Rappel | 92 % | 94 % |
| Thème correct | 73 % | 73 % |

Cela correspond à un seul article de plus retrouvé. Le modèle devrait devenir plus utile avec davantage de décisions
du spécialiste.
