---
title: "Démarrage"
description: "Préparer la configuration et démarrer les services Docker."
sidebar:
  order: 1
---

## Préparer le dépôt

Ce guide accompagne le premier démarrage avec Docker, de la préparation des
fichiers de configuration à l’ouverture des applications. Pour installer les
services directement sur un serveur avec systemd, PostgreSQL/PostGIS et GeoServer,
suivre le [guide Ansible](/mviewer-galaxy/guides/installation-ansible/).

Utiliser Docker Engine, Git et Docker Compose **2.24.0 ou supérieur** : les fichiers
d’environnement optionnels nécessitent cette version de Compose. Depuis la racine
d’une copie du dépôt, initialiser les sous-modules avant de construire Studio :

```bash
git submodule update --init --recursive
```

Les dossiers `mviewer/` et `mviewerstudio/` fournissent les applications ; Studio
est construit depuis `mviewerstudio/docker/Dockerfile`.

Préparer ensuite les fichiers de configuration en fonction des services à activer :

| Fichier | Usage |
|---|---|
| `docker/.env.docker` | Port publié et UID/GID |
| `docker/.envs-proxy` | Nom nginx et préfixe Studio |
| `docker/.envs-mviewerstudio` | Authlib, session et chemins applicatifs |
| `docker/.envs-keycloak` | Serveur Keycloak local |
| `docker/.envs-postgres` | Base et identifiants PostGIS, à copier depuis le modèle pour une base locale ou externe |
| `docker/.envs-geoserver` | Accès REST administrateur et connexion PostGIS, à préparer avant le démarrage de GeoServer |
| `docker/.envs-geoserver-oidc` | Client Keycloak GeoServer et URL OIDC, à créer depuis le modèle puis renseigner |

## Choisir les profils

Le fichier `docker/.env.docker` fourni laisse `COMPOSE_PROFILES` vide : une
commande sans profil démarre uniquement Mviewer et nginx. Activer explicitement
les services supplémentaires avec `--profile` ou renseigner `COMPOSE_PROFILES`.

Mviewer et nginx constituent la base du déploiement et démarrent toujours.
Les profils `keycloak`, `geoserver`, `postgres` et `studio` permettent d’y ajouter
les services nécessaires ; ils sont indépendants et peuvent se combiner.

| Installation | Profils |
|---|---|
| Keycloak, GeoServer et PostgreSQL/PostGIS locaux | `keycloak,geoserver,postgres` |
| GeoServer et PostgreSQL/PostGIS locaux, Keycloak existant | `geoserver,postgres` |
| Keycloak local, GeoServer et PostgreSQL existants | `keycloak` |
| Keycloak, GeoServer et PostgreSQL existants | Aucun |
| Ajouter Mviewer Studio à l’un des cas | Ajouter `studio` |

Une fois les profils choisis, préparer les accès SQL et le secret OIDC si GeoServer
est hébergé localement, en suivant le [guide GeoServer et PostGIS](/mviewer-galaxy/guides/geoserver-docker/).
Le profil prépare automatiquement `sec-oidc` dans le montage et configure le
filtre Keycloak après le démarrage.

Si Studio est également activé, choisir son mode dans
[Authentification de Studio](/mviewer-galaxy/guides/commun/authentification-studio/). Pour OIDC, configurer Authlib pour le
[Keycloak local](/mviewer-galaxy/guides/authentification/keycloak/local/) ou
[existant](/mviewer-galaxy/guides/authentification/keycloak/distant/).

Pour les services existants, conserver leurs propres URL : renseigner l’issuer
Keycloak dans Authlib, les URL de services GeoServer dans les cartes et Studio,
et les accès SQL dans le catalogue GeoServer.

## Démarrer les services

Avec Keycloak, GeoServer et PostgreSQL/PostGIS locaux :

```bash
docker compose --env-file docker/.env.docker -f docker/docker-compose.yml \
  --profile keycloak --profile geoserver --profile postgres up -d
```

Avec GeoServer et PostgreSQL/PostGIS locaux et Keycloak existant :

```bash
docker compose --env-file docker/.env.docker -f docker/docker-compose.yml \
  --profile geoserver --profile postgres up -d
```

Avec Keycloak local et GeoServer/PostgreSQL existants :

```bash
docker compose --env-file docker/.env.docker -f docker/docker-compose.yml \
  --profile keycloak up -d
```

Pour ajouter Studio à chaque cas, ajouter `--profile studio` avant `up` et
`--build` après. Par exemple, avec les services existants :

```bash
docker compose --env-file docker/.env.docker -f docker/docker-compose.yml \
  --profile studio up -d --build
```

Il est aussi possible de définir `COMPOSE_PROFILES=keycloak,geoserver,postgres,studio`
dans `docker/.env.docker`, puis de lancer la commande sans les options `--profile`.

Lors d’un changement de profils, les conteneurs déjà actifs continuent à fonctionner.
Arrêter donc explicitement les services que l’on ne souhaite plus héberger localement.

## Ouvrir les applications

La racine `/` redirige vers `/mviewer/`. Les routes des services locaux désactivés
renvoient une erreur de proxy ; utiliser les URL propres aux services existants.

| Application | Adresse locale | Profil requis |
|---|---|---|
| Mviewer | [Ouvrir Mviewer](http://localhost/mviewer/) | Toujours actif |
| Studio | [Ouvrir Studio](http://localhost/mviewerstudio/) | `studio` |
| GeoServer | [Ouvrir GeoServer](http://localhost/geoserver/web/) | `geoserver` |
| Administration Keycloak | [Ouvrir la console](http://localhost/keycloak/admin/) | `keycloak` |

Ces URL correspondent au port HTTP `80`. Si le port change, adapter les URL
publiques ainsi que les redirections autorisées dans Keycloak. Pour publier le
site en HTTPS ou interroger GeoServer depuis une autre origine, poursuivre avec
les guides communs [Reverse proxy et HTTPS](/mviewer-galaxy/guides/commun/https/)
et [CORS et accès à GeoServer](/mviewer-galaxy/guides/commun/cors/).
