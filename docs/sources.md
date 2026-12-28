# Sources de la veille

Chaque source est évaluée avec les quatre critères du cours, notés de 0 à 5 : autorité (A), dernière
mise à jour (M), objectivité (O) et organisation de l'information (G). Les notes ont été attribuées à la
main en décembre 2026, après lecture d'une dizaine d'articles pour la plupart des sources.

Une source **formelle** passe par un contrôle ou engage un organisme : recherche, brevets, régulateur, notes
de version officielles. Une source **informelle** (blog, presse, forum) signale une nouveauté, à vérifier ensuite.

## Sources formelles (16)

| Source | Accès | A | M | O | G | Pourquoi |
|---|---|---|---|---|---|---|
| arXiv : données tabulaires synthétiques | API arXiv | 4 | 5 | 4 | 5 | Méthodes les plus récentes sur le cœur du sujet. |
| arXiv : confidentialité des données synthétiques | API arXiv | 4 | 5 | 4 | 5 | Fidélité et vie privée. |
| arXiv : secteurs régulés | API arXiv | 4 | 5 | 4 | 5 | Banque, santé, assurance, télécoms. |
| arXiv : data augmentation | API arXiv | 4 | 5 | 4 | 5 | Data augmentation. |
| arXiv : télécoms | API arXiv | 4 | 5 | 4 | 5 | Secteur peu couvert par les autres sources. |
| Crossref : synthetic tabular data | API Crossref | 4 | 5 | 4 | 4 | Articles de revues, très ciblés. |
| OpenAlex : revues et conférences | API OpenAlex | 4 | 5 | 4 | 5 | Articles publiés, tous secteurs. |
| Europe PMC : santé | API Europe PMC | 5 | 5 | 5 | 5 | Recherche médicale avec résumés. |
| Office européen des brevets | Brevets européens | 5 | 5 | 4 | 4 | Brevets, cités dans l'énoncé. |
| Institut canadien des actuaires | Flux RSS / Atom | 4 | 3 | 4 | 3 | Pratique réelle de l'assurance. |
| FCA, régulateur financier britannique | Plan de site | 5 | 4 | 4 | 3 | Seul régulateur trouvé qui publie régulièrement sur le sujet. |
| GitHub : SDV | Versions GitHub | 5 | 5 | 3 | 4 | Principal outil libre, dont GAN tabulaires. |
| GitHub : MOSTLY AI | Versions GitHub | 4 | 5 | 3 | 3 | Plateforme citée dans l'énoncé. |
| GitHub : YData Synthetic | Versions GitHub | 3 | 2 | 3 | 3 | Plateforme citée dans l'énoncé. Technologie rachetée par KPMG (annonce d'octobre 2025). Dernière version publiée en avril 2026. Source conservée car elle est citée dans le sujet. |
| GitHub : NeMo Data Designer | Versions GitHub | 5 | 5 | 3 | 4 | Suite de Gretel ; génération à grande échelle. |
| GitHub : NeMo Safe Synthesizer | Versions GitHub | 5 | 5 | 3 | 4 | Suite de Gretel ; données privées. |

## Sources informelles (7)

| Source | Accès | A | M | O | G | Pourquoi |
|---|---|---|---|---|---|---|
| Blog DataCebo (SDV) | Site web | 4 | 5 | 2 | 3 | Explications des auteurs de SDV. |
| Blog NVIDIA : données synthétiques | Flux RSS / Atom | 5 | 4 | 2 | 5 | Acteur majeur du domaine. |
| Blog Syntho | Flux RSS / Atom | 3 | 5 | 1 | 4 | Propriétaire actuel de la marque MOSTLY AI. Syntho a racheté la marque MOSTLY AI en juin 2026. |
| Google News : données synthétiques | Flux RSS / Atom | 3 | 5 | 3 | 2 | Presse générale. |
| Hacker News | API Hacker News | 2 | 4 | 3 | 4 | Discussions de développeurs. |
| dev.to : syntheticdata | Flux RSS / Atom | 2 | 4 | 2 | 4 | Retours pratiques. |
| Medium : synthetic-data | Flux RSS / Atom | 2 | 5 | 2 | 3 | Points de vue variés. |

## Sources étudiées puis arrêtées

Leurs articles déjà collectés restent consultables.

| Source | A | M | O | G | Raison |
|---|---|---|---|---|---|
| GitHub : Gretel Synthetics | 3 | 0 | 3 | 3 | Le site de Gretel renvoie désormais vers NVIDIA et son projet GitHub est archivé depuis février 2026. Le suivi continue avec les outils NVIDIA NeMo. |
| Blog MOSTLY AI | 3 | 1 | 2 | 3 | Aucun article depuis décembre 2025. |
| Blog Tonic.ai | 3 | 4 | 1 | 3 | Le blog parle surtout d'autres sujets : 2 articles sur 10 concernaient la veille. |
| Google News : plateformes | 3 | 5 | 3 | 2 | Remplacée par une seule recherche, plus précise. |
| Google News : banque et assurance | 3 | 3 | 3 | 2 | Remplacée par une seule recherche, plus précise. |
| Google News : santé | 3 | 5 | 3 | 2 | Remplacée par une seule recherche, plus précise. |
| Google News : télécoms | 3 | 5 | 3 | 1 | Remplacée par une seule recherche, plus précise. |

## Constats

- Les trois plateformes citées dans l'énoncé ont changé de mains : Gretel renvoie vers NVIDIA, la marque MOSTLY AI
  appartient à Syntho et KPMG a annoncé la reprise de la technologie de YData.
- L'assurance publie très peu sur le sujet. Aucune source testée ne comble ce manque.
- Aucun flux général de régulateur testé (CNIL, EDPB, EMA, NIST) ne contenait d'article sur les données synthétiques.
- Les brevets viennent de l'Office européen : la recherche porte sur les titres et ne couvre que les brevets européens.
