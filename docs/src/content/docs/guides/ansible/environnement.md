---
title: "Adapter à son environnement"
description: "Personnaliser l'inventaire, les variables, PostgreSQL, GeoServer et les chemins du déploiement Ansible."
---

Pour personnaliser le déploiement, conserver les réglages propres au site dans
`site.yml` et les secrets dans le Vault. Les commandes de cette page s’exécutent
depuis `ansible/`, afin de charger `ansible.cfg` et ses modules locaux. Pour suivre
la procédure de bout en bout, consulter le [guide d’installation](/mviewer-galaxy/guides/installation-ansible/).

Pour choisir le mode public, OIDC ou proxy et retrouver les paramètres propres
à chaque déploiement, consulter [Authentification de Studio](/mviewer-galaxy/guides/commun/authentification-studio/).

## Choisir le bon fichier

| Fichier | Usage |
|---|---|
| `inventories/dev/hosts.ini` | Adresse SSH, compte avec sudo et clé privée |
| `group_vars/all/` | Un fichier par application et `common.yml` pour les valeurs partagées |
| `site.yml` | Paramètres propres au déploiement, chargés avec `-e @site.yml` |
| `secrets.vault.yml` | Identifiants PostgreSQL et GeoServer, clé Studio et secrets OIDC/SSH/sudo facultatifs |
| `roles/postgres/templates/pg_hba.conf.j2` | Règles d'accès PostgreSQL, à préparer avant l'installation |

Les variables passées avec `-e` ont priorité sur les valeurs du playbook. Le fichier
`secrets.vault.yml` est lu sur le poste de contrôle et n'est pas exécuté par un shell.

## Variables par application

| Fichier | Paramètres |
|---|---|
| `group_vars/all/common.yml` | Comptes système, chemins partagés, paquets communs et schéma public |
| `group_vars/all/mviewer.yml` | Dépôt et version Git, répertoires partagés apps/store/public |
| `group_vars/all/mviewerstudio.yml` | Dépôt et version Git, Gunicorn, chemins et paramètres OIDC publics |
| `group_vars/all/nginx.yml` | Nom du serveur public, port HTTP, journaux et options HTTPS |
| `group_vars/all/postgres.yml` | Paquets, base et utilisateur par défaut, port, socket et template pg_hba |
| `group_vars/all/geoserver.yml` | Version, empreinte de l’archive, Java, chemins, ports et catalogue PostGIS |
| `group_vars/all/geoserver_extensions.yml` | Liste des extensions avec URL et empreintes SHA-256 |

Les deux playbooks principaux chargent explicitement ces fichiers avec `vars_files`, y compris avec
un autre inventaire. Conserver les adaptations du déploiement dans `site.yml`, chargé avec `-e @site.yml`. Ces variables remplacent les valeurs fournies ; si plusieurs fichiers `-e @…`
définissent la même variable, le dernier a priorité.

Seul le rôle réutilisable `logging` conserve ses valeurs internes dans
`roles/logging/defaults/main.yml`.

## Connexion SSH et domaine public

```ini
[galaxy]
production ansible_host=serveur.example.org ansible_user=deploy ansible_port=22
```

| Élément | Explication |
|---|---|
| `[galaxy]` | Groupe de serveurs ciblé par les playbooks ; conserver ce nom. |
| `production` | Alias libre à personnaliser pour identifier le serveur dans Ansible. |
| `ansible_host` | Nom de domaine ou adresse IP du serveur cible, joignable depuis le poste de contrôle. |
| `ansible_user` | Compte SSH avec sudo qui réalisera l'installation ; `deploy` est un exemple à remplacer. |
| `ansible_port` | Port SSH de la cible ; ajouter cette variable si le port diffère de `22`. |
| `ansible_ssh_private_key_file` | Chemin de la clé privée sur le poste de contrôle, si une clé spécifique est nécessaire. |
| `--ask-become-pass` | Demande le mot de passe sudo du compte SSH. |

