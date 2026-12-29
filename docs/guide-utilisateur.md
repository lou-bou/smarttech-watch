# Guide d'utilisation

## Professionnel de l'information

1. **Besoins** : prenez en charge les questions des décideurs, puis répondez avec un texte ou un bulletin.
2. **Sources** : ajoutez un flux RSS, un site ou une requête d'API. Notez de 0 à 5 l'autorité, la dernière mise
   à jour, l'objectivité et l'organisation, et indiquez si la source est formelle ou informelle.
3. **Articles > Lancer la collecte** : la page se met à jour toute seule. Le journal, en bas de la
   page Sources, montre le résultat et les sources en erreur.
4. Une source qui possède des articles ne se supprime pas : désactivez-la.

Exemple de requête arXiv : `abs:"synthetic data" AND abs:privacy`

## Spécialiste du domaine

1. **Articles** : filtrez sur « En attente » et triez par pertinence.
2. Ouvrez un article, corrigez le thème si besoin, écrivez un avis, puis validez ou rejetez.
3. Le filtre « Hors sujet » montre ce que l'outil a écarté. Valider un article le récupère.
4. **Thèmes** : ajoutez ou retirez des mots-clés, puis relancez l'analyse. À partir de 20 articles
   validés et 20 rejetés, l'analyse apprend aussi de vos décisions.
5. **Bulletins** : choisissez une période et, si besoin, un thème ou un secteur. Écrivez la synthèse, les
   opportunités, les menaces et les recommandations, créez le bulletin, puis envoyez-le aux abonnés.
6. **Besoins** : vous pouvez aussi répondre aux questions des décideurs.

## Décideur stratégique

- **Besoins** : posez une question avec son périmètre et ses mots-clés. Quand la réponse arrive, notez la
  décision prise.
- **Articles**, **Analyse** et **Bulletins** ne montrent que les informations validées.
- **Alertes** : indiquez les termes à surveiller. Vous êtes prévenu des publications de moins de
  30 jours trouvées à chaque collecte, avec un e-mail si vous le demandez.

## Administrateur

- **Utilisateurs** : créez un compte et donnez-lui un rôle. Il n'y a pas d'inscription publique.
- Vous pouvez changer une adresse e-mail, un rôle ou un mot de passe, et désactiver un compte. Son travail reste dans l'outil.
- Vous ne pouvez ni désactiver votre propre compte ni changer votre rôle.

## Test utilisateur

Trois personnes ont essayé l'outil le 29 décembre 2026, sur une copie installée sous Windows 11 en suivant le
README. L'installation s'est terminée sans erreur.

| Tâche | Résultat |
|---|---|
| Trouver un article sur la fraude bancaire | Réussie, avec une réserve |
| Valider un article avec un avis | Réussie |
| Créer une alerte sur « CTGAN » | Réussie |
| Télécharger le dernier bulletin en PDF | Réussie |

Les testeurs n'ont rien signalé de gênant ou de peu clair.

Réserve : un article choisi pour la première tâche portait sur les banques, mais ne citait la fraude qu'en passant.
La recherche classait en effet les résultats par date. Elle montre maintenant d'abord les articles dont le titre
contient les mots cherchés, et une aide rappelle que la plupart des articles sont en anglais.
