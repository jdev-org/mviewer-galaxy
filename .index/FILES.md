.github/workflows/docs.yml
.gitmodules
README.md : Présentation et démarrage Docker avec Mviewer permanent et services optionnels.
ansible/.gitignore : Exclusions Ansible : secrets et configuration locale, avec exception pour les sources documentaires DPVA.
ansible/README.md : Installation native et tâches REST du catalogue et des administrateurs GeoServer.
ansible/ansible.cfg
ansible/group_vars/all/common.yml
ansible/group_vars/all/geoserver.yml
ansible/group_vars/all/geoserver_extensions.yml
ansible/group_vars/all/mviewer.yml : Sources Git et données Mviewer, avec mise à jour forcée désactivée par défaut.
ansible/group_vars/all/mviewerstudio.yml : Paramètres Studio, template front et personnalisations JSON.
ansible/group_vars/all/nginx.yml : Paramètres nginx et TLS, certificats existants ou gérés par Certbot.
ansible/group_vars/all/postgres.yml
ansible/inventories/dev/hosts.ini : Inventaire de référence avec domaine réservé et compte SSH à personnaliser.
ansible/module_utils/galaxy_database.py
ansible/playbooks/configure_https.yml
ansible/playbooks/geoserver_extensions.yml
ansible/playbooks/install.yml
ansible/playbooks/prepare_geoserver.yml
ansible/playbooks/uninstall.yml : Désinstallation avec conservation des données et comptes par défaut, suppressions explicites.
ansible/playbooks/update_apps.yml : Mise à jour des cartes seules via les tâches partagées du rôle Mviewer.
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
ansible/roles/mviewer/tasks/main.yml : Installation de Mviewer, retrait temporaire et restauration des liens partagés pendant Git, synchronisation facultative des cartes.
ansible/roles/mviewer/tasks/preserve_directory.yml
ansible/roles/mviewer/tasks/sync_apps.yml : Synchronisation Git partagée, jeton HTTPS et exécution sous le compte de service sans ACL.
ansible/roles/mviewerstudio/handlers/main.yml
ansible/roles/mviewerstudio/templates/config.json.j2 : Configuration front Studio complète, URL absolue, ordre des champs et personnalisations du site.
ansible/roles/mviewerstudio/tasks/main.yml
ansible/roles/mviewerstudio/templates/mviewerstudio.env.j2
ansible/roles/mviewerstudio/templates/mviewerstudio.service.j2
ansible/roles/nginx/handlers/main.yml
ansible/roles/nginx/tasks/check_port.yml
ansible/roles/nginx/tasks/default_map.yml
ansible/roles/nginx/tasks/https.yml
ansible/roles/nginx/tasks/main.yml
ansible/roles/nginx/tasks/migrate_site.yml
ansible/roles/nginx/tasks/site.yml : Validation des certificats fournis et déploiement du site nginx.
ansible/roles/nginx/tasks/static.yml
ansible/roles/nginx/templates/galaxy.conf.j2
ansible/roles/postgres/handlers/main.yml
ansible/roles/postgres/handlers/restart_logging.yml
ansible/roles/postgres/library/galaxy_postgres.py
ansible/roles/postgres/library/galaxy_postgres_remove.py
ansible/roles/postgres/tasks/access.yml
ansible/roles/postgres/tasks/detect_cluster.yml : Sélection du cluster PostgreSQL et normalisation du chemin de configuration Debian.
ansible/roles/postgres/tasks/main.yml : Installation PostgreSQL, création ou réutilisation de la base SIG et activation de PostGIS.
ansible/roles/postgres/tasks/uninstall.yml
ansible/roles/postgres/tasks/validate_network.yml
ansible/roles/postgres/templates/pg_hba.conf.j2
ansible/roles/upgrade_mviewer/tasks/main.yml
ansible/secrets.example.yml
ansible/site.example.yml
ansible/tests/test_galaxy_postgres.py : Tests des paramètres, versions, mots de passe et activation de PostGIS sur une base nouvelle ou existante.
ansible/tests/test_mviewer_sparse_checkout.py : Tests de réinstallation Git, collisions de noms, mises à jour et restauration des liens après échec.
ansible/tests/test_mviewerstudio_config.py : Tests du JSON Studio complet et de la cohérence des chemins front, backend et nginx.
ansible/tests/test_postgres_cluster_detection.py : Tests locaux de sélection des clusters et compatibilité configdir/configfile.
ansible/tests/test_update_apps_auth.py : Tests HTTPS locaux du clonage privé, de la simulation et du nettoyage des identifiants.
ansible/tests/test_nginx_https.py : Tests locaux HTTPS avec certificats existants et sans exécution de Certbot.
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
docker/.env.docker : Profils optionnels désactivés par défaut, chemins partagés et URL publique GeoServer.
docker/README.md : Démarrage par profils et préparation des secrets GeoServer OIDC partagés avec Keycloak.
docker/docker-compose.yml : Profils Docker, extensions et configuration REST GeoServer OIDC et PostGIS.
docker/.envs-keycloak : Configuration du Keycloak local à la racine Docker.
docker/.envs-mviewerstudio : Configuration Authlib, chemins et session Studio à la racine Docker.
docker/.envs-proxy : Paramètres nginx et préfixe Studio à la racine Docker.
docker/mviewerstudio/render_config.py
docker/mviewerstudio/templates/config.json.template : Template front auxiliaire utilisant MVIEWER_PUBLIC_URL pour les URL Mviewer.
docker/nginx/templates/authlib-keycloak-optional.conf.template : Proxy vers les services optionnels résolus à la demande et accueil sur Mviewer.
docs/.gitignore
docs/README.md : Développement, traduction, conventions éditoriales et organisation des guides de documentation.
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
docs/src/content/docs/404.md : Page introuvable et liens vers les guides.
docs/src/content/docs/en/404.md : Version anglaise : page introuvable et liens vers les guides.
docs/src/content/docs/en/guides/ansible/depannage.md : Version anglaise : diagnostic SSH, prérequis, secrets et services du déploiement Ansible.
docs/src/content/docs/en/guides/ansible/developpeur/tester-docker.md : Version anglaise : guide de test Ansible dans Docker avec systemd, SSH et vérifications des services.
docs/src/content/docs/en/guides/ansible/environnement.md : Version anglaise : guide des variables Ansible, du Vault, des accès PostgreSQL et des extensions GeoServer.
docs/src/content/docs/en/guides/authentification/geonode/index.md : Version anglaise : prérequis OIDC et limites de l’intégration GeoNode.
docs/src/content/docs/en/guides/authentification/georchestra-gateway/index.md : Version anglaise : contrat des en-têtes geOrchestra Gateway et limites du déploiement.
docs/src/content/docs/en/guides/authentification/keycloak/distant.md : Version anglaise : guide Keycloak distant, paramètres Authlib et tableaux des URL de retour Studio.
docs/src/content/docs/en/guides/authentification/keycloak/local.md : Version anglaise : guide Keycloak local, tableaux des paramètres Studio et serveur, et comptes de test.
docs/src/content/docs/en/guides/demarrage.md : Version anglaise : guide de démarrage Docker, choix des profils et accès aux applications.
docs/src/content/docs/en/guides/depannage.md : Version anglaise : diagnostic des services Docker, de Studio et des retours de connexion Keycloak.
docs/src/content/docs/en/guides/environnement.md : Version anglaise : guide des fichiers d’environnement Docker, du chargement Compose et des paramètres Studio.
docs/src/content/docs/en/guides/exploitation.md : Version anglaise : guide des volumes partagés, des permissions et du cycle de vie des services Docker.
docs/src/content/docs/en/guides/commun/https.md : Version anglaise : configuration HTTPS commune à Docker et Ansible.
docs/src/content/docs/en/guides/commun/cors.md : Version anglaise : configuration CORS de GeoServer commune à Docker et Ansible.
docs/src/content/docs/en/guides/installation-ansible.md : Version anglaise : guide pas à pas de l’installation native, des paramètres, du Vault et des vérifications.
docs/src/content/docs/en/index.mdx
docs/src/content/docs/en/reference/cookies.md : Version anglaise : guide des cookies de session, de l’information des utilisateurs et des références existantes.
docs/src/content/docs/guides/ansible/depannage.md : Diagnostic SSH, prérequis, secrets et services du déploiement Ansible.
docs/src/content/docs/guides/ansible/developpeur/tester-docker.md : Guide de test Ansible dans Docker avec systemd, SSH et vérifications des services.
docs/src/content/docs/guides/ansible/environnement.md : Guide des variables Ansible, du Vault, des accès PostgreSQL et des extensions GeoServer.
docs/src/content/docs/guides/authentification/geonode/index.md : Prérequis OIDC et limites de l’intégration GeoNode.
docs/src/content/docs/guides/authentification/georchestra-gateway/index.md : Contrat des en-têtes geOrchestra Gateway et limites du déploiement.
docs/src/content/docs/guides/authentification/keycloak/distant.md : Guide Keycloak distant, paramètres Authlib et tableaux des URL de retour Studio.
docs/src/content/docs/guides/authentification/keycloak/local.md : Guide Keycloak local, tableaux des paramètres Studio et serveur, et comptes de test.
docs/src/content/docs/guides/demarrage.md : Guide de démarrage Docker, choix des profils et accès aux applications.
docs/src/content/docs/guides/depannage.md : Diagnostic des services Docker, de Studio et des retours de connexion Keycloak.
docs/src/content/docs/guides/environnement.md : Guide des fichiers d’environnement Docker, du chargement Compose et des paramètres Studio.
docs/src/content/docs/guides/exploitation.md : Guide des volumes partagés, des permissions et du cycle de vie des services Docker.
docs/src/content/docs/guides/commun/https.md : Configuration HTTPS commune à Docker et Ansible, certificats TLS et reverse proxy.
docs/src/content/docs/guides/commun/cors.md : Origines autorisées, configuration CORS de GeoServer et vérification des réponses pour Docker et Ansible.
docs/src/content/docs/guides/installation-ansible.md : Guide pas à pas de l’installation native, des paramètres, du Vault et des vérifications.
docs/src/content/docs/index.mdx
docs/src/content/docs/reference/cookies.md : Guide des cookies de session, de l’information des utilisateurs et des références existantes.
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
resources/keycloak/mviewer-realm.json : Realm local avec clients Studio et GeoServer, rôles et claim texte studio_organization pour Studio.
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
docs/src/content/docs/en/guides/geoserver-docker.md : Version anglaise : guide GeoServer Docker, extensions, paramètres PostGIS, OIDC et administration.
docs/src/content/docs/guides/geoserver-docker.md : Guide GeoServer Docker, extensions, paramètres PostGIS, OIDC et administration.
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
docs/src/content/docs/en/reference/indexation.md : Version anglaise : guide de génération, consultation et actualisation de l’index Universal Ctags.
docs/src/content/docs/reference/indexation.md : Guide de génération, consultation et actualisation de l’index Universal Ctags.
docs/src/content/docs/reference/oidc.md : Notions OIDC, parcours de connexion et correspondance des paramètres Studio Docker et Ansible.
docs/src/content/docs/en/reference/oidc.md : Version anglaise : notions OIDC et paramètres Studio Docker et Ansible.
docs/src/components/DocumentationFooter.astro : Pied de page commun avec mention de rédaction assistée par IA en français et en anglais.
docker/docker-compose.proxy.example.yml : Surcharge Compose facultative transmettant les proxys de confiance à GeoServer.
docs/src/content/docs/guides/commun/authentification-studio.md : Choix et configuration des modes public, Authlib OIDC et proxy de Studio pour Ansible et Docker.
docs/src/content/docs/en/guides/commun/authentification-studio.md : Version anglaise : configuration des modes d’authentification Studio pour Ansible et Docker.
ansible/configuration/dpva/architecture/architecture.md : DAT DPVA : architecture Web SIG en DMZ, ressources, flux, stockage, conseils de sécurité et installation Ansible.
ansible/configuration/dpva/architecture/diagrams/architecture.mmd : Schéma Mermaid simplifié des composants et échanges de la VM DPVA, intégré à la vue d’ensemble du DAT.
ansible/configuration/dpva/architecture/exploitation.md : DEX DPVA : contrôles, cartes, extensions, changement de domaine, certificats DPVA et reprise.
ansible/configuration/dpva/architecture/Makefile : Commande make pdf pour générer le DAT et le DEX dans build/.
ansible/configuration/dpva/architecture/build_pdf.py : Génération DAT/DEX avec garde, version, plan cliquable, schéma Mermaid et mentions JDEV.
ansible/configuration/dpva/architecture/README.md : Versions documentaires, prise en compte Git et génération des PDF DAT/DEX.
ansible/configuration/dpva/architecture/documents.json : Métadonnées des documents DPVA : titre, entreprise, client, auteur et versions DAT/DEX.
ansible/configuration/dpva/architecture/jDev.logo.color.svg : Logo vectoriel JDev utilisé sur les gardes DAT et DEX.
ansible/configuration/dpva/architecture/blockimg-15413-1000-0.jpeg : Logo DPVA affiché seul en haut à droite des gardes DAT/DEX.
ansible/configuration/dpva/architecture/MISE_EN_PAGE.md : Consignes de mise en page DAT/DEX : garde, Barlow, couleurs, tableaux, commandes et pagination.
ansible/configuration/dpva/documentation/README.md : Référentiel GitLab, configuration/site.yml, limites de validation et génération des DAT/DEX DPVA.
ansible/configuration/dpva/documentation/Makefile : Génération conteneurisée des schémas Mermaid et PDF DPVA.
ansible/configuration/dpva/documentation/.gitlab-ci.yml : Génération et publication des artefacts DAT/DEX DPVA.
ansible/configuration/dpva/documentation/.gitignore : Exclusion des livrables générés et fichiers temporaires.
ansible/configuration/dpva/documentation/assets/logo_dracenie.jpeg : Logo client DPVA pour les gardes DAT/DEX.
ansible/configuration/dpva/documentation/assets/jDev.logo.color.svg : Logo vectoriel JDev fourni pour la documentation.
ansible/configuration/dpva/documentation/config/mermaid.json : Style commun des schémas Mermaid.
ansible/configuration/dpva/documentation/scripts/build-pdf.sh : Assemblage des chapitres et métadonnées en DAT-DPVA et DEX-DPVA.
ansible/configuration/dpva/documentation/scripts/render-diagrams.sh : Rendu des sources Mermaid en images pour les PDF.
ansible/configuration/dpva/documentation/metadata/common.yml : Identité DPVA, paragraphes justifiés, tableaux alignés à gauche et fond des blocs de code partagés.
ansible/configuration/dpva/documentation/metadata/dat.yml : Titre, date, version et statut du DAT DPVA.
ansible/configuration/dpva/documentation/metadata/dex.yml : Titre, date, version et statut du DEX DPVA.
ansible/configuration/dpva/documentation/diagrams/architecture-generale.mmd : Composants de la VM DPVA, écoutes et accès applicatifs.
ansible/configuration/dpva/documentation/diagrams/acces-publics-proteges.mmd : DMZ, frontière réseau, NAT PostgreSQL 6432 vers 5432 et paramètres SSH à préciser par la DSI DPVA, accès publics et contrôles applicatifs, schéma partagé DAT/DEX.
ansible/configuration/dpva/documentation/diagrams/deploiement-ansible.mmd : Contrôleur, configuration DPVA, Vault et séquence de déploiement.
ansible/configuration/dpva/documentation/diagrams/donnees-publication.mmd : Circuits distincts des cartes Git, prévisualisations et publications Studio.
ansible/configuration/dpva/documentation/dat/01-presentation.md : Périmètre, mode d’installation et historique du DAT DPVA.
ansible/configuration/dpva/documentation/dat/02-architecture.md : Composants, routes Nginx et schémas du Web SIG DPVA.
ansible/configuration/dpva/documentation/dat/03-infrastructure.md : Relevé matériel existant, versions et accès de la VM DPVA.
ansible/configuration/dpva/documentation/dat/04-flux-securite.md : Accès publics et protégés, DMZ et NAT SSH/SQL, flux, clients SQL autorisés, TLS et identités DPVA.
ansible/configuration/dpva/documentation/dat/05-donnees-journaux.md : Stockage, fichiers PostgreSQL, comptes, rotation des journaux et points ouverts DPVA.
ansible/configuration/dpva/documentation/dex/01-presentation.md : Objet et historique du DEX DPVA.
ansible/configuration/dpva/documentation/dex/02-acces-installation.md : Accès publics et protégés, vérifications DMZ/NAT SSH/SQL, préparation via le README GitLab, Vault et playbooks DPVA.
ansible/configuration/dpva/documentation/dex/03-services.md : Services, comptes système, propriétaires des chemins et publication des cartes DPVA.
ansible/configuration/dpva/documentation/dex/04-verifications.md : Contrôles SQL, HTTP, stockage et validation fonctionnelle DPVA.
ansible/configuration/dpva/documentation/dex/05-maintenance.md : Mises à jour Mviewer, extensions GeoServer, sauvegardes, certificats et changement manuel du domaine DPVA.
ansible/configuration/dpva/documentation/dex/06-sauvegarde-restauration.md : Éléments à sauvegarder, localisation du cluster PostgreSQL et ordre de restauration DPVA.
ansible/configuration/dpva/documentation/dex/07-diagnostic.md : Journaux, diagnostic, relance et traçabilité des interventions DPVA.
ansible/configuration/dpva/documentation/dex/08-desinstallation.md : Guide de désinstallation DPVA : simulation, application, contrôles et options de suppression.