Le compte applicatif se configure séparément avec `galaxy_user` et `galaxy_group`, tous deux définis à `mviewer` par défaut.

Dans `site.yml`, le domaine public et les ports se configurent ainsi :

```yaml
nginx_server_name: cartes.example.org
nginx_http_port: 80
mviewerstudio_port: 5007
geoserver_port: 8080
galaxy_public_scheme: http
```

| Élément | Explication |
|---|---|
| `nginx_server_name` | Nom de domaine public du site ; remplacer `cartes.example.org` et configurer son DNS. |
| `nginx_http_port` | Port HTTP écouté par nginx sur la cible ; `80` par défaut. |
| `mviewerstudio_port` | Port interne de Gunicorn ; `5007` par défaut. |
| `geoserver_port` | Port interne de Jetty ; `8080` par défaut. |
| `galaxy_public_scheme` | Schéma public `http` ou `https` transmis aux applications par nginx. |

Nginx sert `/mviewer/`, `/mviewerstudio/` et `/geoserver/`. Les routes `/accueil/`,
`/header/` et `/catalogue/` s’ajoutent avec `galaxy_home_enabled: true`. Studio et
GeoServer écoutent localement par défaut.
Derrière un terminateur TLS, définir `galaxy_public_scheme: https` pour transmettre
le schéma public aux applications. La configuration du certificat reste une étape
distincte, décrite dans le guide commun [Reverse proxy et HTTPS](/mviewer-galaxy/guides/commun/https/).

## Contrôler le port HTTP avant installation

Ansible vérifie `nginx_http_port` avant l'installation, y compris avec `--tags check`
ou `--check`. Si le port est déjà utilisé, le déploiement s'arrête et demande de
modifier le fichier `site.yml` chargé :

```yaml
nginx_http_port: 8081
```

Aucun port de remplacement n'est choisi automatiquement. Une relance est permise
si le port est déjà utilisé par nginx avec le site Galaxy identifié. Le contrôle
nécessite `ss` (`iproute2`) et s'applique aussi à `--tags nginx` seul.
Adapter l'URL publique (par exemple `http://cartes.example.org:8081/mviewerstudio/`)
et le pare-feu. Le playbook HTTPS local exige le port 80 : sur un port alternatif,
laisser `nginx_https_enabled: false`, avec un terminateur TLS externe si nécessaire.

## Isoler le site nginx Galaxy

Le fichier `/etc/nginx/sites-available/mviewergalaxy` et son lien dans
`sites-enabled/mviewergalaxy` regroupent les routes et les journaux Galaxy.
`nginx_server_name` définit le domaine sélectionné ; le site `default`, les autres
sites et `nginx.conf` sont laissés en place. La rotation Galaxy utilise
`/etc/logrotate.d/mviewergalaxy-nginx`, distinct du fichier global nginx.

