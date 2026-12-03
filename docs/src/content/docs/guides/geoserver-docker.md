---
title: "GeoServer et PostGIS avec Docker"
description: "Utiliser l’image officielle GeoServer avec des extensions montées et une base PostGIS locale ou existante."
sidebar:
  order: 2
---

## Configurer l’image officielle et les extensions

La composition utilise `docker.osgeo.org/geoserver:3.0.2`. Les extensions sont
fournies sous forme de fichiers JAR dans le répertoire monté sur
`/opt/additional_libs`, suivant les [instructions officielles](https://github.com/geoserver/docker#how-to-install-additional-extensions-from-local-folder).
L’image copie ces JAR dans ses bibliothèques au démarrage.

Renseigner `docker/.env.docker` :

```dotenv
GEOSERVER_IMAGE=docker.osgeo.org/geoserver:3.0.2
GEOSERVER_HTTP_PORT=8080
GEOSERVER_EXTENSIONS_PATH=./geoserver/extensions
```

| Paramètre | Usage |
|---|---|
| `GEOSERVER_IMAGE` | Image officielle et version de GeoServer. |
| `GEOSERVER_HTTP_PORT` | Port REST publié sur `127.0.0.1`, accessible depuis le poste Docker. |
| `GEOSERVER_EXTENSIONS_PATH` | Dossier des JAR, relatif à `docker/` ou absolu, ou volume nommé `geoserver_extensions`. |

- Déposer les JAR des extensions et de leurs dépendances directement dans le dossier choisi, sans sous-dossier. Le dossier par défaut est `docker/geoserver/extensions/`.

- Utiliser des extensions correspondant exactement à la version de l’image. Pour retrouver la sélection native, consulter `ansible/group_vars/all/geoserver_extensions.yml` ; le montage Docker charge les JAR effectivement présents dans le dossier.

- Pour DXF sans WPS, conserver la sortie WFS et écarter `gs-dxf-wps-*.jar`, comme dans la sélection Ansible.

- Le montage est en lecture seule et `INSTALL_EXTENSIONS=false` : les bibliothèques sont fournies par le montage. Un dossier vide démarre GeoServer sans extension supplémentaire.

- Pour utiliser un volume Docker, définir `GEOSERVER_EXTENSIONS_PATH=geoserver_extensions` et alimenter le volume déclaré par la composition avec les JAR souhaités.

- Pour des extensions nécessitant les outils natifs GDAL, choisir la variante officielle `-gdal` adaptée à la version de GeoServer ; les JAR seuls ne fournissent pas ces outils.

Après ajout, remplacement ou retrait de JAR, recréer le conteneur pour repartir
des bibliothèques de l’image et du contenu actuel du montage :

```bash
docker compose --env-file docker/.env.docker -f docker/docker-compose.yml \
  up -d --no-deps --force-recreate geoserver
```

Le catalogue reste dans le volume `geoserver_data`, monté sur
`/opt/geoserver_data`. `SKIP_DEMO_DATA=true` initialise le service sans données
de démonstration. La composition conserve le contrôle de santé de l’image officielle.

## Utiliser le PostgreSQL/PostGIS de la composition

Le profil `postgres` ajoute PostgreSQL 17 et PostGIS 3.7. Le service reste
accessible sur le réseau Docker, sans publier de port SQL sur l’hôte.

```bash
cp docker/.envs-postgres.example docker/.envs-postgres
```

Renseigner les deux mots de passe dans le fichier copié, ignoré par Git :

| Paramètre | Usage |
|---|---|
| `POSTGRES_PASSWORD` | Mot de passe de l’administrateur du cluster `postgres`. |
| `GALAXY_PASSWORD` | Mot de passe du compte applicatif ; utiliser aussi cette valeur pour `postgres_password` dans le Vault. |
| `POSTGRES_DB` dans `docker/.env.docker` | Base applicative, `donneessig` par défaut. |
| `POSTGRES_USER` dans `docker/.env.docker` | Compte applicatif propriétaire de la base, `usersig` par défaut ; distinct de `postgres`. |

Le script d’initialisation crée le compte applicatif sans droits de superutilisateur,
sa base et l’extension PostGIS. Il s’exécute uniquement sur un volume neuf.
Modifier les variables ne change pas les accès d’une base déjà initialisée.

Si Compose affiche `Skipped: optional dependency "postgres" failed to start`,
consulter les journaux du service `postgres`. L’erreur `superuser password is not
specified` signifie que `POSTGRES_PASSWORD` n’est pas renseigné ; vérifier la
présence de `docker/.envs-postgres` et renseigner les deux mots de passe,
puis recréer le conteneur sans supprimer son volume :

```bash
docker compose --env-file docker/.env.docker -f docker/docker-compose.yml \
  --profile postgres up -d --no-deps --force-recreate postgres
```

Avec Keycloak local :

```bash
docker compose --env-file docker/.env.docker -f docker/docker-compose.yml \
  --profile geoserver --profile postgres --profile keycloak up -d
```

Avec Keycloak existant, conserver `--profile geoserver --profile postgres` et
retirer `--profile keycloak`. Ajouter `--profile studio` avant `up` et `--build`
après pour inclure Mviewer Studio.

## Utiliser une base existante

- Démarrer avec `--profile geoserver` et sans `--profile postgres` ; le conteneur PostgreSQL n’est alors pas requis.

- Préparer une base PostgreSQL avec PostGIS et un compte disposant des droits nécessaires.

- Dans le fichier de configuration du catalogue ci-dessous, renseigner `geoserver_postgres_host` avec l’adresse accessible **depuis le conteneur GeoServer**, puis adapter port, base et compte.

- Pour une base sur l’hôte Docker, utiliser `host.docker.internal` ; `127.0.0.1` désigne le conteneur GeoServer lui-même. Configurer les interfaces PostgreSQL et `pg_hba.conf` pour autoriser le réseau Docker.

- Pour passer d’un PostgreSQL Docker déjà démarré à une base externe, arrêter explicitement le service `postgres` ; retirer le profil ne l’arrête pas.

## Remplacer l’administrateur par défaut

La tâche dédiée `ansible/playbooks/geoserver_admin.yml` crée le nouveau compte,
lui attribue le rôle administrateur, vérifie ses accès REST, puis supprime
le compte initial et ses associations de rôles. Si les nouveaux accès ne sont
pas validés, le compte initial est conservé.

Créer `docker/.envs-geoserver` à partir de `docker/.envs-geoserver.example` :

| Variable | Usage |
|---|---|
| `GEOSERVER_REST_URL` | URL accessible depuis le poste de contrôle, `http://127.0.0.1:8080/geoserver` par défaut. |
| `GEOSERVER_ADMIN_USER` | Nouveau compte, `galaxy_admin` dans le modèle ; distinct de `admin`. |
| `GEOSERVER_ADMIN_PASSWORD` | Mot de passe du nouveau compte. |
| `GEOSERVER_BOOTSTRAP_ADMIN_USER` | Compte à supprimer, `admin` par défaut. |
| `GEOSERVER_BOOTSTRAP_ADMIN_PASSWORD` | Mot de passe actuel de l’ancien compte ; `geoserver` sur une distribution vierge officielle. |

Depuis `ansible/` :

```bash
ansible-playbook playbooks/geoserver_admin.yml
```

Le fichier local est ignoré par Git. Il est lu par la tâche Ansible et n’est pas
injecté au démarrage du conteneur. Les comptes restent dans le catalogue
persistant ; la tâche peut être relancée et n’exige plus l’ancien mot de passe
une fois le remplacement terminé. Elle ne modifie pas PostgreSQL.

## Configurer le catalogue

Après démarrage, utiliser les mêmes modules REST Ansible que l’installation
native pour configurer le workspace par défaut `donnessig` et l’entrepôt `postgis` :

```bash
cp docker/geoserver/site.example.yml docker/geoserver/site.yml
```

| Paramètre de `site.yml` | Valeur à adapter |
|---|---|
| `geoserver_rest_url` | URL vue depuis le poste de contrôle, `http://127.0.0.1:8080/geoserver` par défaut. Adapter si le port Docker change. |
| `geoserver_postgres_host` | `postgres` pour le profil local, adresse de la base pour un serveur existant. |
| `geoserver_postgres_port` | `5432` par défaut, port du serveur SQL vu depuis GeoServer. |
| `postgres_database`, `postgres_username` | Même base et même compte que ceux créés ou fournis. |
| `geoserver_manage_admin` | `true` pour créer le nouvel administrateur du Vault et retirer le compte initial après vérification. |
| `geoserver_catalog_state_file` | Fichier d’état sur le poste de contrôle ; le chemin d’exemple est ignoré par Git. |

Créer le Vault selon le [guide Ansible](/mviewer-galaxy/guides/installation-ansible/#install-secrets).
Y renseigner `postgres_password`, `geoserver_admin_username` et
`geoserver_admin_password`. Pour remplacer l’administrateur initial, ajouter
`geoserver_bootstrap_admin_password` et choisir un nouveau nom distinct de `admin`.
Une distribution vierge utilise initialement `admin` / `geoserver`.
Si la tâche dédiée ci-dessus a déjà remplacé ce compte, utiliser dans le Vault
le nom et le mot de passe renseignés dans `docker/.envs-geoserver` et conserver
`geoserver_manage_admin: false` pour configurer uniquement le catalogue.

Depuis `ansible/`, avec le chemin de votre Vault :

```bash
ansible-playbook playbooks/configure_geoserver.yml \
  -e @../docker/geoserver/site.yml -e @secrets.vault.yml --ask-vault-pass
```

Ce playbook configure uniquement GeoServer par REST ; il ne crée pas de service
systemd et ne modifie pas le serveur PostgreSQL. Il peut être relancé après une
modification des accès ou du catalogue.

## Vérifier et conserver les données

- Ouvrir `http://localhost/geoserver/web/` via nginx, en adaptant le port public si nécessaire.

- Vérifier le workspace, la connexion PostGIS et la liste des modules dans l’administration GeoServer.

- Consulter les journaux avec `docker compose --env-file docker/.env.docker -f docker/docker-compose.yml logs --tail 100 geoserver postgres`.

| Volume nommé | Contenu |
|---|---|
| `geoserver_data` | Catalogue, sécurité, styles, données et journaux applicatifs GeoServer. |
| `geoserver_extensions` | JAR supplémentaires si ce volume est sélectionné comme source du montage. |
| `postgres_data` | Cluster PostgreSQL du profil local. |

Les volumes sont conservés par `docker compose down`. L’option `down -v` les
supprime. Sauvegarder les données avant de changer de version PostgreSQL ou
GeoServer ; changer d’image ne migre pas automatiquement les données.

Références : [GeoServer Docker](https://docs.geoserver.org/3.0.x/en/user/installation/docker/),
[configuration de l’image officielle](https://github.com/geoserver/docker#readme),
[image PostGIS](https://github.com/postgis/docker-postgis).
