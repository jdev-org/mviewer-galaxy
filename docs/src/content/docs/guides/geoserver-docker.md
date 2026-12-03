---
title: "GeoServer et PostGIS avec Docker"
description: "Utiliser l’image officielle GeoServer avec des extensions montées et une base PostGIS locale ou existante."
sidebar:
  order: 2
---

Ce guide décrit la préparation de GeoServer avec Docker, puis sa connexion à
PostGIS et Keycloak. La base de données peut fonctionner dans la même composition
ou sur un serveur existant ; les sections suivantes précisent les réglages
propres à chaque cas.

## Préparer les accès avant le démarrage

Depuis la racine du dépôt, créer les fichiers locaux à partir des modèles s’ils
n’existent pas encore. Conserver les fichiers déjà personnalisés :

```bash
cp -n docker/.envs-geoserver.example docker/.envs-geoserver
cp -n docker/.envs-geoserver-oidc.example docker/.envs-geoserver-oidc
cp -n docker/.envs-postgres.example docker/.envs-postgres
```

Dans `.envs-geoserver`, renseigner `GEOSERVER_ADMIN_USER` et
`GEOSERVER_ADMIN_PASSWORD` avec les accès administrateur souhaités. Sur une
installation vierge, renseigner également `GEOSERVER_BOOTSTRAP_ADMIN_USER=admin`
et `GEOSERVER_BOOTSTRAP_ADMIN_PASSWORD=geoserver`, les accès initiaux officiels.
Sur un serveur existant, utiliser les accès actuels. Les tâches OIDC et PostGIS
peuvent ainsi fonctionner avant le remplacement du compte initial ; elles ne
créent pas le nouvel administrateur. La procédure dédiée ci-dessous le fait
après le démarrage de GeoServer.

Renseigner aussi le secret client dans `.envs-geoserver-oidc` et les accès
`GALAXY_*` dans `.envs-postgres`. Pour une base locale, renseigner en plus
`POSTGRES_PASSWORD`. Les fichiers locaux sont ignorés par Git.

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

Déposer les JAR des extensions et de leurs dépendances directement dans le dossier
choisi, sans sous-dossier ; le chemin par défaut est `docker/geoserver/extensions/`.
Chaque extension doit correspondre exactement à la version de l’image. Pour
retrouver la sélection native, consulter `ansible/group_vars/all/geoserver_extensions.yml` :
le montage Docker charge les JAR effectivement présents dans le dossier. Pour
utiliser la sortie WFS DXF sans WPS, écarter `gs-dxf-wps-*.jar`, comme dans la
sélection Ansible.

GeoServer lit ce montage en lecture seule avec `INSTALL_EXTENSIONS=false`.
Avant son démarrage, le service de préparation écrit les JAR `sec-oidc` et leurs
dépendances dans le dossier ; les autres extensions restent à fournir dans le
montage. Pour utiliser un volume Docker, définir
`GEOSERVER_EXTENSIONS_PATH=geoserver_extensions`, puis alimenter le volume déclaré
par la composition avec les JAR souhaités.

