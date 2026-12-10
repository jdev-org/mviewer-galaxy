# Docker : Mviewer, Mviewer Studio et GeoServer

La documentation détaillée se trouve dans le [site Astro Starlight](../docs/README.md).
Pour la consulter en local, depuis la racine du dépôt :

```bash
cd docs
npm ci
npm run dev
```

Ouvrir `http://localhost:4321`.

Utiliser Docker Compose 2.24.0 ou supérieur. Avant de construire Studio,
initialiser les sous-modules depuis la racine du dépôt avec
`git submodule update --init --recursive`. Les commandes suivantes ne nécessitent
pas Ansible, sauf la procédure dédiée de remplacement de l’administrateur GeoServer.

## Démarrer la stack

Ces commandes s'exécutent depuis la racine du dépôt après configuration de
`docker/.env.docker` et des fichiers `.envs-*` à la racine de `docker/`.

Avant de démarrer le profil `geoserver`, préparer `.envs-geoserver` et ses accès
REST actuels ou de bootstrap, puis renseigner le répertoire ou volume des extensions selon le
[guide GeoServer et PostGIS](../docs/src/content/docs/guides/geoserver-docker.md).
Ce guide décrit aussi le profil `postgres` pour créer une base PostgreSQL/PostGIS,
ou le raccordement à une base existante, et la configuration du catalogue par REST.

Pour le profil `postgres`, copier `docker/.envs-postgres.example` vers
`docker/.envs-postgres`, puis renseigner `GALAXY_DATABASE` (nom de la base),
`GALAXY_USERNAME` (administrateur propriétaire), `GALAXY_PASSWORD` et
`POSTGRES_PASSWORD` (administrateur du cluster). Au premier déploiement sur un
volume neuf, la base, son propriétaire et l’extension PostGIS sont créés
automatiquement. Le propriétaire n’a pas les droits de superutilisateur.
Les changements de ces variables ne modifient pas un volume déjà initialisé.

