# AGENTS.md

## 1. Principes généraux

- Privilégier la simplicité, la lisibilité et la maintenabilité.
- Utiliser uniquement du code, des outils et des dépendances open source.
- Utiliser uniquement des sources et références issues de projets open source.
- Respecter les licences et leurs obligations.
- Privilégier les solutions standards, éprouvées et pérennes.
- Éviter la complexité, les abstractions et les dépendances inutiles.
- Respecter l'architecture et les conventions existantes.
- Limiter les modifications au périmètre demandé.

## 2. Indexation du projet

Le répertoire `.index/` contient les index techniques du projet :

- `.index/FILES.md` : chemins et responsabilités des fichiers.
- `.index/tags` : index des symboles généré par Universal Ctags.
- `.index/update.sh` : script d'actualisation des index.

Règles :

- Consulter les index pertinents avant d'explorer le projet.
- Interroger les index avec `rg` sans les charger intégralement.
- Utiliser `FILES.md` pour identifier les fichiers concernés.
- Utiliser `tags` pour localiser les fonctions, classes et méthodes.
- Maintenir une description courte et explicite par fichier.
- Actualiser les index après toute modification concernée.
- Exclure `.index/` de sa propre indexation.
- Rechercher directement dans le code si les index sont absents, incomplets ou obsolètes.

## 3. Optimisation des tokens

- Limiter l'exploration aux fichiers concernés.
- Lire uniquement les sections de code nécessaires.
- Éviter les lectures répétitives inutiles.
- Privilégier les recherches ciblées avec `rg` et Ctags.
- Exclure les dépendances, caches et fichiers générés des recherches courantes.
- Limiter les sorties de commandes et les journaux aux informations utiles.
- Ne pas reproduire inutilement le code source dans les réponses.
- Fournir des réponses courtes, précises et factuelles.
- Élargir le contexte uniquement lorsque nécessaire.

## 4. Qualité du code

- Produire un code compréhensible par tous les développeurs.
- Utiliser des noms explicites pour les fichiers, variables, fonctions et classes.
- Privilégier les fonctions courtes ayant une responsabilité clairement définie.
- Éviter la duplication de code.
- Éviter les optimisations prématurées.
- Éviter les valeurs codées en dur lorsqu'une configuration est préférable.
- Supprimer le code mort et les imports inutilisés dans le périmètre modifié.
- Respecter les conventions de formatage du projet.
- Préserver la compatibilité avec l'existant sauf demande contraire.

## 5. Commentaires

- Commenter les fonctions, classes et modules lorsque cela facilite leur compréhension.
- Expliquer les règles métier, les choix techniques et les comportements complexes.
- Expliquer pourquoi le code existe plutôt que paraphraser son fonctionnement.
- Rédiger des commentaires simples, concis et compréhensibles.
- Documenter les paramètres, retours et exceptions lorsque nécessaire.
- Éviter les commentaires redondants ou évidents.
- Actualiser ou supprimer les commentaires devenus obsolètes.

## 6. Documentation

La documentation fait partie intégrante du code et doit rester synchronisée avec celui-ci.

- Mettre à jour la documentation concernée lors de chaque modification.
- Maintenir le README et les guides d'installation, de configuration et d'utilisation.
- Documenter les nouvelles fonctionnalités et les changements de comportement.
- Actualiser les exemples, commandes, paramètres et références techniques.
- Documenter les changements d'architecture, d'API et de base de données.
- Supprimer les informations obsolètes.
- Rédiger une documentation accessible, structurée et facile à maintenir.
- Éviter la duplication des informations entre plusieurs documents.
- Vérifier la cohérence entre le code, les commentaires, les index et la documentation.
- Considérer une modification comme incomplète si sa documentation nécessite une mise à jour non effectuée.

## 7. Dépendances et sécurité

- Utiliser exclusivement des dépendances open source.
- Vérifier les licences avant d'intégrer du code ou une dépendance externe.
- Privilégier les dépendances maintenues et documentées.
- Ne pas ajouter de dépendance si une solution native simple existe.
- Ne jamais intégrer de secrets, mots de passe ou clés API dans le code.
- Valider les entrées externes et gérer explicitement les erreurs.
- Ne pas désactiver les mécanismes de sécurité pour contourner un problème.

## 8. Tests et validation

- Ajouter ou actualiser les tests correspondant aux modifications.
- Privilégier les tests simples, reproductibles et maintenables.
- Exécuter les tests pertinents.
- Vérifier les erreurs, les régressions et la compatibilité.
- Ne jamais supprimer ou désactiver un test pour masquer un problème.
- Ne jamais déclarer un test réussi sans l'avoir exécuté.
- Signaler les validations impossibles à effectuer.

## 9. Vérification avant finalisation

Avant de terminer une intervention, vérifier :

- [ ] Périmètre de la demande respecté.
- [ ] Code simple, lisible et maintenable.
- [ ] Code, sources et dépendances open source.
- [ ] Commentaires pertinents et actualisés.
- [ ] Documentation mise à jour.
- [ ] Index `.index/FILES.md` actualisé si nécessaire.
- [ ] Index `.index/tags` régénéré si nécessaire.
- [ ] Tests pertinents exécutés.
- [ ] Absence de modifications inutiles.
- [ ] Limitations et problèmes éventuels signalés.

## 10. Compte rendu

Présenter uniquement les informations utiles :

- Modifications réalisées.
- Documentation et index actualisés.
- Résultats des tests.
- Problèmes, limitations ou décisions techniques éventuelles.

Ne pas détailler inutilement le processus de réflexion ni reproduire le code déjà présent dans les fichiers.