Si une extension nécessite les outils natifs GDAL, choisir la variante officielle
`-gdal` adaptée à la version de GeoServer, car les JAR seuls ne fournissent pas
ces outils.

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
cp -n docker/.envs-postgres.example docker/.envs-postgres
```

Configurer la base, son administrateur propriétaire et les deux mots de passe
dans le fichier copié, ignoré par Git :

| Paramètre | Usage |
|---|---|
| `POSTGRES_PASSWORD` | Mot de passe de l’administrateur du cluster `postgres`. |
| `GALAXY_PASSWORD` | Mot de passe du compte applicatif ; utiliser aussi cette valeur pour `postgres_password` dans le Vault. |
| `GALAXY_DATABASE` | Base créée au déploiement, `donneessig` par défaut. |
| `GALAXY_USERNAME` | Administrateur propriétaire de la base, `usersig` par défaut ; distinct de `postgres`. |

Si vous utilisiez `POSTGRES_DB` et `POSTGRES_USER` dans `.env.docker`, reporter
leurs valeurs dans `GALAXY_DATABASE` et `GALAXY_USERNAME` dans `.envs-postgres`.

Le script d’initialisation crée le compte propriétaire sans droits de superutilisateur,
sa base et l’extension PostGIS. Il s’exécute uniquement sur un volume neuf.
Modifier les variables ne change pas les accès d’une base déjà initialisée.

### Accès réseau

Configurer les variables réseau dans `docker/.envs-postgres` :

```dotenv
POSTGRES_LISTEN_ADDRESSES=*
POSTGRES_ALLOWED_CLIENTS=samenet
```

Ces deux paramètres règlent des aspects complémentaires de l’accès réseau :

| Paramètre | Valeur par défaut | Usage |
|---|---|---|
| `POSTGRES_LISTEN_ADDRESSES` | `*` | Interfaces du conteneur sur lesquelles PostgreSQL écoute (`listen_addresses` dans `postgresql.conf`). Conserver `*` pour l’accès de GeoServer par Docker, ou fournir des IP locales séparées par des virgules, comme `127.0.0.1,::1`. |
| `POSTGRES_ALLOWED_CLIENTS` | `samenet` | IP ou réseaux CIDR des clients autorisés dans `pg_hba.conf`, séparés par des virgules ou des espaces. |

Pour autoriser des clients précis, adapter par exemple cette liste à vos réseaux,
dont celui de GeoServer dans Docker :

```dotenv
POSTGRES_ALLOWED_CLIENTS=172.18.0.0/16,192.168.1.20,2001:db8::/64
```

Les IP clientes se placent dans `POSTGRES_ALLOWED_CLIENTS`. La valeur `samenet`
autorise les réseaux directement connectés et `samehost` les adresses du serveur
lui-même. Une valeur vide limite les connexions TCP aux adresses de boucle locale ;
les autres clients sont refusés.
Les connexions TCP autorisées nécessitent un mot de passe avec `scram-sha-256` ;
l’administration locale par socket utilise `peer`. Ces règles réseau s’appliquent
à toutes les bases et tous les comptes.

Le script de démarrage génère `/etc/galaxy-postgres/pg_hba.conf` et
`/etc/galaxy-postgres/postgresql.conf`. Ce dernier inclut la configuration
existante du cluster et définit les interfaces d’écoute et le fichier HBA.
Ces fichiers sont régénérés à chaque démarrage, y compris avec un volume existant.
Après modification des variables, recréer le conteneur pour charger son nouvel
environnement :

```bash
docker compose --env-file docker/.env.docker -f docker/docker-compose.yml \
  --profile postgres up -d --no-deps --force-recreate postgres
```

Aucun port SQL n’est publié sur l’hôte. Ajouter une IP cliente ne suffit donc
pas à rendre PostgreSQL accessible depuis un réseau externe.

Si Compose affiche `Skipped: optional dependency "postgres" failed to start`,
consulter les journaux du service `postgres`. L’erreur `superuser password is not specified` signifie que `POSTGRES_PASSWORD` n’est pas renseigné ; vérifier la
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

Pour raccorder GeoServer à une base existante, démarrer avec `--profile geoserver`
et sans `--profile postgres`. Préparer une base PostgreSQL avec PostGIS et un
compte disposant des droits nécessaires ; le conteneur PostgreSQL local n’est
alors pas requis.

Dans `docker/.envs-geoserver`, renseigner
`GEOSERVER_POSTGIS_HOST` avec l’adresse accessible **depuis le conteneur GeoServer**,
puis adapter `GEOSERVER_POSTGIS_PORT`. Renseigner la base, le compte et son mot
de passe avec `GALAXY_DATABASE`, `GALAXY_USERNAME` et `GALAXY_PASSWORD` dans
`docker/.envs-postgres`, également chargé lorsque le profil `postgres` est absent. Si la base se trouve sur l’hôte Docker,
utiliser `host.docker.internal`, car `127.0.0.1` désigne le conteneur GeoServer
lui-même. Configurer également les interfaces PostgreSQL et `pg_hba.conf` pour
autoriser le réseau Docker.

Si le service `postgres` fonctionne déjà dans Docker, l’arrêter explicitement
avant de passer à la base externe : retirer son profil ne l’arrête pas.

## Keycloak et OIDC par défaut

GeoServer 3 utilise le connecteur `sec-oidc`, qui remplace l’ancien adaptateur
`sec-keycloak`. Le profil `geoserver` démarre deux tâches ponctuelles avec la
même image officielle :

| Service | Rôle |
|---|---|
| `geoserver-extensions` | Télécharge l’archive de l’extension correspondant à la version de l’image, extrait ses JAR dans le dossier/volume des extensions et conserve leurs empreintes. |
| `geoserver-oidc` | Configure le filtre `keycloak` et les chaînes `web`, `rest` et `default` par REST, après le démarrage de GeoServer et du proxy. |

Le serveur reste fourni par l’image officielle. Les extensions sont chargées
depuis le montage, sans construction d’une image personnalisée.

Avant le premier démarrage, copier `docker/.envs-geoserver-oidc.example` vers
`docker/.envs-geoserver-oidc` et renseigner le secret client. Le fichier est
ignoré par Git et chargé par Keycloak, la préparation des extensions et la tâche OIDC.

| Variable | Valeur locale ou rôle |
|---|---|
| `GEOSERVER_PUBLIC_URL` dans `.env.docker` | `http://localhost/geoserver` ; URL de base publique, commune aux liens et callbacks OIDC. |
| `GEOSERVER_OIDC_ENABLED` | `true` par défaut ; `false` désactive les deux tâches OIDC. |
| `GEOSERVER_OIDC_ISSUER` | `http://localhost/keycloak/realms/mviewer` ; adresse publique de Keycloak. |
| `GEOSERVER_OIDC_BACKEND_ISSUER` | `http://keycloak:8080/keycloak/realms/mviewer` ; adresse utilisée pour les jetons, les informations utilisateur et les clés de signature. |
| `GEOSERVER_OIDC_CLIENT_ID` | `geoserver`, distinct du client Studio. |
| `GEOSERVER_OIDC_CLIENT_SECRET` | Secret client aléatoire, injecté dans le realm local à l’import et utilisé par GeoServer. |
| `GEOSERVER_OIDC_FILTER_NAME` | `keycloak`, intégré au chemin du callback. |