Dans le même fichier, `POSTGRES_LISTEN_ADDRESSES=*` définit les interfaces d’écoute
du conteneur et `POSTGRES_ALLOWED_CLIENTS=samenet` les clients autorisés dans
`pg_hba.conf`. Cette dernière variable accepte des IP et réseaux CIDR séparés par
des virgules ou des espaces. Les fichiers réseau sont régénérés à chaque démarrage,
y compris sur un volume existant. Après modification, recréer le conteneur avec
`docker compose --env-file docker/.env.docker -f docker/docker-compose.yml --profile postgres up -d --no-deps --force-recreate postgres`.
Le [guide réseau PostgreSQL](../docs/src/content/docs/guides/geoserver-docker.md#accès-réseau)
précise les valeurs et leur effet.

Après le déploiement, la tâche `geoserver-postgis` du profil `geoserver` crée ou
met à jour l’entrepôt `postgis` dans le workspace `donnessig`. Elle utilise la
base, le propriétaire et le mot de passe `GALAXY_*` de `.envs-postgres`, puis
vérifie la connexion réelle. Les accès REST sont lus dans `.envs-geoserver`.
La tâche ignore la connexion locale si le service `postgres` est absent.
Les paramètres et la commande de relance sont dans le
[guide du catalogue](../docs/src/content/docs/guides/geoserver-docker.md#connexion-postgis-automatique-avec-docker).

Le profil `geoserver` active aussi la préparation des JAR `sec-oidc` et la
configuration REST de Keycloak/OIDC. Avant le premier lancement, copier
`.envs-geoserver-oidc.example` vers `.envs-geoserver-oidc` et y renseigner
`GEOSERVER_OIDC_CLIENT_SECRET`. Ce secret est partagé avec le client `geoserver`
du realm local par substitution de variable à l’import. Le fichier local est
ignoré par Git.

L’URL publique GeoServer se définit par `GEOSERVER_PUBLIC_URL` dans `.env.docker`.
Le filtre conserve les accès locaux et configure les rôles Keycloak `ADMIN`
et `USERS`. Le détail et le cas d’un Keycloak existant sont dans le
[guide GeoServer](../docs/src/content/docs/guides/geoserver-docker.md#keycloak-et-oidc-par-défaut).

Le remplacement du compte GeoServer `admin` est une tâche dédiée : renseigner
`docker/.envs-geoserver` à partir du modèle voisin, puis lancer depuis `ansible/`
`ansible-playbook playbooks/geoserver_admin.yml`. Le nouveau compte est créé et
ses accès sont validés avant la suppression de l’ancien.

`COMPOSE_PROFILES` est vide dans le fichier fourni : Mviewer et nginx démarrent
sans profil. Les autres services sont activés par des
profils indépendants et cumulables :

| Installation souhaitée | Profils |
|---|---|
| Keycloak + GeoServer + PostgreSQL/PostGIS locaux | `keycloak,geoserver,postgres` |
| GeoServer + PostgreSQL/PostGIS locaux, Keycloak existant | `geoserver,postgres` |
| Keycloak local, GeoServer et PostgreSQL existants | `keycloak` |
| Tous les services complémentaires existants | Aucun |
| Ajouter Mviewer Studio à l’un des cas ci-dessus | Ajouter `studio` |

Exemple avec les trois services locaux :

```bash
docker compose --env-file docker/.env.docker -f docker/docker-compose.yml --profile keycloak --profile geoserver --profile postgres up -d
```

Avec GeoServer et PostgreSQL locaux, Keycloak existant et Studio activé :

```bash
docker compose --env-file docker/.env.docker -f docker/docker-compose.yml --profile geoserver --profile postgres --profile studio up -d --build
```

Les mêmes listes peuvent être définies par `COMPOSE_PROFILES` dans
`docker/.env.docker`. Configurer Authlib dans `.envs-mviewerstudio` uniquement
si Studio est activé. Les services existants conservent leurs propres URL et
accès : issuer Keycloak dans Authlib, URL GeoServer dans les cartes et Studio,
connexion PostgreSQL dans le catalogue GeoServer.

L’URL `/` mène à `/mviewer/`. Les routes locales `/mviewerstudio/`, `/geoserver/`
et `/keycloak/` nécessitent leurs profils respectifs ; elles ne sont pas reliées
automatiquement aux services existants. Pour retirer un service déjà lancé,
l’arrêter explicitement : changer de profil ne l’arrête pas.

## Vérifier PostgreSQL et la connexion GeoServer

Avec Docker accessible et les images `postgis/postgis:17-3.7` et
`docker.osgeo.org/geoserver:3.0.2` disponibles localement,
lancer depuis la racine du dépôt :

```bash
python3 -m unittest discover -s docker/tests -v
```

Les tests utilisent des conteneurs et volumes temporaires pour vérifier la
création d’une base personnalisée, son propriétaire, PostGIS, le redémarrage et
les règles réseau sur un volume neuf ou existant. Ils vérifient aussi la création
et la mise à jour de l’entrepôt GeoServer, sa connexion avec le propriétaire de
la base et les erreurs d’accès.

Les réglages du reverse proxy externe et la surcharge facultative
`docker-compose.proxy.example.yml` sont décrits dans le
[guide commun HTTPS](../docs/src/content/docs/guides/commun/https.md).

## Guides

| Sujet | Source Markdown |
|---|---|
| Démarrage | [Guide](../docs/src/content/docs/guides/demarrage.md) |
| GeoServer et PostGIS | [Guide](../docs/src/content/docs/guides/geoserver-docker.md) |
| Keycloak local | [Guide](../docs/src/content/docs/guides/authentification/keycloak/local.md) |
| Keycloak distant | [Guide](../docs/src/content/docs/guides/authentification/keycloak/distant.md) |
| Adapter à son environnement | [Guide](../docs/src/content/docs/guides/environnement.md) |
| Volumes et exploitation | [Guide](../docs/src/content/docs/guides/exploitation.md) |
| Reverse proxy et HTTPS | [Guide](../docs/src/content/docs/guides/commun/https.md) |
| Dépannage | [Guide](../docs/src/content/docs/guides/depannage.md) |
| Cookies et confidentialité | [Référence](../docs/src/content/docs/reference/cookies.md) |

### URL Mviewer du template front auxiliaire

Pour rendre `mviewerstudio/templates/config.json.template` avec
`mviewerstudio/render_config.py`, définir `MVIEWER_PUBLIC_URL` avec un slash final,
par exemple `https://cartes.example.org/mviewer/`. Cette variable alimente
`mviewer_instance` et la base de `publish_url` ; son défaut reste `/mviewer/`.
Ce rendu auxiliaire n'est pas exécuté automatiquement par le service Compose
Studio, qui utilise son propre Dockerfile dans le sous-module.
