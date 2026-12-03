# mviewer-galaxy

Environnement d'intégration de Mviewer et Mviewer Studio, avec authentification
OIDC gérée par Authlib et Keycloak.

## Organisation

- `home/` : page d’accueil et ressources spécifiques.
- `header/` : en-tête et thème partagés.
- `catalogue/` : catalogue des cartes et favoris.
- `mviewer/` : sous-module Mviewer.
- `mviewerstudio/` : sous-module Mviewer Studio, utilisé pour construire l'image Docker.
- [docs/](docs/README.md) : site de documentation Astro Starlight.
- [docker/](docker/README.md) : accès rapide à la composition et aux guides.
- [ansible/](ansible/README.md) : installation native Debian/Ubuntu avec nginx et systemd.
- `resources/keycloak/mviewer-realm.json` : realm de test importé par le Keycloak local.
- `resources/mviewer/` : dossiers partagés entre Studio, Mviewer et nginx.

## Démarrage

Configurer `docker/.env.docker` et les fichiers `.envs-*` à la racine de `docker/` selon le
[guide Docker](docker/README.md).
Le fichier fourni laisse `COMPOSE_PROFILES` vide : seuls Mviewer et nginx
démarrent sans profil. Les profils `keycloak`, `geoserver`,
`postgres` et `studio` activent les services locaux correspondants.
Les [combinaisons de profils](docker/README.md#démarrer-la-stack) couvrent les
services locaux ou existants ; Studio peut être ajouté à chaque combinaison.
Le guide explique la différence entre `env_file` (variables des conteneurs)
et `--env-file` (paramètres Compose), ainsi que le chargement de `.envs-proxy`
pour configurer le port publié.
Toutes les commandes ci-dessous s'exécutent depuis la racine du dépôt.

Avec les services complémentaires existants, démarrer Mviewer et nginx :

```bash
docker compose --env-file docker/.env.docker -f docker/docker-compose.yml up -d
```

Avec Keycloak, GeoServer et PostgreSQL/PostGIS locaux :

```bash
docker compose --env-file docker/.env.docker -f docker/docker-compose.yml --profile keycloak --profile geoserver --profile postgres up -d
```

Pour ajouter Studio, ajouter `--profile studio` avant `up` et `--build` après.
Configurer alors les URL et identifiants Authlib dans `docker/.envs-mviewerstudio`.
Pour GeoServer et PostgreSQL locaux, préparer les extensions et les mots de passe
selon le [guide GeoServer et PostGIS](docs/src/content/docs/guides/geoserver-docker.md).

## Installation native avec Ansible

Le [guide Ansible](ansible/README.md) décrit l’installation de PostgreSQL/PostGIS,
GeoServer, Mviewer, Studio et nginx avec systemd.

Les variables se trouvent dans `ansible/group_vars/all/` : `common.yml` pour les
paramètres partagés et un fichier par application. Les adaptations du site se
chargent avec `-e @site.yml`. Les secrets sont regroupés dans un Vault, préparé
à partir de `ansible/secrets.example.yml`, chiffré puis chargé avec
`-e @secrets.vault.yml --ask-vault-pass` depuis `ansible/`.

## Accès

- [Mviewer Studio](http://localhost/mviewerstudio/) avec le profil `studio`.
- [Mviewer](http://localhost/mviewer/)
- [GeoServer](http://localhost/geoserver/web/) avec le profil `geoserver`.
- [Administration Keycloak locale](http://localhost/keycloak/admin/) avec le profil `keycloak`.

Studio utilise le callback `/mviewerstudio/auth/callback`.
Le [guide Docker](docker/README.md) détaille les variables obligatoires,
les comptes locaux, les volumes et l'exploitation.

## Documentation locale

```bash
cd docs
npm ci
npm run dev
```

Ouvrir `http://localhost:4321`. Les guides couvrent le démarrage, Keycloak local
et distant, les variables, les volumes et le dépannage.
