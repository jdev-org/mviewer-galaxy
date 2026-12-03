.github/workflows/docs.yml
.gitmodules
README.md : Présentation et démarrage Docker avec Mviewer permanent et services optionnels.
ansible/.gitignore
ansible/README.md : Installation native et tâches REST du catalogue et des administrateurs GeoServer.
ansible/ansible.cfg
ansible/group_vars/all/common.yml
ansible/group_vars/all/geoserver.yml
ansible/group_vars/all/geoserver_extensions.yml
ansible/group_vars/all/mviewer.yml
ansible/group_vars/all/mviewerstudio.yml
ansible/group_vars/all/nginx.yml
ansible/group_vars/all/postgres.yml
ansible/inventories/dev/hosts.ini
ansible/module_utils/galaxy_database.py
ansible/playbooks/configure_https.yml
ansible/playbooks/geoserver_extensions.yml
ansible/playbooks/install.yml
ansible/playbooks/prepare_geoserver.yml
ansible/playbooks/uninstall.yml
ansible/playbooks/update_apps.yml
ansible/playbooks/update_home.yml
ansible/playbooks/upgrade_mviewer.yml
ansible/roles/check/tasks/git.yml
ansible/roles/check/tasks/main.yml
ansible/roles/common/tasks/main.yml
ansible/roles/geoserver/handlers/main.yml
ansible/roles/geoserver/library/galaxy_geoserver.py
ansible/roles/geoserver/library/galaxy_geoserver_admin.py
ansible/roles/geoserver/tasks/distribution.yml
ansible/roles/geoserver/tasks/main.yml : Installation et configuration native du service GeoServer.
ansible/roles/geoserver/templates/geoserver.service.j2
ansible/roles/geoserver_extensions/library/galaxy_geoserver_bundle.py
ansible/roles/geoserver_extensions/library/galaxy_geoserver_extensions.py
ansible/roles/geoserver_extensions/tasks/inspect_bundle.yml
ansible/roles/geoserver_extensions/tasks/main.yml
ansible/roles/geoserver_extensions/tasks/prepare.yml
ansible/roles/geoserver_extensions/tasks/validate.yml
ansible/roles/logging/defaults/main.yml
ansible/roles/logging/tasks/main.yml
ansible/roles/logging/templates/application.logrotate.j2
ansible/roles/mviewer/tasks/main.yml
ansible/roles/mviewer/tasks/preserve_directory.yml
ansible/roles/mviewerstudio/handlers/main.yml
ansible/roles/mviewerstudio/tasks/main.yml
ansible/roles/mviewerstudio/templates/mviewerstudio.env.j2
ansible/roles/mviewerstudio/templates/mviewerstudio.service.j2
ansible/roles/nginx/handlers/main.yml
ansible/roles/nginx/tasks/check_port.yml
ansible/roles/nginx/tasks/default_map.yml
ansible/roles/nginx/tasks/https.yml
ansible/roles/nginx/tasks/main.yml
ansible/roles/nginx/tasks/migrate_site.yml
ansible/roles/nginx/tasks/site.yml
ansible/roles/nginx/tasks/static.yml
ansible/roles/nginx/templates/galaxy.conf.j2
ansible/roles/postgres/handlers/main.yml
ansible/roles/postgres/handlers/restart_logging.yml
ansible/roles/postgres/library/galaxy_postgres.py
ansible/roles/postgres/library/galaxy_postgres_remove.py
ansible/roles/postgres/tasks/access.yml
ansible/roles/postgres/tasks/detect_cluster.yml
ansible/roles/postgres/tasks/main.yml
ansible/roles/postgres/tasks/uninstall.yml
ansible/roles/postgres/tasks/validate_network.yml
ansible/roles/postgres/templates/pg_hba.conf.j2
ansible/roles/upgrade_mviewer/tasks/main.yml
ansible/secrets.example.yml
ansible/site.example.yml
ansible/tests/test_galaxy_postgres.py
catalogue/LICENSE
catalogue/README.md
catalogue/css/bootstrap.css
catalogue/css/catalogFonct.css
catalogue/data.json
catalogue/img/btn_scrollUp.svg
catalogue/img/favicon.ico
catalogue/img/logo_mviewer.svg
catalogue/img/logo_mviewer_small.svg
catalogue/index.html
catalogue/js/catalogue.js
catalogue/js/search.js
catalogue/lib/bootstrap-5.2.0/bootstrap.min.js
catalogue/lib/bootstrap-autocomplete-2.3.3/bootstrap-autocomplete.min.js
catalogue/lib/fuse-5.1.0/fuse.min.js
catalogue/lib/jquery-3.4.1/jquery.min.js
catalogue/lib/mustache-2.3.0/mustache.min.js
catalogue/lib/popper-1.16.0/popper.min.js
catalogue/template/catalogue.mst
docker/.env.docker : Profils Docker, chemins partagés, URL publique GeoServer pour OIDC.
docker/README.md : Démarrage par profils et préparation des secrets GeoServer OIDC partagés avec Keycloak.
docker/docker-compose.yml : Profils Docker, extensions et configuration REST GeoServer OIDC et PostGIS.
docker/.envs-keycloak : Configuration du Keycloak local à la racine Docker.
docker/.envs-mviewerstudio : Configuration Authlib, chemins et session Studio à la racine Docker.
docker/.envs-proxy : Paramètres nginx et préfixe Studio à la racine Docker.
docker/mviewerstudio/render_config.py
docker/mviewerstudio/templates/config.json.template
docker/nginx/templates/authlib-keycloak-optional.conf.template : Proxy vers les services optionnels résolus à la demande et accueil sur Mviewer.
docs/.gitignore
docs/README.md : Organisation de la documentation et modèles des configurations Docker et OIDC.
docs/astro.config.mjs : Configuration Astro et navigation du site documentaire.
docs/examples/ansible-docker/Dockerfile
docs/examples/ansible-docker/mviewerstudio/src/static/config.json
docs/examples/ansible-docker/nginx-localhost.conf
docs/package-lock.json
docs/package.json
docs/public/favicon.svg
docs/src/assets/galaxy-map-en.svg
docs/src/assets/galaxy-map.svg
docs/src/assets/mviewer-logo.svg
docs/src/content.config.ts
docs/src/content/docs/404.md
docs/src/content/docs/en/404.md
docs/src/content/docs/en/guides/ansible/depannage.md
docs/src/content/docs/en/guides/ansible/developpeur/tester-docker.md
docs/src/content/docs/en/guides/ansible/environnement.md
docs/src/content/docs/en/guides/authentification/geonode/index.md
docs/src/content/docs/en/guides/authentification/georchestra-gateway/index.md
docs/src/content/docs/en/guides/authentification/keycloak/distant.md : Configuration Authlib de Studio optionnel avec Keycloak existant. Version anglaise.
docs/src/content/docs/en/guides/authentification/keycloak/local.md : Traduction anglaise des clients Studio et GeoServer du realm local.
docs/src/content/docs/en/guides/demarrage.md : Traduction anglaise du démarrage par profils et de la configuration OIDC.
docs/src/content/docs/en/guides/depannage.md
docs/src/content/docs/en/guides/environnement.md
docs/src/content/docs/en/guides/exploitation.md
docs/src/content/docs/en/guides/https.md
docs/src/content/docs/en/guides/installation-ansible.md
docs/src/content/docs/en/index.mdx
docs/src/content/docs/en/reference/cookies.md
docs/src/content/docs/guides/ansible/depannage.md
docs/src/content/docs/guides/ansible/developpeur/tester-docker.md
docs/src/content/docs/guides/ansible/environnement.md
docs/src/content/docs/guides/authentification/geonode/index.md
docs/src/content/docs/guides/authentification/georchestra-gateway/index.md
docs/src/content/docs/guides/authentification/keycloak/distant.md : Configuration Authlib de Studio optionnel avec Keycloak existant.
docs/src/content/docs/guides/authentification/keycloak/local.md : Configuration des clients Studio et GeoServer sur le Keycloak local.
docs/src/content/docs/guides/demarrage.md : Profils Docker et préparation des accès PostgreSQL et du client OIDC GeoServer.
docs/src/content/docs/guides/depannage.md
docs/src/content/docs/guides/environnement.md
docs/src/content/docs/guides/exploitation.md
docs/src/content/docs/guides/https.md
docs/src/content/docs/guides/installation-ansible.md
docs/src/content/docs/index.mdx
docs/src/content/docs/reference/cookies.md
docs/src/styles/custom.css
docs/tsconfig.json
header/config.js
header/custom.css
header/favicon.svg
header/header.css
header/header.js
header/theme.css
home/assets/coast.webp
home/assets/home.css
home/assets/home.js
home/config.js
home/index.html
mviewer
mviewerstudio
resources/keycloak/mviewer-realm.json : Realm local avec clients Studio et GeoServer, callbacks OIDC, rôles et comptes de développement.
resources/mviewer/apps/default.xml
resources/mviewer/apps/store/register.json
resources/mviewer/store/register.json
resources/mviewerstudio/config.json
schemas/archi_oauth2-proxy_schema_login.md
schemas/archi_oauth2-proxy_schema_logout.md
ansible/playbooks/configure_geoserver.yml : Configuration REST du catalogue et des administrateurs GeoServer Docker ou distant.
ansible/roles/geoserver/tasks/catalog.yml : Configuration des administrateurs et du catalogue PostGIS avec les tâches partagées.
docker/.gitignore : Exclusions des JAR et secrets locaux PostgreSQL, GeoServer et client OIDC.
docker/.envs-postgres.example : Modèle de la base PostgreSQL, de son propriétaire et des mots de passe, à copier vers docker/.envs-postgres.
docker/geoserver/site.example.yml : Paramètres du catalogue REST pour GeoServer Docker et base locale ou existante.
docker/postgres/20-galaxy.sh : Initialisation du compte applicatif sans superutilisateur et de sa base PostGIS.
docs/src/content/docs/en/guides/geoserver-docker.md : Traduction anglaise de GeoServer Docker, sec-oidc et Keycloak.
docs/src/content/docs/guides/geoserver-docker.md : GeoServer Docker, sec-oidc automatique, Keycloak, administration locale et base PostGIS.
docker/geoserver/extensions/.gitkeep : Dossier par défaut des JAR montés dans l’image officielle GeoServer.
ansible/playbooks/geoserver_admin.yml : Remplacement du compte GeoServer initial avec les accès de docker/.envs-geoserver, sans modifier PostGIS.
ansible/roles/geoserver/tasks/admin.yml : Création et validation du nouvel administrateur GeoServer avant suppression du compte initial.
docker/.envs-geoserver.example : Modèle des accès administrateur REST et des paramètres de connexion PostGIS GeoServer.
AGENTS.md : Consignes de développement, de documentation et de maintenance des index du dépôt.
docker/.envs-geoserver-oidc.example : Modèle des URL publiques et internes Keycloak, du client GeoServer et de son secret partagé.
docker/geoserver/ConfigureOidc.java : Configuration REST OIDC avec gestion du filtre absent et des identifiants attribués par GeoServer.
docker/geoserver/prepare-oidc.sh : Préparation des JAR sec-oidc correspondant à l’image officielle dans le montage des extensions.
docker/tests/test_postgres.py : Tests Docker isolés de la base PostGIS, de son propriétaire et des règles réseau sur volume neuf ou existant.
docker/postgres/configure-network.sh : Génération des règles pg_hba.conf et des interfaces d’écoute PostgreSQL depuis les variables réseau à chaque démarrage.
docker/geoserver/ConfigurePostgis.java : Création ou mise à jour REST de l’entrepôt PostGIS avec les accès GALAXY_* et vérification de la connexion.
docker/tests/test_geoserver_postgis.py : Tests Docker isolés du catalogue GeoServer et de sa connexion au propriétaire PostGIS.
