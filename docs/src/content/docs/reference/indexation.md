---
title: "Indexation des fichiers"
description: "Générer et consulter l’index local des symboles du dépôt avec Universal Ctags."
sidebar:
  order: 1
---

## Le dossier `.index`

Pour retrouver les définitions de symboles dans le code source, utiliser l’index
local du dossier `.index/`, à la racine du dépôt. Les étapes suivantes expliquent
comment le générer, le consulter et le tenir à jour.

| Élément | Rôle |
|---|---|
| `.index/tags` | Index des symboles reconnus par Universal Ctags : fonctions, classes, variables, identifiants, etc., selon le langage. |
| Lignes commençant par `!_TAG_` | Métadonnées de l’index : format, tri, outil et options de sortie. |
| Autres lignes | Nom du symbole, chemin du fichier et emplacement de sa définition, puis champs complémentaires éventuels. |

L’index permet de retrouver une définition sans parcourir chaque fichier.
Il reflète les sources au moment de sa génération et doit être régénéré après
une modification, un changement de branche ou une mise à jour du dépôt.

Ce dossier sert au développement local ; les applications Mviewer Galaxy ne
l’utilisent pas pour fonctionner. La recherche du site documentaire est indexée
séparément lors du build Astro.

## Générer l’index

Avant de générer l’index, vérifier que l’outil installé est bien **Universal Ctags** :

```bash
ctags --version
```

Si la sortie indique `Universal Ctags`, poursuivre depuis la racine du dépôt
pour créer le dossier et générer l’index :

```bash
mkdir -p .index
ctags -R --fields=+n --tag-relative=no \
  --exclude=.git \
  --exclude=.index \
  --exclude=node_modules \
  --exclude=dist \
  --exclude=resources \
  --exclude=secrets.yml \
  --exclude='.env*' \
  -f .index/tags .
```

| Option | Effet |
|---|---|
| `-R` | Parcourt les sous-dossiers pour les langages reconnus par Ctags. |
| `--fields=+n` | Ajoute le numéro de ligne de la définition au champ `line`. |
| `--tag-relative=no` | Conserve les chemins relatifs au dossier de lancement, ici la racine du dépôt. |
| `--exclude` | Écarte les métadonnées Git, l’index lui-même, les dépendances installées, les sorties de build, les données de déploiement et certains fichiers de configuration sensibles. Adapter les exclusions aux autres fichiers locaux. |
| `-f .index/tags` | Écrit l’index à cet emplacement et remplace le fichier existant. |

Les sources embarquées dans `mviewer/` et `catalogue/` restent incluses.
Ajouter par exemple `--exclude=mviewer` pour limiter l’index au reste du dépôt.

## Consulter l’index

Depuis la racine du dépôt, vérifier le début du fichier :

```bash
head -n 20 .index/tags
```

Rechercher ensuite un symbole, par exemple `main` :

```bash
rg -n '^main\t' .index/tags
```

Pour rechercher du texte dans les sources, utiliser directement `rg` : Ctags
indexe les définitions reconnues, pas toutes les occurrences du texte.

Dans Vim, indiquer l’emplacement de l’index depuis une session ouverte à la
racine du dépôt :

```vim
:set tags=.index/tags
:tag main
```

Remplacer `main` par le symbole recherché. `Ctrl-]` ouvre la définition du
symbole sous le curseur et `Ctrl-t` revient à la position précédente.

## Mettre à jour et conserver l’index localement

Après un ajout, une modification ou une suppression de fichiers, relancer la
commande de génération complète. Cette même commande permet de recréer le dossier
`.index/` s’il a été supprimé.

Dans ce dépôt, `.index/FILES.md` et `.index/tags` sont versionnés : leur mise à
jour apparaît dans `git diff` et peut accompagner les changements de sources.
Une entrée dans `.git/info/exclude` ne masque pas les modifications d’un fichier
déjà suivi. Pour un index strictement local, choisir un autre chemin, par exemple
`tags.local`, utiliser `-f tags.local` et ajouter `/tags.local` à `.git/info/exclude`.
Ne pas retirer les index du suivi Git pour cette configuration locale.