Le realm local importe le client `geoserver` avec les callbacks suivants :

- Connexion : `http://localhost/geoserver/web/login/oauth2/code/keycloak__oidc` ; le realm accepte également un port HTTP local explicite.

- Retour après déconnexion : `http://localhost/geoserver/web/`.

Les rôles du realm sont ajoutés au claim `roles` des jetons : `ADMIN` devient
`ROLE_ADMINISTRATOR`, `USERS` devient `ROLE_USERS`. Le compte Keycloak `admin`
peut donc administrer GeoServer ; `john.doe` et `test` restent des utilisateurs
ordinaires. La connexion locale GeoServer et Basic Auth restent disponibles.
Les droits d’accès aux couches ne sont pas modifiés.

Démarrer les profils comme dans le [guide de démarrage](/mviewer-galaxy/guides/demarrage/),
puis ouvrir `http://localhost/geoserver/web/` et utiliser le bouton OpenID Connect.
Le point d’entrée direct est `/geoserver/web/oauth2/authorization/keycloak__oidc`.
Les deux tâches doivent terminer avec un code de sortie `0`.
Le filtre est créé lorsqu’il est absent ; une relance met à jour le filtre
existant en conservant son identifiant attribué par GeoServer.

Si le realm local a déjà été importé, ajouter le nouveau client dans Keycloak
ou recréer le conteneur de développement Keycloak pour réimporter le realm.
L’import au démarrage ignore un realm déjà présent.

Pour un Keycloak existant, créer le client avec ces mêmes paramètres, remplacer
les URL et le secret dans `.envs-geoserver-oidc`, puis omettre le profil `keycloak`.
Adapter aussi les callbacks Keycloak si le domaine, le port ou le nom du filtre
change. Les URL publiques doivent utiliser HTTPS lorsque le site est publié en HTTPS.
Avec une terminaison TLS sur un proxy, les échanges internes peuvent rester en
HTTP sur un réseau de confiance ; `GEOSERVER_OIDC_BACKEND_ISSUER` doit viser les
endpoints réellement accessibles depuis GeoServer. La validation des signatures
reste active dans les deux cas.

La tâche utilise le nouvel administrateur de `.envs-geoserver`. Lors de la toute
première installation, elle peut utiliser les accès du compte initial renseignés
dans ce fichier. Elle ne recrée pas ce compte s’il a été supprimé.

Pour relancer uniquement la configuration après modification des paramètres :

```bash
docker compose --env-file docker/.env.docker -f docker/docker-compose.yml \
  --profile geoserver up -d --no-deps --force-recreate geoserver-oidc
```

La préparation est liée à la version exacte de l’image. Pour changer de version,
préparer un dossier d’extensions adapté à cette nouvelle version plutôt que de
mélanger les anciennes et nouvelles dépendances.