Le rôle sauvegarde le fichier avant modification et migre l'ancien nom
`mviewer-galaxy` seulement s'il porte son marqueur Ansible. La désinstallation
préserve les autres sites et les sauvegardes. Voir [le fonctionnement détaillé](/mviewer-galaxy/guides/installation-ansible/#site-nginx-dédié).

## Configurer le certificat HTTPS

La gestion TLS locale est désactivée par défaut. Avec `nginx_https_enabled: true`,
`install.yml` appelle automatiquement `playbooks/configure_https.yml` à la fin,
après le déploiement et le démarrage de nginx. Le playbook reste utilisable seul
sur une installation existante ; aucune relance séparée n'est nécessaire lors
de l'installation complète.

| Variable | Valeur par défaut | Utilité |
|---|---|---|
| `nginx_https_enabled` | `false` | Activer explicitement avec `true`. Avec `false`, le playbook ne modifie rien. |
| `nginx_https_email` | Chaîne vide | Adresse de contact Let's Encrypt obligatoire quand l'option est activée. |
| `nginx_https_certificate_name` | `nginx_server_name` | Nom du certificat existant ou à créer sous `/etc/letsencrypt/live/`. |

Définir dans le fichier `site.yml` chargé à chaque déploiement :

```yaml
nginx_https_enabled: true
nginx_https_email: admin@example.org # À remplacer.
galaxy_public_scheme: https
nginx_http_port: 80
```

Le playbook vérifie que Galaxy est installé, puis installe les paquets `certbot`
et `python3-certbot-nginx` via APT si nécessaire. Avec l’option à `false`, aucune
vérification distante ni installation n’est effectuée. Le domaine doit joindre
la cible sur les ports 80/443, y compris en
IPv6 si un AAAA est publié. Le playbook accepte les conditions Let's Encrypt.

Pour relancer HTTPS seul, depuis `ansible/` :

```bash
ansible-playbook playbooks/configure_https.yml -e @site.yml --ask-become-pass --check --diff
ansible-playbook playbooks/configure_https.yml -e @site.yml --ask-become-pass
```

Ajouter `-i` pour un autre inventaire. Aucun secret applicatif n'est demandé ;
charger le Vault seulement si les accès SSH/sudo s'y trouvent. La simulation prévoit l'installation des paquets sans les installer ni actualiser
le cache APT ; elle ne demande aucun certificat et utilise ceux déjà présents.

Le playbook obtient ou réutilise le certificat, configure l'écoute 443 IPv4/IPv6
et la redirection HTTP vers HTTPS, active `certbot.timer` et installe un hook de
validation/rechargement nginx après renouvellement. Conserver l'option à `true`
pour que les déploiements nginx suivants conservent TLS. Sans certificat ni clé,
le rôle nginx reste en HTTP jusqu’à l’étape HTTPS exécutée en fin d’installation.

Passer l'option à `false` ignore le playbook HTTPS. Rejouer ensuite
`install.yml --tags nginx` avec cette valeur retire TLS local et la redirection,
sans supprimer les certificats ni arrêter leur renouvellement. Avec un
terminateur TLS externe, laisser l'option à `false` et garder
`galaxy_public_scheme: https`.

Voir aussi [la procédure d'installation HTTPS](/mviewer-galaxy/guides/commun/https/#déploiement-ansible)
et [le diagnostic HTTPS](/mviewer-galaxy/guides/ansible/depannage/#https-inaccessible-ou-certificat-invalide).

## Un Vault pour les secrets des applications

| Variables | Usage obligatoire |
|---|---|
| `postgres_password` | PostgreSQL et GeoServer |
| `postgres_database`, `postgres_username` | Identifiants de la base partagés ; les valeurs par défaut de `postgres.yml` peuvent être remplacées dans le Vault |
| `geoserver_admin_username`, `geoserver_admin_password` | Accès REST GeoServer dès la première installation |
| `mviewerstudio_secret_key` | Déploiement complet ; au moins 32 caractères aléatoires, même en mode `public` |
| `mviewerstudio_oidc_client_secret` | Déploiement complet en mode `authlib`, avec l’issuer et l’identifiant client |
| `ansible_password`, `ansible_become_password` | Mots de passe SSH/sudo facultatifs si la connexion en a besoin |

Copier `secrets.example.yml` une seule fois, renseigner les valeurs requises puis chiffrer avec
`ansible-vault encrypt secrets.vault.yml`. Pour les modifications suivantes, utiliser `ansible-vault edit secrets.vault.yml` en conservant les secrets et identifiants de base existants.

Charger explicitement avec `-e @secrets.vault.yml --ask-vault-pass`. Le suffixe `.vault.yml` ne
chiffre pas le fichier et ne provoque pas son chargement automatique. Pour plusieurs environnements,
utiliser des Vaults distincts et sélectionner l’inventaire et le Vault correspondants au
déploiement.

Les tâches contenant des secrets utilisent `no_log`. Le rendu de l’environnement Studio désactive
aussi `--diff` et écrit un fichier `0600` réservé à root dans `/etc/mviewerstudio/` (`0700`). Le
chiffrement Vault protège le fichier source sur le poste de contrôle.

## Base SIG et accès réseau

Copier `secrets.example.yml` vers `secrets.vault.yml` s'il n'existe pas, puis renseigner les identifiants SIG avant chiffrement. Utiliser `ansible-vault edit secrets.vault.yml` si le fichier est déjà chiffré :

```yaml
postgres_database: donneessig
postgres_username: usersig
postgres_password: ""
```

| Élément | Explication |
|---|---|
| `postgres_database` | Base SIG à réutiliser si elle existe, ou à créer sinon ; `donneessig` est la valeur par défaut. |
| `postgres_username` | Compte SQL propriétaire de la base et du schéma `public` ; `usersig` est la valeur par défaut. |
| `postgres_password` | Mot de passe SQL obligatoire à renseigner ; ne pas laisser la valeur vide. |

Renseigner le mot de passe avant de chiffrer le fichier. Les noms de base et
d’utilisateur acceptent de 1 à 63 caractères minuscules, chiffres et underscores,
sans chiffre initial. Les valeurs suivent la syntaxe YAML : `$`, `%`, `#` et `=`
restent littéraux. Pour les chaînes contenant des caractères spéciaux, utiliser
des guillemets simples et doubler les apostrophes internes.

Chiffrer ensuite avec `ansible-vault encrypt secrets.vault.yml`, puis charger le
fichier avec `-e @secrets.vault.yml --ask-vault-pass`. Pour les modifications
suivantes, utiliser `ansible-vault edit secrets.vault.yml`.

Les paramètres du serveur et de ses accès réseau se définissent dans `site.yml` :

| Paramètre | Valeur par défaut | Usage |
|---|---|---|
| `postgres_port` | Voir `group_vars/all/postgres.yml` | Port du cluster PostgreSQL local à configurer. |
| `postgres_socket_dir` | Voir `group_vars/all/postgres.yml` | Socket du serveur PostgreSQL local. |
| `postgres_install` | `true` | Mettre `false` pour réutiliser PostgreSQL/PostGIS déjà installés, sans installer leurs paquets. |
| `postgres_minimum_version` | `14` | Version majeure minimale de PostgreSQL. |
| `postgres_minimum_postgis_version` | `3` | Version minimale de PostGIS. |
| `postgres_allowed_clients` | `[]` | Clients distants autorisés au format CIDR, par exemple `[192.0.2.10/32, 10.0.0.0/24]`. |
| `postgres_listen_addresses` | `['127.0.0.1', '::1']` | Interfaces du serveur sur lesquelles écouter ; ajouter par exemple `192.0.2.20` pour une interface réseau. |

Avant d’installer les paquets, le rôle détecte le cluster sur `postgres_port` et
conserve sa version majeure. Seul ce cluster est démarré et configuré ; un port
ne correspondant à aucun cluster existant bloque le déploiement. Avec
`postgres_install: false`, un cluster absent bloque aussi la simulation et le tag
`check` exclut les paquets PostgreSQL/PostGIS de son contrôle APT. Ansible continue
à gérer les versions, la base, les identifiants SQL, les journaux et les accès réseau.

Les versions sont vérifiées avant toute écriture SQL. Une version incompatible
arrête le déploiement sans migration ni mise à niveau automatique de l’extension.
La base existante est réutilisée et PostGIS est activé seulement s’il est absent.
Les identifiants SQL et les propriétaires de la base et du schéma `public` restent
alignés sur la configuration ; les tables existantes conservent leurs propres propriétaires.

Pour autoriser des connexions distantes, configurer à la fois les clients, les
interfaces d’écoute et le pare-feu. `postgres_listen_addresses` contient les
adresses du serveur ; conserver la boucle locale si GeoServer l’utilise.
Un changement d’interfaces redémarre le cluster concerné.

Le rôle remplace entièrement `pg_hba.conf` à partir du template configuré. Le
template par défaut conserve l’administration locale et insère les clients
`postgres_allowed_clients` avant les règles `reject` pour la base et l’utilisateur
SIG. Avec un template personnalisé, reporter les règles nécessaires et gérer
explicitement cette variable.

Pour changer le mot de passe, modifier le Vault puis rejouer le déploiement
complet afin de mettre à jour PostgreSQL et GeoServer. Un changement de nom de
base ne migre pas les données de l’ancienne base.

## GeoServer et Studio

```yaml
geoserver_workspace: donnessig
geoserver_datastore: postgis
geoserver_postgres_host: 127.0.0.1
geoserver_postgres_port: 5432
mviewerstudio_auth_mode: public
```

| Élément | Explication |
|---|---|
| `geoserver_workspace` | Nom du workspace GeoServer créé et défini par défaut : `donnessig` dans cet exemple. |
| `geoserver_datastore` | Nom de l'entrepôt PostGIS dans le workspace : `postgis` dans cet exemple. |
| `geoserver_postgres_host` | Adresse de PostgreSQL vue depuis GeoServer ; `127.0.0.1` pour la base locale. |
| `geoserver_postgres_port` | Port SQL utilisé par l’entrepôt GeoServer ; doit correspondre à celui du serveur PostgreSQL. |
| `mviewerstudio_auth_mode` | `public` autorise un accès sans connexion ; `authlib` active OIDC. |

Le rôle GeoServer crée le workspace par défaut et l'entrepôt connecté à la base de
`secrets.vault.yml`, sans publier de couche.

Fournir `geoserver_admin_username` et `geoserver_admin_password` dans le Vault dès la première
installation. Par défaut, ce sont les accès existants. Avec `geoserver_manage_admin: true`, ce sont
les accès souhaités ; fournir le mot de passe actuel dans `geoserver_bootstrap_admin_password` au
premier remplacement. L’ancien compte (`geoserver_bootstrap_admin_username`, `admin` par défaut) est
supprimé après vérification du nouvel administrateur, sauf avec `geoserver_remove_bootstrap_admin: false`. Voir [le remplacement de
l’administrateur](/mviewer-galaxy/guides/installation-ansible/#remplacer-automatiquement-ladministrateur-geoserver).
Sans gestion du compte administrateur, le rôle utilise ces accès sans les modifier.

Studio exige toujours `mviewerstudio_secret_key`. Pour OIDC, définir `mviewerstudio_auth_mode: authlib`. Renseigner l'issuer, le client et son secret dans les variables `mviewerstudio_oidc_*`. Le
callback doit correspondre au domaine, au schéma public et à `mviewerstudio_url_prefix`.

Le mapping par défaut lit le claim texte `studio_organization`. Configurer le
mapper **User Attribute** dans le fournisseur ou adapter
`mviewerstudio_oidc_claims_mapping` au format reçu, en suivant la
[référence OIDC](/mviewer-galaxy/reference/oidc/#organisation-studio).

## Installer sans portail d’accueil

Définir cette option dans `site.yml`, chargé avec `-e @site.yml` :

```yaml
galaxy_home_enabled: false
```

La valeur par défaut est `false`. Pour activer le portail, utiliser
`galaxy_home_enabled: true`. Quand l’option est désactivée, Ansible ignore
la copie de l’accueil, de l’en-tête partagé, du catalogue et de la carte de
repli. nginx redirige `/` vers `/mviewer/`, et Studio utilise le même retour.

Sur une installation existante, rejouer le déploiement complet avec cette
option pour adapter nginx et l’environnement Studio. Les fichiers statiques
existants sont conservés sur disque mais ne sont plus exposés. `update_home.yml`
ignore la copie lorsque l’option est désactivée ; il ne modifie pas les routes nginx.

## Accueil, en-tête et catalogue

Avec `galaxy_home_enabled: true`, Ansible copie les répertoires locaux `home/`, `header/` et `catalogue/` sur la
cible. Les conserver à côté de `ansible/` dans la copie du dépôt sur le poste
de contrôle. Le rôle `nginx` conserve leur contenu sans interpréter le
JavaScript ou les templates Mustache comme du Jinja.

| Source locale | Variable du répertoire cible | URL publique |
|---|---|---|
| `home/` | `galaxy_home_dir` | `/accueil/` (la racine publique y redirige) |
| `header/` | `galaxy_header_dir` | `/header/` |
| `catalogue/` | `galaxy_catalogue_dir` | `/catalogue/` |

Modifier `header/config.js` pour l’identité et la navigation, `home/config.js` pour l’image
d’accueil et `catalogue/data.json` pour les cartes et leurs favoris.

Quand le catalogue est vide, l’accueil pointe vers `/apps/default.xml`. Le rôle `nginx` le copie
depuis `resources/mviewer/apps/default.xml` uniquement s’il est absent. Une carte existante est
conservée ; `mviewer_default_map_source` permet de fournir un autre exemple initial. Pour utiliser
d’autres sources locales, définir `galaxy_home_source_dir`, `galaxy_header_source_dir` et
`galaxy_catalogue_source_dir` dans `site.yml`.

Sur un serveur installé, lancer `ansible-playbook playbooks/update_home.yml -e @site.yml --ask-become-pass` pour actualiser l’accueil, l’en-tête et le catalogue. Omettre le fichier de site
s’il n’existe pas ; charger le Vault seulement si les mots de passe de connexion l’exigent. Ajouter
`--check --diff` pour prévisualiser les changements. Ce playbook copie seulement les fichiers
statiques, sans redémarrer les services. Recharger la page pour voir les changements. Utiliser
`playbooks/install.yml --tags nginx` si les routes ou la configuration nginx doivent aussi être
actualisées.

Le lien Studio pointe directement vers `/mviewerstudio/`. Si son préfixe est personnalisé, adapter
`header/config.js`, `home/index.html` et `catalogue/index.html`. Les routes `/portal/login`,
`/portal/logout` et `/portal/session` utilisent le préfixe Studio configuré. Pour OIDC, autoriser le
retour après déconnexion vers l’URL publique `https://votre-domaine/accueil/`. Un déploiement
complet adapte l’environnement Studio pour renvoyer les visiteurs anonymes à l’accueil.

## Ajouter ou mettre à jour les extensions GeoServer

### Préparer l’archive GeoServer avec ses extensions

La première installation prépare automatiquement l’archive sur le poste de
contrôle (`geoserver_prepare_archive: true` par défaut), y compris avec
`install.yml --tags geoserver`. Il n’est pas nécessaire de lancer
`prepare_geoserver.yml` ni de renseigner `geoserver_local_archive`.
Le poste de contrôle doit disposer de Python 3.11+, Ansible et `unzip`.

Les extensions sont prises dans `group_vars/all/geoserver_extensions.yml`.
Pour installer GeoServer sans plugin supplémentaire, définir dans `site.yml` :

```yaml
geoserver_extensions: []
```

Une liste vide est acceptée : aucun plugin n’est téléchargé ni intégré. L’archive
contient la distribution officielle et un manifeste avec une sélection vide.
Les versions et empreintes sont contrôlées pour toute sélection non vide.
Les archives automatiques et leur cache sont isolés par cible sous
`ansible/artifacts/geoserver/`, ignoré par Git, pour éviter les collisions entre
serveurs. Le chemin produit est affiché pendant la préparation.

La préparation est ignorée en `--check` et lorsqu’une distribution est déjà
installée. Modifier la sélection ne modifie donc pas les extensions d’un serveur
existant : lancer alors manuellement `playbooks/geoserver_extensions.yml`.

Pour préparer une archive à l’avance, la commande reste disponible depuis `ansible/` :

```bash
ansible-playbook playbooks/prepare_geoserver.yml -e @site.yml
```

Cette préparation manuelle produit par défaut
`ansible/artifacts/geoserver/geoserver-3.0.2-bundle.zip` pour GeoServer 3.0.2.
Pour utiliser cette archive à la place de la préparation automatique, définir
son chemin absolu sur le poste de contrôle dans `site.yml` :

```yaml
geoserver_local_archive: /chemin/ansible/artifacts/geoserver/geoserver-3.0.2-bundle.zip
```

Sa version et sa sélection doivent correspondre aux paramètres du déploiement.
Le manifeste et le transfert SHA-256 sont vérifiés avant extraction. Pour utiliser
directement la distribution officielle sans extensions, définir
`geoserver_prepare_archive: false` et laisser `geoserver_local_archive: ""`.

Après installation, les extensions s’ajoutent uniquement en lançant manuellement :

```bash
ansible-playbook playbooks/geoserver_extensions.yml -e @site.yml --ask-become-pass
```

Ce playbook n’est pas lancé par `install.yml`. Les dépendances système nécessaires
aux extensions, comme les outils GDAL, restent installées sur la cible.

### Modifier la liste des extensions

Ouvrir `group_vars/all/geoserver_extensions.yml`. Ce fichier contient la version
ciblée et, pour chaque extension, son nom, son URL HTTPS et son empreinte SHA-256.
Les extensions sont intégrées à une archive préparée sur le poste de contrôle,
ou ajoutées ensuite avec le playbook dédié lancé manuellement.

| Fonction | Identifiant d'extension |
|---|---|
| OGC API Features | `ogcapi-features` |
| Service SLD | `sldservice` |
| Sorties DXF, Excel, GeoPackage, KML/KMZ | `dxf`, `excel`, `geopkg-output`, `kml` |
| Sorties OGR et tuiles vectorielles | `ogr-wfs`, `vectortiles` |
| Couverture Image Pyramid | `pyramid` |
| Import de données | `importer` |
| Styles YSLD, CSS et Chart Symbolizer | `ysld`, `css`, `charts` |
| Filtrage entre couches | `querylayer` |

La sélection comporte 14 extensions. L'extension raster GDAL n'est pas incluse.
Les sorties DXF, Excel et OGR concernent WFS ; WPS n'est pas installé.
L'entrée DXF exclut son JAR WPS facultatif avec `exclude_jars`, conformément
aux [instructions d'installation DXF](https://docs.geoserver.org/stable/en/user/extensions/dxf/).

OGR nécessite `gdal-bin` pour la commande `ogr2ogr`. Image Pyramid ajoute
`python3-gdal` pour l'outil de préparation `gdal_retile.py`. Ces paquets sont
installés selon la sélection lorsque l’archive préparée est utilisée ou lors
du lancement manuel du playbook des extensions.
Aucune liaison Java/JNI GDAL n'est nécessaire pour cette sélection.

Pour une extension supplémentaire, ajouter une entrée à la liste. Voici
l'entrée CSS déjà fournie :

```yaml
  - name: css
    url: https://downloads.sourceforge.net/project/geoserver/GeoServer/3.0.2/extensions/geoserver-3.0.2-css-plugin.zip
    checksum: sha256:fd067a425f883f9aafbeb555c5f0033daa45e55652df7ea53d2700cea68e402d
```

Utiliser une archive correspondant exactement à `geoserver_version` et calculer
son SHA-256 depuis le fichier téléchargé :

```bash
sha256sum geoserver-3.0.2-css-plugin.zip
```

La version et les archives sont référencées sur la
[page officielle GeoServer](https://geoserver.org/release/3.0.2/).

### Appliquer les changements sur un GeoServer installé

Depuis `ansible/` sur le poste de contrôle, simuler puis appliquer :

```bash
ansible-playbook playbooks/geoserver_extensions.yml -e @site.yml --ask-become-pass --check --diff
ansible-playbook playbooks/geoserver_extensions.yml -e @site.yml --ask-become-pass
```

Omettre `-e @site.yml` si ce fichier n'existe pas. Ce playbook ne demande aucun
secret applicatif et ne rejoue pas PostgreSQL, Studio ou la configuration du
catalogue. Si les mots de passe SSH/sudo sont dans le Vault, ajouter
`-e @secrets.vault.yml --ask-vault-pass`.

Le rôle dédié `geoserver_extensions` vérifie les empreintes et les bibliothèques
partagées avant de modifier le service. Il arrête GeoServer si des JAR changent,
installe uniquement les fichiers nouveaux ou modifiés, puis redémarre le service
et attend le retour de l'interface. Un second passage sans modification ne
redémarre pas GeoServer.

En simulation, les archives absentes du cache sont signalées sans téléchargement :
leur contenu sera vérifié lors de l'exécution réelle.

Le rôle installe et met à jour les extensions de la liste. Retirer une entrée
ne supprime pas ses JAR déjà installés, car certaines bibliothèques sont partagées.

### Vérifier l'installation

Ouvrir `http://<serveur>/geoserver/web/`, puis consulter l'état des modules.
Vérifier les formats de sortie dans les capacités WFS/WMS, les styles et l'option
Image Pyramid lors de la création d'un entrepôt raster. OGC API Features est
accessible sous `/geoserver/ogc/features/v1`.

## Chemins et versions

| Variable | Valeur par défaut | Utilité |
|---|---|---|
| `galaxy_install_dir` | `/var/www/mviewergalaxy` | Racine du site contenant l'accueil et les sources Mviewer |
| `mviewerstudio_install_dir` | `/srv/apps/mviewerstudio` | Sources de Studio et son virtualenv Python |
| `mviewer_apps_dir` | `/srv/data/mviewer/apps` | Configurations des cartes Mviewer |
| `mviewer_store_dir` | `/srv/data/mviewer/store` | Cartes enregistrées par Studio |
| `mviewer_public_dir` | `/srv/data/mviewer/public` | Cartes publiées par Studio |
| `geoserver_data_dir` | `/srv/data/geoserver/datadir` | Catalogue, données et configuration de sécurité GeoServer |
| `galaxy_logs_dir` | `/srv/logs` | Racine des journaux, avec un dossier par application |

Les liens Mviewer, nginx et les permissions de Studio suivent ces variables. Sauvegarder les
répertoires de données existants. Déplacer les données existantes avant de changer leur chemin : le
playbook ne les migre pas automatiquement.

Figer `mviewer_version` et `mviewerstudio_version` sur des tags ou SHA pour reproduire un
déploiement. Pour GeoServer, adapter ensemble `geoserver_version`, `geoserver_archive_checksum`, la
version des extensions, leurs URL et leurs empreintes.

`logging_rotate` définit le nombre d'archives de journaux conservées (14 par défaut).

## Exécuter un rôle seul ou une mise à jour

```bash
ansible-playbook playbooks/install.yml --tags check -e @site.yml --ask-become-pass
ansible-playbook playbooks/install.yml --tags postgres -e @site.yml -e @secrets.vault.yml --ask-vault-pass --ask-become-pass
ansible-playbook playbooks/install.yml --tags geoserver -e @site.yml -e @secrets.vault.yml --ask-vault-pass --ask-become-pass
ansible-playbook playbooks/upgrade_mviewer.yml -e @site.yml --ask-become-pass
```

Omettre `-e @site.yml` si aucun fichier de site n’a été créé, et `--ask-become-pass` si sudo ne
demande pas de mot de passe.

Les tags `postgres` et `geoserver` n’exigent pas les secrets Studio. GeoServer a besoin d’une base
PostGIS existante ; exécuter `postgres` au préalable si nécessaire. Les contrôles et la mise à jour
Mviewer ne demandent aucun secret applicatif ; charger le Vault s’il contient les mots de passe
SSH/sudo nécessaires à la connexion.