Références : [migration vers sec-oidc](https://docs.geoserver.org/3.0.x/en/user/extensions/oidc/migrating/),
[configuration Keycloak](https://docs.geoserver.org/main/en/user/extensions/oidc/oauth2/keycloak/),
[variables d’import Keycloak](https://www.keycloak.org/server/importExport#_using_environment_variables_within_the_realm_configuration_files).

## Remplacer l’administrateur par défaut

La tâche dédiée `ansible/playbooks/geoserver_admin.yml` crée le nouveau compte,
lui attribue le rôle administrateur, vérifie ses accès REST, puis supprime
le compte initial et ses associations de rôles. Si les nouveaux accès ne sont
pas validés, le compte initial est conservé.

Dans `docker/.envs-geoserver`, préparé avant le démarrage, vérifier les paramètres :

| Variable | Usage |
|---|---|
| `GEOSERVER_REST_URL` | URL accessible depuis le poste de contrôle, `http://127.0.0.1:8080/geoserver` par défaut. |
| `GEOSERVER_ADMIN_USER` | Nouveau compte, `galaxy_admin` dans le modèle ; distinct de `admin`. |
| `GEOSERVER_ADMIN_PASSWORD` | Mot de passe du nouveau compte. |
| `GEOSERVER_BOOTSTRAP_ADMIN_USER` | Compte à supprimer, `admin` par défaut. |
| `GEOSERVER_BOOTSTRAP_ADMIN_PASSWORD` | Mot de passe actuel de l’ancien compte ; `geoserver` sur une distribution vierge officielle. |

Installer Ansible Core sur le poste de contrôle selon les
[prérequis Ansible](/mviewer-galaxy/guides/installation-ansible/#install-prerequisites),
puis exécuter depuis `ansible/` :

```bash
ansible-playbook playbooks/geoserver_admin.yml
```

Le fichier local est ignoré par Git. Il est lu par la tâche Ansible et par les
tâches Docker de configuration REST. Les comptes restent dans le catalogue
persistant ; la tâche peut être relancée et n’exige plus l’ancien mot de passe
une fois le remplacement terminé. Elle ne modifie pas PostgreSQL.

## Configurer le catalogue

### Connexion PostGIS automatique avec Docker

La tâche `geoserver-postgis` est lancée avec le profil `geoserver`, après que
GeoServer et le PostgreSQL local optionnel sont prêts. Elle crée ou met à jour
l’entrepôt `postgis` dans le workspace `donnessig`, en utilisant le propriétaire
de la base défini dans `docker/.envs-postgres` :

| Variable | Paramètre de connexion |
|---|---|
| `GALAXY_DATABASE` | Nom de la base créée. |
| `GALAXY_USERNAME` | Compte propriétaire de cette base, distinct du superutilisateur du cluster. |
| `GALAXY_PASSWORD` | Mot de passe du propriétaire. |

L’authentification REST utilise `GEOSERVER_ADMIN_USER` et
`GEOSERVER_ADMIN_PASSWORD` de `.envs-geoserver`. Si ces accès sont refusés lors
de la première installation, la tâche utilise les accès
`GEOSERVER_BOOTSTRAP_ADMIN_*` du même fichier. Elle ne crée ni ne supprime de
compte administrateur.

Les paramètres suivants peuvent être ajoutés dans `docker/.envs-geoserver` ;
le modèle voisin contient leurs valeurs par défaut :

| Variable | Valeur par défaut |
|---|---|
| `GEOSERVER_POSTGIS_ENABLED` | `true` ; mettre `false` pour désactiver la tâche. |
| `GEOSERVER_POSTGIS_REST_URL` | `http://geoserver:8080/geoserver`, accessible depuis le conteneur de configuration. |
| `GEOSERVER_WORKSPACE` | `donnessig`. |
| `GEOSERVER_DATASTORE` | `postgis`. |
| `GEOSERVER_POSTGIS_HOST` | `postgres`, accessible depuis GeoServer. |
| `GEOSERVER_POSTGIS_PORT` | `5432`. |
| `GEOSERVER_POSTGIS_SCHEMA` | `public`. |

En l’absence du service local `postgres`, la tâche ignore la connexion locale
par défaut. Pour une base existante, renseigner son adresse et son port ainsi
que ses accès `GALAXY_*`. PostgreSQL doit autoriser l’adresse cliente de GeoServer
dans ses règles réseau. La tâche liste les types disponibles pour vérifier la
connexion réelle à PostGIS, sans publier de couche. Un échec de connexion produit
un code de sortie non nul, sans afficher les mots de passe. Les workspaces et
entrepôts existants sont réutilisés, y compris lors des relances et changements
de mot de passe. Un workspace par défaut déjà défini est conservé.

Pour appliquer cette évolution à une stack déjà déployée, ou relancer après
modification des paramètres :

```bash
docker compose --env-file docker/.env.docker -f docker/docker-compose.yml \
  --profile geoserver --profile postgres up -d --no-deps --force-recreate geoserver-postgis
```

Cette commande suppose GeoServer et PostgreSQL déjà démarrés. Vérifier le résultat
avec `docker compose --env-file docker/.env.docker -f docker/docker-compose.yml logs geoserver-postgis` ;
une exécution réussie termine par `GeoServer PostGIS datastore configured and connection verified.`

Pour autoriser des cartes hébergées sur une autre origine à interroger GeoServer,
consulter le guide commun [CORS et accès à GeoServer](/mviewer-galaxy/guides/commun/cors/).
La publication en HTTPS est décrite dans [Reverse proxy et HTTPS](/mviewer-galaxy/guides/commun/https/).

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
