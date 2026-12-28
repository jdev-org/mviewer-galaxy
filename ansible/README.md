# Installer Mviewer Galaxy avec Ansible

Suivre les étapes ci-dessous pour installer PostgreSQL/PostGIS, GeoServer, Mviewer, Mviewer Studio et nginx sur un serveur Debian ou Ubuntu avec systemd.

Les 14 extensions décrites dans la section [extensions GeoServer](#ajouter-ou-mettre-à-jour-les-extensions-geoserver) peuvent être intégrées à une archive préparée avant déploiement ou ajoutées manuellement après installation.

Studio est accessible sans authentification par défaut ; l'étape 6 permet l'activation d'OIDC avec un fournisseur externe.

Le playbook n'installe ni Docker ni Keycloak.

## 1. Vérifier les prérequis

Préparer le poste de contrôle et le serveur cible :

| Emplacement | Prérequis |
|---|---|
| Poste de contrôle | Ansible Core 2.16+, Python 3.11+ et unzip pour préparer GeoServer |
| Serveur cible | Debian 12+ ou Ubuntu 22.04+, avec systemd actif |
| Connexion | Accès SSH avec root ou un compte disposant de sudo |
| Python sur la cible | Python 3.11+ installé ou disponible dans les dépôts APT |
| Java sur la cible | Paquet `openjdk-21-jre-headless` disponible dans APT |
| Accès réseau de la cible | Dépôts Git, APT et Python, SourceForge et ses miroirs |

Le rôle `common` installe Python s'il est absent.

Aucune collection Ansible externe ni bibliothèque Python PostgreSQL supplémentaire n'est nécessaire.

Vérifier en particulier la disponibilité de Java 21 : certaines versions ciblées, dont Debian 12, nécessitent un dépôt adapté. Le rôle n'ajoute pas de dépôt APT.

Sur Ubuntu, le dépôt `universe` doit être disponible pour PostGIS.

Depuis la racine du dépôt, ouvrir le répertoire Ansible :

```bash
cd ansible
ansible --version
```

**Exécuter toutes les commandes Ansible de ce guide depuis `ansible/`**, afin de charger `ansible.cfg`, les rôles et les modules locaux.

Les commandes de contrôle des services seront à exécuter sur le serveur cible.

## 2. Renseigner le serveur dans l'inventaire

Modifier `inventories/dev/hosts.ini` avec les paramètres de la cible :

```ini
[galaxy]
production ansible_host=192.0.2.10 ansible_user=deploy
```

| Paramètre | Valeur à renseigner |
|---|---|
| `[galaxy]` | Conserver ce groupe, ciblé par les playbooks |
| `production` | Alias libre pour identifier le serveur |
| `ansible_host` | Remplacer `192.0.2.10` par l'adresse IP ou le domaine de la cible |
| `ansible_user` | Remplacer `deploy` par le compte SSH disposant de sudo |
| `ansible_port` | Ajouter ce paramètre si SSH n'écoute pas sur le port 22 |
| `ansible_ssh_private_key_file` | Ajouter le chemin de la clé privée si nécessaire |

Vérifier que le serveur apparaît dans le groupe `galaxy` :

```bash
ansible-inventory --graph
```

Pour utiliser un inventaire distinct, créer par exemple `inventories/production/hosts.ini`, puis ajouter `-i inventories/production/hosts.ini` à chaque commande Ansible du guide.

## 3. Créer la configuration du site

Depuis `ansible/`, copier l’exemple commenté fourni, sans secrets :

```bash
cp site.example.yml site.yml
```

Adapter ensuite `site.yml`. Le fichier couvre les comptes de service, les chemins, PostgreSQL, le portail optionnel et GeoServer. Exemple de paramètres publics :

```yaml
nginx_server_name: cartes.example.org
nginx_http_port: 80
galaxy_public_scheme: http
mviewerstudio_auth_mode: public
# Remplacer ces branches par des tags ou SHA pour figer le déploiement.
mviewer_version: master
mviewerstudio_version: oauth2-proxy-keycloak
```

Remplacer `cartes.example.org` par le domaine public du site et faire pointer son DNS vers le serveur.

Adapter le port HTTP si un autre service utilise déjà le port 80.

Pour une URL publique HTTPS, utiliser le playbook optionnel `configure_https.yml` (voir [la configuration HTTPS](#configurer-https-avec-lets-encrypt)), ou un terminateur TLS devant nginx avec `galaxy_public_scheme: https`. Cette variable seule ne configure pas TLS.

Avec un terminateur TLS externe, restreindre l'accès HTTP au proxy de confiance.

Pour personnaliser d'autres paramètres, consulter les fichiers suivants puis reporter les valeurs souhaitées dans `site.yml` :

| Fichier | Paramètres disponibles |
|---|---|
| `group_vars/all/common.yml` | Comptes système, chemins partagés, paquets communs, schéma public |
| `group_vars/all/mviewer.yml` | Dépôt et version Git, répertoires apps/store/public |
| `group_vars/all/mviewerstudio.yml` | Dépôt et version Git, Gunicorn, chemins, paramètres OIDC publics |
| `group_vars/all/nginx.yml` | Nom du serveur, port HTTP, journaux et options HTTPS |
| `group_vars/all/postgres.yml` | Paquets, base et utilisateur par défaut, port, socket, template pg_hba |
| `group_vars/all/geoserver.yml` | Version, empreinte de l'archive, Java, chemins, ports, catalogue PostGIS |
| `group_vars/all/geoserver_extensions.yml` | Liste des extensions, URL et empreintes SHA-256 |

Les deux playbooks principaux chargent explicitement ces fichiers, même avec un autre inventaire.

Les valeurs de `-e @site.yml` les remplacent. Si plusieurs fichiers `-e @…` définissent une même variable, le dernier a priorité.

Les sources sont clonées sur la cible depuis les dépôts configurés.

Les fichiers de `home/`, `header/` et `catalogue/` sont copiés depuis le dépôt local du poste de contrôle. Conserver ces trois répertoires à côté de `ansible/` avant de lancer l’installation.

Les modifications locales des sous-modules ne sont pas transférées.

## 4. Préparer les accès PostgreSQL

Choisir dans `site.yml` si Ansible doit installer les paquets PostgreSQL/PostGIS :

```yaml
postgres_install: true # Valeur par défaut.
```

Pour utiliser une installation existante sans installer de paquets PostgreSQL/PostGIS :

```yaml
postgres_install: false
postgres_port: 5432
postgres_socket_dir: /var/run/postgresql
```

Avec `false`, le serveur et les paquets PostGIS doivent déjà être présents sur la cible. Un cluster absent ou incompatible bloque le déploiement, y compris en simulation. Le contrôle APT du tag `check` ignore alors les paquets PostgreSQL/PostGIS. La vérification des versions, la création ou réutilisation de la base, la gestion du compte SQL, des journaux et des accès réseau restent actives.

Avec `postgres_install: true`, le rôle détecte les clusters installés avant de choisir les paquets. Si un cluster existe sur `postgres_port`, il conserve sa version majeure et installe les paquets PostGIS correspondants, sans installer une autre version majeure de PostgreSQL. Seul ce cluster est démarré et sa configuration est adaptée. Si des clusters existent mais qu’aucun ne correspond au port demandé, le déploiement s’arrête : choisir le bon `postgres_port` dans `site.yml`.

La détection accepte les sorties `pg_lsclusters --json` contenant `configdir` sans `configfile` : le rôle en déduit le chemin `configdir/postgresql.conf` pour configurer les journaux du cluster et gérer son redémarrage.

Les versions minimales acceptées sont configurables dans `site.yml` :

```yaml
postgres_minimum_version: 14
postgres_minimum_postgis_version: 3
```

Le serveur et la version de PostGIS déjà activée dans la base sont vérifiés avant toute écriture SQL. Une version incompatible bloque le déploiement ; aucune migration de cluster ni mise à niveau de l’extension existante n’est lancée. Si `postgres_database` existe, elle est réutilisée avec ses tables et ses données. Sinon, elle est créée. PostGIS est activé dans cette base (`postgres_database`) par `CREATE EXTENSION IF NOT EXISTS postgis`, exécuté avec le compte administrateur `postgres`, seulement si l’extension est absente. Relancer le rôle avec le tag `postgres` permet aussi d’activer l’extension sur une base déjà créée. Le rôle continue d’aligner le compte SQL, son mot de passe et les propriétaires de la base et du schéma `public` sur les paramètres configurés. Le résultat indique la base créée ou réutilisée et les versions PostgreSQL/PostGIS retenues.

Définir les interfaces du serveur et les clients autorisés dans `site.yml` :

```yaml
# IP présentes sur le serveur PostgreSQL, pas celles des clients.
postgres_listen_addresses:
  - 127.0.0.1
  - '::1'
  - 192.0.2.20

# IP ou réseaux des clients autorisés à accéder à la base SIG.
postgres_allowed_clients:
  - 192.0.2.10/32
  - 10.0.0.0/24
  - '2001:db8::10/128'
```

Il vous faudra remplacer ces exemples par les adresses de votre installation.

Conserver ensuite `127.0.0.1` si GeoServer se connecte à PostgreSQL sur cette adresse.

Ansible remplace la valeur de `listen_addresses` et retire les anciennes définitions actives ainsi que les marqueurs de son ancien bloc réseau. Une seule définition active est conservée dans `postgresql.conf`.

`listen_addresses` définit où le serveur écoute ; les IP clientes se renseignent uniquement dans `postgres_allowed_clients`. Pour une IP seule, utiliser `/32` en IPv4 ou `/128` en IPv6.

Par défaut, `postgres_listen_addresses: ['127.0.0.1', '::1']` limite l'écoute aux interfaces locales et `postgres_allowed_clients: []` n'ajoute aucun client distant. Le template conserve l'administration locale et les accès locaux de GeoServer, et insère les clients avant les règles de refus pour la base et l'utilisateur SIG.

Le template remplace entièrement le `pg_hba.conf` du serveur sélectionné par `postgres_port` : reporter les règles nécessaires d'une installation existante. Pour utiliser un autre template, définir `postgres_hba_template` dans `site.yml` ; ce template personnalisé doit prendre en compte `postgres_allowed_clients`.

Pour appliquer ces paramètres sur un serveur installé :

```bash
ansible-playbook playbooks/install.yml --tags postgres -e @site.yml -e @secrets.vault.yml --ask-vault-pass --ask-become-pass
```

Adapter le pare-feu pour autoriser les connexions souhaitées au port PostgreSQL, **5432** par défaut.

Les changements d'écoute entraînent le redémarrage du cluster actif concerné ; les règles `pg_hba.conf` sont validées puis rechargées.

## 5. Renseigner et chiffrer les secrets

### Créer le fichier une seule fois

Pour une nouvelle installation :

```bash
cp secrets.example.yml secrets.vault.yml
chmod 600 secrets.vault.yml
```

Si le Vault existe déjà, conserver son contenu et l'ouvrir avec `ansible-vault edit secrets.vault.yml`.

### Renseigner les valeurs obligatoires

Générer une clé de session Studio sur le poste de contrôle :

```bash
python3 -c 'import secrets; print(secrets.token_hex(32))'
```

Ouvrir `secrets.vault.yml` dans l'éditeur et compléter les valeurs :

| Variable | Valeur à renseigner |
|---|---|
| `postgres_database` | Base SIG à créer ; `donneessig` par défaut |
| `postgres_username` | Propriétaire SQL de la base et du schéma `public` ; `usersig` par défaut |
| `postgres_password` | Mot de passe SQL non vide, partagé avec GeoServer |
| `geoserver_admin_username` | Compte administrateur REST souhaité si `geoserver_manage_admin: true`, sinon compte existant |
| `geoserver_admin_password` | Mot de passe souhaité si la gestion du compte est activée, sinon mot de passe actuel ; obligatoire dès la première installation |
| `mviewerstudio_secret_key` | Clé générée ci-dessus, d'au moins 32 caractères, requise même en mode `public` |

Par défaut (`geoserver_manage_admin: false`), renseigner les accès actuels : `admin` / `geoserver` sur une distribution vierge officielle. Pour remplacer ce compte automatiquement, fournir les accès souhaités dans ces deux variables et le mot de passe actuel dans `geoserver_bootstrap_admin_password`, comme décrit ci-dessous.

Les noms PostgreSQL acceptent de 1 à 63 caractères minuscules, chiffres et underscores, sans chiffre initial.

Les mots de passe suivent la syntaxe YAML et sont transmis sans interprétation shell.

Les comptes SQL sont distincts des comptes Linux et SSH.

Si la connexion exige des mots de passe SSH ou sudo, les variables facultatives `ansible_password` et `ansible_become_password` peuvent également être placées dans le Vault.

Conserver les clés SSH sur le poste de contrôle.

### Remplacer automatiquement l’administrateur GeoServer

Dans `site.yml`, activer la gestion du compte et désigner l’ancien utilisateur :

```yaml
geoserver_manage_admin: true
geoserver_bootstrap_admin_username: admin
geoserver_remove_bootstrap_admin: true
```

Dans `secrets.vault.yml`, définir les nouveaux accès et le mot de passe actuel de l’ancien compte :

```yaml
geoserver_admin_username: administrateur_cartes
geoserver_admin_password: "" # Nouveau mot de passe à renseigner.
geoserver_bootstrap_admin_password: "" # Mot de passe ACTUEL de l’ancien compte.
```

Sur une distribution vierge officielle, l’ancien compte est `admin` et son mot de passe initial est `geoserver`. Sur une installation existante, fournir ses accès actuels. Créer/chiffrer le Vault selon la section suivante, puis lancer l’installation ou uniquement le rôle GeoServer :

```bash
ansible-playbook playbooks/install.yml --tags geoserver \
  -e @site.yml -e @secrets.vault.yml --ask-vault-pass --ask-become-pass
```

Ansible crée ou répare le nouveau compte, l’active et lui attribue le rôle `ADMIN` du service de rôles `default`. Il vérifie les nouveaux identifiants sur l’API des utilisateurs, réservée aux administrateurs, puis supprime les associations de rôles et l’ancien utilisateur. Si la vérification échoue, l’ancien compte est conservé. Les relances essaient d’abord le nouvel administrateur : le mot de passe de l’ancien compte peut être retiré du Vault après migration réussie.

Le nouveau nom doit être distinct de l’ancien si sa suppression est activée. `geoserver_remove_bootstrap_admin: false` permet de conserver l’ancien compte, ou de changer uniquement le mot de passe en gardant le même nom. Pour une sécurité personnalisée, adapter `geoserver_admin_user_service`, `geoserver_admin_role_service` et `geoserver_admin_role` à des services modifiables. Cette étape est ignorée en simulation `--check`, comme les autres opérations dépendant du serveur démarré. Sans `geoserver_manage_admin: true`, Ansible utilise un administrateur existant.

### Chiffrer le fichier complété

Après avoir enregistré les vraies valeurs :

```bash
ansible-vault encrypt secrets.vault.yml
```

Choisir et conserver le mot de passe Vault : il sert à déchiffrer le fichier et est distinct des mots de passe des services et de sudo. Pour toute modification ultérieure :

```bash
ansible-vault edit secrets.vault.yml
```

Les fichiers `*.vault.yml` sont ignorés par Git.

Le suffixe ne chiffre pas le fichier et ne le charge pas automatiquement : les commandes de déploiement utiliseront `-e @secrets.vault.yml --ask-vault-pass`.

Les tâches sensibles utilisent `no_log`.

Sur la cible, Studio reçoit ses secrets via `/etc/mviewerstudio/environment`, réservé à root (`0600` dans un répertoire `0700`), dont le rendu est également exclu de `--diff`.

Le Vault protège le fichier source sur le poste de contrôle ; les services utilisent leurs propres mécanismes de stockage sur la cible.

## 6. Activer OIDC si nécessaire

Pour conserver Studio sans authentification, laisser `mviewerstudio_auth_mode: public` et passer à l'étape 7.

Pour activer OIDC, modifier `site.yml` :

```yaml
mviewerstudio_auth_mode: authlib
```

Ouvrir le Vault avec `ansible-vault edit secrets.vault.yml`, puis renseigner `mviewerstudio_oidc_issuer` et `mviewerstudio_oidc_client_secret`.

Le client utilise `mviewerstudio_oidc_client_id: mviewerstudio` par défaut ; adapter cette valeur si nécessaire. Les paramètres OIDC ne sont vérifiés et écrits qu'en mode `authlib`.

Configurer le fournisseur externe, par exemple Keycloak :

| Paramètre | Configuration attendue |
|---|---|
| Client | Client confidentiel `mviewerstudio`, avec le secret renseigné dans le Vault |
| Callback | `https://cartes.example.org/mviewerstudio/auth/callback`, à adapter au domaine, au schéma et au préfixe |
| Déconnexion | Autoriser `https://cartes.example.org/accueil/`, à adapter au domaine et au schéma publics |
| Accès utilisateur | Groupe `MVIEWER_ACCESS` par défaut |
| Organisation | Claim attendu par `mviewerstudio_oidc_claims_mapping` |

Vérifier que l'issuer et son endpoint de découverte sont accessibles depuis la cible.

Les groupes, claims et scopes sont configurables avec les variables `mviewerstudio_oidc_*`.

## 7. Contrôler la cible avant l'installation

Depuis le poste de contrôle :

```bash
ansible-playbook playbooks/install.yml --syntax-check
ansible-playbook playbooks/install.yml --tags check -e @site.yml --ask-become-pass
```

Le contrôle vérifie les droits root/sudo, le système et systemd, Python, les paquets APT (dont Java 21, PostgreSQL/PostGIS et logrotate) et l'accès aux dépôts Git. Si Git est absent, sa vérification est différée après son installation par `common`, avant le clonage.

Le tag `check` fonctionne sans Python installé et ne demande aucun secret applicatif. Si les mots de passe SSH/sudo sont dans le Vault, ajouter `-e @secrets.vault.yml --ask-vault-pass` à la commande de contrôle.

Attendre un résultat sans échec avant de poursuivre.

Le contrôle ne modifie pas l'état installé ni les caches APT : les téléchargements utilisent un répertoire temporaire supprimé en fin d'exécution.

Les vérifications réseau sont rejouées à chaque passage, y compris avec `--check`, et restent à `changed=0`.

Les paquets déjà satisfaits ne sont pas téléchargés à nouveau.

## 8. Simuler puis déployer

### Simuler les changements

Si Python est déjà installé sur la cible :

```bash
ansible-playbook playbooks/install.yml -e @site.yml -e @secrets.vault.yml --ask-vault-pass --ask-become-pass --check --diff
```

La simulation ignore notamment les installations pip, le provisionnement SQL et les actions sur les services. Pour GeoServer, elle ignore l'extraction, l'initialisation des données et le rendu du service. Elle ne valide ni le démarrage des applications ni leurs dépendances Python.

Si Python est absent, utiliser le contrôle de l'étape 7, puis lancer directement le déploiement pour permettre son installation.

### Appliquer le déploiement

```bash
ansible-playbook playbooks/install.yml -e @site.yml -e @secrets.vault.yml --ask-vault-pass --ask-become-pass
```

| Option | Usage |
|---|---|
| `-e @site.yml` | Charger les paramètres du site |
| `-e @secrets.vault.yml` | Charger les secrets chiffrés |
| `--ask-vault-pass` | Demander le mot de passe de déchiffrement Vault |
| `--ask-become-pass` | Demander le mot de passe sudo ; omettre si sudo n'en exige pas ou s'il est fourni dans le Vault |
| `--check --diff` | Prévoir les changements et afficher les différences des tâches non masquées |

Le playbook exécute les rôles dans cet ordre : `check`, `common`, `postgres`, `geoserver`, `mviewer`, `mviewerstudio`, `nginx`.

Il crée la base SIG, son propriétaire et PostGIS, puis le workspace GeoServer `donnessig` et l'entrepôt `postgis`, connecté au schéma `public` de la base. La connexion SQL est vérifiée sans publier automatiquement de couches.

Attendre un récapitulatif avec `failed=0` et `unreachable=0`, puis passer aux contrôles de l'étape 9.

Une nouvelle exécution conserve les données et applique les changements de configuration et de sources ; elle peut mettre à jour les dépendances Studio et redémarrer les services concernés.

## 9. Vérifier les services et ouvrir les applications

Les URL `/accueil/` et `/catalogue/` supposent `galaxy_home_enabled: true` dans `site.yml`. Par défaut, le portail est désactivé et `/` mène à `/mviewer/`.

Sur le **serveur cible**, vérifier les services et la base :

```bash
sudo systemctl status nginx mviewerstudio geoserver postgresql
sudo nginx -t
psql -h 127.0.0.1 -U usersig -d donneessig -W --command='SELECT PostGIS_Full_Version();'
curl -I http://127.0.0.1:5007/mviewerstudio/
curl -I http://127.0.0.1:8080/geoserver/web/
```

Adapter le compte SQL, la base, les ports et le préfixe si les valeurs par défaut ont été remplacées.

Le mot de passe demandé par `psql` est `postgres_password`.

Depuis le navigateur, ouvrir les URL suivantes en remplaçant `<serveur>` par le domaine configuré dans `nginx_server_name` :

| Brique | URL ou adresse | Port par défaut | Version configurée |
|---|---|---|---|
| Accueil nginx | `http://<serveur>/accueil/` | 80 | Paquet APT de la cible |
| Catalogue | `http://<serveur>/catalogue/` | 80 via nginx | Fichiers statiques du dépôt |
| Mviewer | `http://<serveur>/mviewer/` | 80 via nginx | Branche `master` |
| Mviewer Studio | `http://<serveur>/mviewerstudio/` | 80 → 5007 local | Branche `oauth2-proxy-keycloak` |
| GeoServer | `http://<serveur>/geoserver/web/` | 80 → 8080 local | 3.0.2 avec Java 21 |
| PostgreSQL / PostGIS | `<serveur>:5432`, selon les accès autorisés | 5432 | Paquets APT de la cible |

Studio et GeoServer écoutent sur `127.0.0.1`.

nginx publie leurs URL ; `/` redirige vers `/accueil/`. Son site par défaut est désactivé, les autres sites sont conservés.

Adapter le schéma et le port des URL si HTTPS ou un autre port HTTP a été configuré.

Dans Studio, vérifier l'enregistrement et la publication d'une carte. En mode `authlib`, vérifier d'abord la redirection vers le fournisseur OIDC et la connexion.

Dans GeoServer, vérifier le workspace `donnessig` et l'entrepôt `postgis`.

Sur une installation vierge, remplacer les accès initiaux avant publication, avec `geoserver_manage_admin: true` ou manuellement dans l'interface. Le Vault doit contenir les accès du nouvel administrateur pour les prochaines exécutions.

En cas d'échec, consulter le [guide de dépannage](../docs/src/content/docs/guides/ansible/depannage.md).

## Gérer les cartes depuis un dépôt Git

Renseigner dans `site.yml` le dépôt contenant les cartes à sa racine :

```yaml
mviewer_apps_repository: https://github.com/votre-organisation/cartes.git
mviewer_apps_version: main # Branche, tag ou SHA ; HEAD par défaut.
# mviewer_apps_dir: /srv/data/mviewer/apps
```

Lorsque `mviewer_apps_repository` est renseigné, `install.yml` clone ou actualise le dépôt après l'installation de Mviewer, avant Studio et nginx. Une valeur vide conserve le comportement sans dépôt. Le clonage utilise aussi le Vault chargé par la commande d'installation.

Depuis `ansible/`, actualiser les cartes seules :

```bash
ansible-playbook playbooks/update_apps.yml -e @site.yml --ask-become-pass
```

Ce playbook est indépendant du portail et ne redémarre aucun service. Il utilise le compte `galaxy_user` (`mviewer` par défaut), qui doit disposer des accès Git sur la cible pour un dépôt privé, y compris les clés SSH et les hôtes connus. Il suppose que l’installation a déjà préparé Git et le compte de service.

Pour un dépôt privé HTTPS, ajouter dans le Vault :

```yaml
mviewer_apps_git_username: votre-identifiant
mviewer_apps_git_token: votre-jeton
```

Utiliser un jeton limité à la lecture du dépôt. Garder l'URL HTTPS sans identifiants dans `mviewer_apps_repository`, puis charger aussi les secrets :

```bash
ansible-playbook playbooks/update_apps.yml -e @site.yml \
  -e @secrets.vault.yml --ask-vault-pass --ask-become-pass
```

Les deux variables sont facultatives pour un dépôt public ou SSH et obligatoires ensemble pour l'authentification HTTPS. Un script `GIT_ASKPASS` temporaire lit les secrets depuis l'environnement du processus Git, sans les écrire dans le script ni dans l'URL du dépôt. Les credential helpers sont désactivés pour cette commande, les journaux et diffs Git sont masqués, et le script est supprimé après succès ou échec. La préparation et le nettoyage du script s'exécutent avec les privilèges administrateur ; seul Git s'exécute sous le compte de service, avec le pipelining SSH activé pour éviter le partage de modules temporaires entre deux utilisateurs sans privilèges. Aucun paquet ACL ni accès public aux fichiers n'est nécessaire. La vérification TLS reste active. En mode jeton, les sous-modules ne sont pas synchronisés pour éviter de leur transmettre les identifiants. La simulation vérifie aussi l'accès distant et crée puis supprime ce script temporaire.

Le premier clonage exige un dossier vide ou absent. Si l’installation a déjà créé `default.xml`, sauvegarder et déplacer ce fichier avant le clonage ; faire de même pour les autres fichiers existants. Aucun fichier existant n’est supprimé automatiquement. Pour un dépôt déjà présent, les modifications locales suivies par Git bloquent la mise à jour ; les résoudre avant de relancer le playbook. Ansible ne crée pas de commit et ne pousse pas les cartes vers le dépôt distant.

Si `mviewer_apps_dir` est personnalisé, utiliser aussi cette valeur lors du déploiement complet pour adapter le lien exposé par Mviewer.

## Installer sans page d’accueil

Le portail est désactivé par défaut : `/` redirige vers `/mviewer/`. Pour installer l’accueil, l’en-tête partagé et le catalogue, définir `galaxy_home_enabled: true` dans `site.yml`. Pour conserver le déploiement sans portail :

```yaml
galaxy_home_enabled: false
```

Charger ce fichier avec `-e @site.yml` lors de l’installation. Ansible ignore la copie des trois répertoires et de la carte de repli. nginx redirige `/` vers `/mviewer/` ; les retours Studio utilisent aussi cette destination.

Sur une cible déjà installée, rejouer le déploiement complet avec le même `site.yml` pour adapter nginx et l’environnement Studio. Les fichiers statiques déjà présents sont conservés sur disque, mais ne sont plus exposés par nginx. `update_home.yml` ignore la copie lorsque cette option est désactivée ; il ne modifie pas les routes du serveur.

## Personnaliser et redéployer l’accueil

Cette section suppose `galaxy_home_enabled: true` dans le fichier `site.yml` chargé lors du déploiement et des mises à jour.

Le rôle `nginx` déploie les sources locales sans les interpréter comme des templates Jinja : les scripts JavaScript et les templates du catalogue sont conservés à l’identique.

| Source sur le poste de contrôle | Destination par défaut | Usage |
|---|---|---|
| `home/` | `/var/www/mviewergalaxy/home/` | Page d’accueil, image, carrousel et `home/config.js` |
| `header/` | `/var/www/mviewergalaxy/header/` | Navigation, session, thème et configuration partagés |
| `catalogue/` | `/var/www/mviewergalaxy/catalogue/` | Catalogue, logos, favoris et templates |

Modifier `header/config.js` pour le nom, le logo et les liens de navigation. Modifier `home/config.js` pour l’image de l’accueil, et `catalogue/data.json` pour les cartes et leurs favoris.

Lorsque le catalogue est vide, l’accueil propose `/apps/default.xml`. Le rôle `nginx` installe cette carte depuis `resources/mviewer/apps/default.xml` seulement si elle est absente de `mviewer_apps_dir`. Une carte existante est conservée. Pour fournir un autre exemple initial, définir `mviewer_default_map_source` dans `site.yml` avant le premier déploiement.

Lorsqu'un dossier `apps`, `store` ou `public` doit être remplacé par un lien, son contenu est déplacé vers la sauvegarde configurée dans `mviewer_shared_directories` (par exemple `mviewer.apps-backup`). L'option `force_replace_backup: true`, activée par défaut, supprime l'ancienne sauvegarde si elle existe avant d'y déplacer le dossier actuel. Définir `force_replace_backup: false` dans `site.yml`, ou passer `-e '{"force_replace_backup": false}'`, pour bloquer le remplacement si une sauvegarde existe déjà.

Les destinations se configurent avec `galaxy_home_dir`, `galaxy_header_dir` et `galaxy_catalogue_dir`. Les sources se configurent avec les variables `galaxy_home_source_dir`, `galaxy_header_source_dir` et `galaxy_catalogue_source_dir` dans `site.yml`.

Sur un serveur déjà installé, recopier les configurations, couleurs, images et fichiers statiques depuis `ansible/` :

```bash
ansible-playbook playbooks/update_home.yml -e @site.yml --ask-become-pass
```

Omettre `-e @site.yml` s’il n’existe pas. Aucun secret applicatif n’est nécessaire pour ce playbook ; charger le Vault si les mots de passe SSH/sudo s’y trouvent.

Le playbook met à jour `home/`, `header/` et `catalogue/` uniquement. Aucun redémarrage de service n’est nécessaire ; recharger la page dans le navigateur. Ajouter `--check --diff` pour prévisualiser les changements. Pour modifier aussi les routes ou la configuration nginx, utiliser `playbooks/install.yml --tags nginx`.

Pour le conteneur de test :

```bash
ansible-playbook playbooks/update_home.yml -i "$MVIEWER_TEST_DIR/hosts.ini"
```

Ajouter `-e @site.yml` si les chemins de déploiement ont été personnalisés. Les variables de connexion placées dans le Vault se chargent avec `-e @"$MVIEWER_TEST_DIR/vars.json" --ask-vault-pass`.

La racine `/` redirige vers `/accueil/`. Les chemins `/assets/` et `/config.js` servent les ressources de l’accueil ; `/header/` et `/catalogue/` servent les deux autres répertoires. Le lien Studio pointe directement vers `/mviewerstudio/`. Si son préfixe est personnalisé, adapter ce lien dans `header/config.js`, `home/index.html` et `catalogue/index.html`. Les routes `/portal/login`, `/portal/logout` et `/portal/session` utilisent le préfixe Studio configuré.

En mode OIDC, la configuration Studio renvoie les visiteurs anonymes vers `/accueil/`. La connexion depuis l’en-tête revient à l’accueil, et nginx adapte le retour après déconnexion vers `/accueil/`. Autoriser cette URL publique dans les URI de retour après déconnexion du fournisseur OIDC. Ces changements Studio s’appliquent avec le déploiement complet de l’étape 8.

## Configuration nginx dédiée à Galaxy

Le rôle crée `/etc/nginx/sites-available/mviewergalaxy` et son lien dans `/etc/nginx/sites-enabled/mviewergalaxy`. Il laisse le site `default`, les autres sites et `/etc/nginx/nginx.conf` inchangés. Le domaine configuré dans `nginx_server_name` sélectionne le site Galaxy.

Les journaux Galaxy sont définis dans ce site uniquement ; leur rotation utilise `/etc/logrotate.d/mviewergalaxy-nginx`, sans remplacer `/etc/logrotate.d/nginx`. Avant toute installation, Ansible contrôle `nginx_http_port`. Si le port est occupé, il s'arrête et demande de modifier cette valeur dans le `site.yml` chargé, par exemple `nginx_http_port: 8081`. Aucun port alternatif n'est choisi automatiquement. Les relances sont autorisées si nginx utilise déjà ce port pour le site Galaxy identifié par son marqueur Ansible. Le contrôle est aussi exécuté avec `--tags check`, en simulation, et lors d'un déploiement `--tags nginx` seul. Il nécessite `ss` (paquet `iproute2`) sur la cible.

Sur un port alternatif, adapter l'URL et le pare-feu, par exemple `http://cartes.example.org:8081/mviewerstudio/`. Le playbook de certificat local exige toujours le port 80 : avec un autre port, laisser `nginx_https_enabled: false` et utiliser si nécessaire un terminateur TLS externe.

Le fichier du site est sauvegardé automatiquement avant chaque modification (`backup: true`). Pour une sauvegarde manuelle sur la cible :

```bash
sudo cp -a /etc/nginx/sites-available/mviewergalaxy ~/mviewergalaxy.conf.backup
```

Si l'ancien fichier `mviewer-galaxy` porte le marqueur `# Géré par Ansible.`, le rôle le sauvegarde en `mviewer-galaxy.backup`, active le nouveau site puis retire l'ancien fichier et son lien pour éviter les doublons. Un ancien fichier sans ce marqueur reste intact. Les sauvegardes ne sont pas activées ni supprimées par `uninstall.yml`. La désinstallation retire le nouveau site et, s'il est identifié comme géré, l'ancien ; elle laisse `default` et les autres sites en place.

L'ancienne règle de rotation dans `/etc/logrotate.d/nginx` est déplacée vers `/etc/nginx/nginx.logrotate.galaxy.backup` uniquement si elle porte le marqueur Ansible et cible les journaux Galaxy, afin d'éviter deux règles pour les mêmes fichiers. Une règle nginx sans ces deux indices reste intacte.

Les modifications globales faites par une ancienne version du rôle (journaux nginx et retrait du lien `default`) ne sont pas restaurées automatiquement : utiliser une sauvegarde de la configuration précédente si nécessaire.

## Configurer HTTPS avec Let's Encrypt

`install.yml` appelle `playbooks/configure_https.yml` en fin d'installation, après le déploiement et le démarrage de nginx. Cette étape reste désactivée par défaut : avec `nginx_https_enabled: false`, le playbook HTTPS seul ne modifie rien. Un déploiement complet avec cette valeur régénère toutefois le site sans TLS. Avec `true`, l'installation complète configure aussi HTTPS ; aucune commande supplémentaire n'est nécessaire. Le playbook reste exécutable seul pour configurer ou renouveler le certificat sur une installation existante. Le tag `https` permet de cibler cette étape ; les exécutions limitées à `--tags postgres`, `geoserver`, `check` ou `nginx` ne lancent pas l'émission du certificat.

| Variable | Valeur par défaut | Utilité |
|---|---|---|
| `nginx_https_enabled` | `false` | `true` active le playbook et la gestion TLS locale par le template nginx. |
| `nginx_https_email` | Chaîne vide | Adresse de contact obligatoire si Certbot gère le certificat. |
| `nginx_https_certificate_name` | `nginx_server_name` | Nom du certificat sous `/etc/letsencrypt/live/`. |
| `nginx_https_manage_certificate` | `true` | `false` réutilise un certificat existant sans installer ni lancer Certbot, ni modifier le renouvellement. |
| `nginx_https_certificate_path` | `/etc/letsencrypt/live/{{ nginx_https_certificate_name }}/fullchain.pem` | Chemin du certificat sur le serveur. |
| `nginx_https_private_key_path` | `/etc/letsencrypt/live/{{ nginx_https_certificate_name }}/privkey.pem` | Chemin de la clé privée sur le serveur. |
| `galaxy_public_scheme` | `http` | Doit valoir `https` pour ce playbook. |
| `nginx_http_port` | `80` | Doit rester à `80` pour la validation HTTP. |

Le playbook vérifie que Galaxy est installé, puis installe les paquets libres `certbot` et `python3-certbot-nginx` via APT s'ils sont absents. Les paquets déjà présents sont conservés (`state: present`). Avec `nginx_https_enabled: false`, aucune vérification distante ni installation de paquet n'est effectuée.

Le DNS doit pointer vers la cible et les ports 80/443 doivent être accessibles. Si un AAAA existe, l'IPv6 doit aussi joindre la cible. Le lancement activé accepte les conditions Let's Encrypt.

Pour terminer TLS directement dans nginx avec un certificat déjà installé :

```yaml
nginx_https_enabled: true
nginx_https_manage_certificate: false
galaxy_public_scheme: https
nginx_https_certificate_path: /etc/letsencrypt/live/cartes.example.org/fullchain.pem
nginx_https_private_key_path: /etc/letsencrypt/live/cartes.example.org/privkey.pem
```

Adapter les deux chemins à la VM. Nginx écoute sur 443 et redirige HTTP vers HTTPS. Dans ce mode, aucune adresse de contact n'est requise. L'installation vérifie les fichiers avant de modifier le site et échoue s'ils sont absents. Le renouvellement reste géré par le mécanisme existant sur le serveur.

Pour conserver un terminateur TLS externe, laisser `nginx_https_enabled: false` et définir uniquement `galaxy_public_scheme: https`.

Dans `site.yml` :

```yaml
nginx_https_enabled: true
nginx_https_email: admin@example.org # À remplacer par votre adresse.
galaxy_public_scheme: https
```

Pour relancer uniquement HTTPS sur une installation existante, depuis `ansible/` :

```bash
ansible-playbook playbooks/configure_https.yml -e @site.yml --ask-become-pass --check --diff
ansible-playbook playbooks/configure_https.yml -e @site.yml --ask-become-pass
```

Avec un inventaire distinct, conserver les mêmes fichiers de site et de secrets que pour l’installation. Par exemple :

```bash
ansible-playbook playbooks/configure_https.yml \
  -i inventories/production/hosts.ini -e @site.yml --ask-become-pass
```

Aucun secret applicatif n’est requis. Si le Vault contient les mots de passe SSH ou sudo, ajouter `-e @secrets.vault.yml --ask-vault-pass`. Le playbook réutilise le certificat nommé par `nginx_server_name`, le renouvelle s'il arrive à échéance, configure nginx sur 443 en IPv4/IPv6 et redirige HTTP vers HTTPS. Pour un certificat nommé autrement, définir `nginx_https_certificate_name` avec le nom existant (par exemple `cartes.example.org-0001`). Il active `certbot.timer` et un hook de validation/rechargement nginx après renouvellement, suivant la [documentation Certbot](https://eff-certbot.readthedocs.io/en/stable/using.html#renewing-certificates).

Conserver `nginx_https_enabled: true` dans le fichier chargé aux déploiements suivants pour conserver TLS. Avant la première émission du certificat, le rôle nginx conserve une écoute HTTP pour permettre la validation Let's Encrypt ; l'installation complète lance ensuite automatiquement la configuration HTTPS. Avec `false`, ce playbook ignore toute opération. Rejouer `install.yml --tags nginx` avec `false` retire l'écoute TLS locale et la redirection, sans supprimer les certificats ni arrêter leur renouvellement.

`--check --diff` vérifie les paquets et prévoit leur installation sans les installer ni actualiser le cache APT. Il prévisualise le template selon les certificats déjà présents, sans émission ni test de renouvellement. Après application, vérifier :

```bash
curl -4 -IL --max-time 15 https://cartes.example.org/mviewerstudio/
sudo certbot renew --dry-run
sudo systemctl status certbot.timer
```

Exécuter `curl` depuis le poste de contrôle ; exécuter les commandes `sudo` sur la cible. Si le domaine possède un AAAA, tester aussi `curl -6 -IL` avec la même URL. Un refus sur le port 443 signifie qu'aucune négociation de certificat n'a commencé : vérifier l'écoute nginx et le pare-feu avant le certificat.

## Ajouter ou mettre à jour les extensions GeoServer

La composition Docker utilise l’image officielle avec des extensions montées depuis un dossier ou volume et réutilise les modules de configuration REST : voir le [guide GeoServer et PostGIS avec Docker](../docs/src/content/docs/guides/geoserver-docker.md). Le playbook `playbooks/configure_geoserver.yml` configure uniquement les administrateurs et le catalogue d’un serveur Docker ou distant, sans systemd. Pour remplacer uniquement le compte par défaut sans configurer PostGIS, lancer `ansible-playbook playbooks/geoserver_admin.yml` après avoir renseigné `docker/.envs-geoserver` depuis son modèle. Ce playbook réutilise la même tâche de création, de validation des nouveaux accès et de suppression de l’ancien compte.

### Préparer l’archive GeoServer avec ses extensions

La première installation prépare automatiquement l’archive sur le poste de contrôle (`geoserver_prepare_archive: true` par défaut), y compris avec `install.yml --tags geoserver`. Il n’est pas nécessaire de lancer `prepare_geoserver.yml` ni de renseigner `geoserver_local_archive`. Le poste de contrôle doit disposer de Python 3.11+, Ansible et `unzip`.

Les extensions sont prises dans `group_vars/all/geoserver_extensions.yml`. Pour installer GeoServer sans plugin supplémentaire, définir dans `site.yml` :

```yaml
geoserver_extensions: []
```

Une liste vide est acceptée : aucun plugin n’est téléchargé ni intégré. L’archive contient la distribution officielle et un manifeste avec une sélection vide. Les versions et empreintes sont contrôlées pour toute sélection non vide. Les archives automatiques et leur cache sont isolés par cible sous `ansible/artifacts/geoserver/`, ignoré par Git, pour éviter les collisions entre serveurs. Le chemin produit est affiché pendant la préparation.

La préparation est ignorée en `--check` et lorsqu’une distribution est déjà installée. Modifier la sélection ne modifie donc pas les extensions d’un serveur existant : lancer alors manuellement `playbooks/geoserver_extensions.yml`.

Pour préparer une archive à l’avance, la commande reste disponible depuis `ansible/` :

```bash
ansible-playbook playbooks/prepare_geoserver.yml -e @site.yml
```

Cette préparation manuelle produit par défaut `ansible/artifacts/geoserver/geoserver-3.0.2-bundle.zip` pour GeoServer 3.0.2. Pour utiliser cette archive à la place de la préparation automatique, définir son chemin absolu sur le poste de contrôle dans `site.yml` :

```yaml
geoserver_local_archive: /chemin/ansible/artifacts/geoserver/geoserver-3.0.2-bundle.zip
```

Sa version et sa sélection doivent correspondre aux paramètres du déploiement. Le manifeste et le transfert SHA-256 sont vérifiés avant extraction. Pour utiliser directement la distribution officielle sans extensions, définir `geoserver_prepare_archive: false` et laisser `geoserver_local_archive: ""`.

Après installation, les extensions s’ajoutent uniquement en lançant manuellement :

```bash
ansible-playbook playbooks/geoserver_extensions.yml -e @site.yml --ask-become-pass
```

Ce playbook n’est pas lancé par `install.yml`. Les dépendances système nécessaires aux extensions, comme les outils GDAL, restent installées sur la cible.

### Modifier la liste des extensions

Ouvrir `group_vars/all/geoserver_extensions.yml`. Ce fichier contient la version ciblée et, pour chaque extension, son nom, son URL HTTPS et son empreinte SHA-256. Les extensions sont intégrées à une archive préparée sur le poste de contrôle, ou ajoutées ensuite avec le playbook dédié lancé manuellement.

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

La sélection comporte 14 extensions. L'extension raster GDAL n'est pas incluse. Les sorties DXF, Excel et OGR concernent WFS ; WPS n'est pas installé. L'entrée DXF exclut son JAR WPS facultatif avec `exclude_jars`, conformément aux [instructions d'installation DXF](https://docs.geoserver.org/stable/en/user/extensions/dxf/).

OGR nécessite `gdal-bin` pour la commande `ogr2ogr`. Image Pyramid ajoute `python3-gdal` pour l'outil de préparation `gdal_retile.py`. Ces paquets sont installés selon la sélection lorsque l’archive préparée est utilisée ou lors du lancement manuel du playbook des extensions. Aucune liaison Java/JNI GDAL n'est nécessaire pour cette sélection.

Pour une extension supplémentaire, ajouter une entrée à la liste. Voici l'entrée CSS déjà fournie :

```yaml
  - name: css
    url: https://downloads.sourceforge.net/project/geoserver/GeoServer/3.0.2/extensions/geoserver-3.0.2-css-plugin.zip
    checksum: sha256:fd067a425f883f9aafbeb555c5f0033daa45e55652df7ea53d2700cea68e402d
```

Utiliser une archive correspondant exactement à `geoserver_version` et calculer son SHA-256 depuis le fichier téléchargé :

```bash
sha256sum geoserver-3.0.2-css-plugin.zip
```

La version et les archives sont référencées sur la [page officielle GeoServer](https://geoserver.org/release/3.0.2/).

### Appliquer les changements sur un GeoServer installé

Depuis `ansible/` sur le poste de contrôle, simuler puis appliquer :

```bash
ansible-playbook playbooks/geoserver_extensions.yml -e @site.yml --ask-become-pass --check --diff
ansible-playbook playbooks/geoserver_extensions.yml -e @site.yml --ask-become-pass
```

Omettre `-e @site.yml` si ce fichier n'existe pas. Ce playbook ne demande aucun secret applicatif et ne rejoue pas PostgreSQL, Studio ou la configuration du catalogue. Si les mots de passe SSH/sudo sont dans le Vault, ajouter `-e @secrets.vault.yml --ask-vault-pass`.

Le rôle dédié `geoserver_extensions` vérifie les empreintes et les bibliothèques partagées avant de modifier le service. Il arrête GeoServer si des JAR changent, installe uniquement les fichiers nouveaux ou modifiés, puis redémarre le service et attend le retour de l'interface. Un second passage sans modification ne redémarre pas GeoServer.

En simulation, les archives absentes du cache sont signalées sans téléchargement : leur contenu sera vérifié lors de l'exécution réelle.

Le rôle installe et met à jour les extensions de la liste. Retirer une entrée ne supprime pas ses JAR déjà installés, car certaines bibliothèques sont partagées.

### Vérifier l'installation

Ouvrir `http://<serveur>/geoserver/web/`, puis consulter l'état des modules. Vérifier les formats de sortie dans les capacités WFS/WMS, les styles et l'option Image Pyramid lors de la création d'un entrepôt raster. OGC API Features est accessible sous `/geoserver/ogc/features/v1`.

## Mettre à jour une installation

### Déployer une autre version de Mviewer

1. Sauvegarder les données et le Vault.
2. Modifier `mviewer_version` dans `site.yml` avec un tag exact, une branche ou un SHA. Exemple à remplacer :

   ```yaml
   mviewer_version: vX.Y.Z
   ```

3. Depuis le poste de contrôle, lancer :

   ```bash
   ansible-playbook playbooks/upgrade_mviewer.yml -e @site.yml --ask-become-pass
   ```

4. Vérifier la carte et les données partagées dans Mviewer.

Ce playbook ne demande aucun secret applicatif. Ajouter le Vault s'il contient les mots de passe de connexion SSH/sudo.

Ajouter `--check` pour une prévision.

Un tag est déployé en HEAD détachée ; revenir à un ancien tag est possible.

Le rôle conserve les liens `apps`, `store`, `public` si la version est déjà déployée. Sinon, il les retire temporairement puis les restaure même en cas d'échec.

Par défaut, `mviewer_force_update: false` refuse d’écraser les modifications locales des sources suivies. Si Git signale « Local modifications exist in the destination », examiner les changements sur la cible avec `git -C /var/www/mviewergalaxy/mviewer diff` (adapter le chemin si nécessaire). Pour abandonner ces modifications et redéployer la version demandée, définir `mviewer_force_update: true` dans `site.yml`. Cette option s'applique à l'installation et à la mise à jour, même si la version demandée est déjà déployée. Elle est distincte de `force_replace_backup`, qui ne concerne que les sauvegardes des dossiers partagés.

### Mettre à jour Mviewer Studio

Sur une installation existante, renseigner `mviewerstudio_version` (branche, tag exact ou SHA) dans `site.yml`, puis lancer depuis `ansible/` :

```bash
ansible-playbook playbooks/upgrade_mviewerstudio.yml \
  -e @site.yml --ask-become-pass
```

Ajouter l'inventaire avec `-i` et charger le Vault si les accès SSH/sudo s'y trouvent. Aucun secret applicatif n'est requis par cette mise à jour.

Le playbook récupère et déploie la référence Git demandée avec `force: true` : les modifications locales des fichiers suivis sont abandonnées. Sauvegarder les personnalisations avant son exécution. Les fichiers non suivis ne font pas l'objet d'un nettoyage Git.

Studio est ensuite arrêté, son virtualenv `mviewerstudio_venv` est supprimé, puis recréé par l'installation de `install/requirements.txt`. Le paquet backend `src/` est réinstallé en mode éditable avant le redémarrage du service. Chaque exécution reconstruit le virtualenv, même si les sources sont à jour. En cas d'échec après l'arrêt, Studio reste arrêté ; corriger l'erreur puis relancer le playbook. Prévoir une interruption du service.

Ajouter `--check --diff` pour une prévision : les installations Python et le redémarrage ne sont pas exécutés dans ce mode.

Par défaut, comme lors de la première installation, le playbook lit `src/static/config.json` dans le dépôt `mviewerstudio_repository`, à la référence `mviewerstudio_version`, puis régénère `mviewerstudio_front_config`, servi par Nginx. Le template applique les chemins Mviewer et `mviewerstudio_front_config_overrides` ; les modifications manuelles du fichier généré sont remplacées. Si `mviewerstudio_config_file` ou `mviewerstudio_config_url` est renseignée, le fichier JSON choisi remplace ce rendu, avec priorité au fichier local (voir la configuration front ci-dessous).

### Modifier les identifiants PostgreSQL

1. Ouvrir `ansible-vault edit secrets.vault.yml` et modifier `postgres_password`.
2. Rejouer le déploiement complet de l'étape 8 pour mettre à jour PostgreSQL et l'entrepôt GeoServer avec la même valeur.
3. Vérifier la connexion SQL et l'entrepôt dans GeoServer.

Les mots de passe SQL sont stockés avec SCRAM-SHA-256 et ne sont changés que si la valeur du Vault change.

Modifier le nom de la base ou de l'utilisateur crée de nouvelles ressources sans supprimer les anciennes ni migrer leurs données.

Les tables existantes conservent leurs propriétaires et leurs droits.

### Changer de version GeoServer

1. Sauvegarder le répertoire de données GeoServer.
2. Modifier ensemble `geoserver_version` et `geoserver_archive_checksum` dans `site.yml`, avec le SHA-256 de la nouvelle archive officielle.
3. Mettre à jour `geoserver_extensions_version`, les URL et les empreintes dans `group_vars/all/geoserver_extensions.yml` pour la même version. Une sélection d’extensions visant une autre version est refusée.
4. Vérifier la compatibilité des données et de Java avec la version choisie.
5. Rejouer le déploiement complet puis contrôler le service et le catalogue.

La distribution est installée dans son propre répertoire. Le rôle conserve le catalogue existant et initialise les données uniquement si le répertoire est vide, fichiers cachés compris.

Une distribution déjà installée n'est pas retéléchargée.

Conserver les options Java de `group_vars/all/geoserver.yml` lorsqu'une liste personnalisée les remplace.

## Exécuter uniquement PostgreSQL ou GeoServer

1. Préparer la cible avec Python installé et les dépôts APT nécessaires.
2. Suivre les étapes 2 à 5 pour l'inventaire, le site, les accès SQL et le Vault.
3. Installer PostgreSQL/PostGIS :

   ```bash
   ansible-playbook playbooks/install.yml --tags postgres -e @site.yml -e @secrets.vault.yml --ask-vault-pass --ask-become-pass
   ```

4. Si nécessaire, installer ensuite GeoServer, dont la base PostGIS doit déjà être disponible :

   ```bash
   ansible-playbook playbooks/install.yml --tags geoserver -e @site.yml -e @secrets.vault.yml --ask-vault-pass --ask-become-pass
   ```

| Exécution | Secrets applicatifs requis |
|---|---|
| `--tags postgres` | `postgres_password` |
| `--tags geoserver` | `postgres_password`, `geoserver_admin_username`, `geoserver_admin_password` |
| Installation complète | Identifiants SQL et GeoServer, clé Studio, secret OIDC si `authlib` |
| `--tags check`, `upgrade_mviewer.yml` | Aucun ; charger le Vault si les mots de passe SSH/sudo s'y trouvent |

Les tags `postgres` et `geoserver` n'exigent pas les secrets Studio.

Pour un autre environnement, sélectionner son inventaire et son Vault avec `-i inventories/production/hosts.ini -e @/chemin/production.vault.yml --ask-vault-pass`.

## Désinstaller Galaxy

`playbooks/uninstall.yml` arrête et désactive Studio et GeoServer, retire leurs unités/configurations et leurs sources, ainsi que le site nginx Galaxy. Le site `default` et les autres sites nginx sont conservés. La racine web `galaxy_install_dir` (`/var/www/mviewergalaxy` par défaut) est également supprimée avec son contenu, y compris les éventuelles sauvegardes qui s'y trouvent. Les liens vers `/srv/data/mviewer` sont retirés sans suivre leur cible ; les options ci-dessous gouvernent la suppression des données externes.

Les options suivantes sont **toutes à `false` par défaut** :

| Option | Effet avec `true` |
|---|---|
| `delete_data` | Supprime `store`, `public`, les données GeoServer et les données internes Studio. Conserve `apps`, les journaux, les sauvegardes et PostgreSQL. |
| `delete_mviwer_apps` | Supprime uniquement le répertoire `mviewer_apps_dir` (`/srv/data/mviewer/apps` par défaut). |
| `delete_service_user` | Supprime les comptes et groupes système configurés par `galaxy_user`/`galaxy_group` et `geoserver_user`/`geoserver_group`. Ne supprime pas leurs données. |
| `full` | Active les trois suppressions ci-dessus et supprime aussi la base et le compte SQL Galaxy, les journaux Galaxy, les sauvegardes connues et le cache de téléchargement GeoServer. |

Avec toutes les options à `false`, `/srv/data/mviewer`, les données GeoServer et Studio, les sauvegardes externes à la racine web, les journaux, PostgreSQL et les comptes système restent conservés. Les liens sous les sources Mviewer sont retirés sans suivre leur cible. `full: true` prend le dessus sur les autres options, même renseignées à `false`.

Charger le même inventaire et le même `site.yml` que pour l'installation. Depuis `ansible/`, pour simuler une désinstallation sans suppression des données :

```bash
ansible-playbook playbooks/uninstall.yml \
  -i inventories/dev/hosts.ini \
  -e @site.yml \
  --ask-become-pass --check --diff
```

Retirer `--check --diff` pour appliquer. Les options se combinent avec un fichier YAML ou un argument JSON, par exemple pour supprimer les données en conservant les applications Mviewer et les comptes système :

```bash
-e '{"delete_data": true, "delete_mviwer_apps": false, "delete_service_user": false}'
```

Pour une suppression complète des éléments Galaxy :

```bash
ansible-playbook playbooks/uninstall.yml \
  -i inventories/dev/hosts.ini \
  -e @site.yml \
  -e @secrets.vault.yml \
  -e '{"full": true}' \
  --ask-vault-pass --ask-become-pass
```

En mode `full`, charger le Vault si `postgres_database` et `postgres_username` s'y trouvent : ces noms doivent correspondre à l'installation. Aucun mot de passe SQL n'est requis ; la suppression utilise l'administration locale PostgreSQL. Le **serveur PostgreSQL, ses paquets et ses autres bases restent conservés**. Un compte SQL privilégié ou ayant des dépendances hors de la base Galaxy est refusé avant suppression SQL. Les connexions à la base Galaxy sont coupées lors de sa suppression. Si PostgreSQL écrit encore dans les journaux Galaxy, son lien de journal est remis sous `/var/log/postgresql/` et le cluster est redémarré avant suppression de ces journaux. Cela interrompt brièvement ses connexions.

Les sauvegardes supprimées par `full` sont celles configurées dans `mviewer_shared_directories`, les fichiers nginx Galaxy sauvegardés, les dossiers `mviewerstudio.sauvegarde-*` et les archives/cache GeoServer sur la cible. Les sauvegardes externes, les anciennes versions GeoServer non configurées, les certificats, les paquets système et les règles pare-feu ne sont pas supprimés. Les comptes système administrateurs et partagés sont protégés. Supprimer un compte en conservant ses données laisse celles-ci avec leur ancien UID/GID numérique.

Le playbook refuse les chemins génériques ou toute suppression qui engloberait un répertoire conservé. Sauvegarder les éléments à conserver avant d'activer une option de suppression. Pour compatibilité, `delete_mviewer_apps` est un alias de `delete_mviwer_apps` et l'ancienne option `galaxy_uninstall_remove_data: true` active `delete_data` et `delete_mviwer_apps`, sans toucher à PostgreSQL ni aux comptes.

## Retrouver les données et consulter les journaux

Sur la cible, utiliser les chemins suivants (valeurs par défaut) :

| Chemin | Contenu |
|---|---|
| `/var/www/mviewergalaxy/home/` | Accueil statique copié depuis `home/` |
| `/var/www/mviewergalaxy/header/` | En-tête et thème partagés copiés depuis `header/` |
| `/var/www/mviewergalaxy/catalogue/` | Catalogue copié depuis `catalogue/` |
| `/var/www/mviewergalaxy/mviewer/` | Sources Mviewer |
| `/srv/apps/mviewerstudio/` | Sources Studio et virtualenv `.venv/`, appartenant à root |
| `/srv/data/mviewer/apps/` | Configurations des cartes |
| `/srv/data/mviewer/store/` | Cartes enregistrées et prévisualisations Studio |
| `/srv/data/mviewer/public/` | Cartes publiées par Studio |
| `/srv/data/geoserver/datadir/` | Catalogue, sécurité et données GeoServer |
| `/var/lib/mviewer-galaxy/` | Sessions Studio |
| `/var/www/mviewergalaxy/public/` | Configuration front `config.json` servie par Nginx |
| `/etc/mviewerstudio/environment` | Secrets et variables d'environnement Studio, accès root |
| `/srv/logs/<application>/` | Journaux nginx, Studio, GeoServer et PostgreSQL |

Les liens `apps`, `store` et `public` sous Mviewer pointent vers les répertoires partagés. nginx les sert sous `/mviewer/<nom>/` et `/<nom>/`.

Pour ouvrir une carte, indiquer le chemin d'un fichier XML existant :

```text
/mviewer/?config=apps/ma-carte.xml
/mviewer/?config=store/organisation/utilisateur/carte/carte.xml
/mviewer/?config=public/ma-carte.xml
```

Le compte système `mviewer` écrit dans les données et les journaux Studio. Les sources et son virtualenv restent la propriété de root.

À chaque installation, le rôle retire temporairement les liens symboliques partagés, réapplique les exclusions Git (`git sparse-checkout reapply`), puis synchronise les sources. Cela évite qu'un fichier comme `apps/default.xml` soit considéré comme supprimé pendant la synchronisation, y compris si une carte du même nom existe dans les données partagées. Les liens sont rétablis même si Git échoue ; les répertoires cibles et leurs données sont conservés. Les modifications locales des sources hors de ces répertoires restent protégées par `mviewer_force_update: false`.

La configuration front est générée par le template `roles/mviewerstudio/templates/config.json.j2`, sans modifier les sources Git, et servie sous `/mviewerstudio/config.json`. Le template fournit les champs de base de `app_conf`, conserve les options du `config.json` fourni par la version Studio installée et adapte les chemins Mviewer. Les clés gardent leur ordre de déclaration (titre et versions en tête). Les chemins `apps/store/` et `apps/public/` désignent les données Studio grâce aux alias nginx sous `/mviewer/apps/` ; les anciens accès `/mviewer/store/` et `/mviewer/public/` restent disponibles. Les champs `mviewer_instance` et `publish_url` utilisent `mviewer_public_url`, calculée depuis `galaxy_public_scheme`, `nginx_server_name` et le port HTTP (non standard seulement). Avec HTTPS et le domaine `cartoweb.dracenie.com`, Studio reçoit `https://cartoweb.dracenie.com/mviewer/` et `https://cartoweb.dracenie.com/mviewer/?config=apps/public/{{config}}.xml`. La variable peut être surchargée pour une instance Mviewer externe.

Pour copier un fichier JSON local depuis le contrôleur Ansible, définir dans `site.yml` (exemple pour DPVA) :

```yaml
mviewerstudio_config_file: "{{ playbook_dir }}/../configuration/dpva/config.json"
```

Le fichier est validé puis copié tel quel dans `mviewerstudio_front_config`. La priorité est : fichier local (`mviewerstudio_config_file`), URL (`mviewerstudio_config_url`), puis template si les deux valeurs sont vides. Le fichier local n'est pas interprété comme un template : les expressions Studio telles que `{{config}}` sont conservées. Cette option s'applique à l'installation, à la mise à jour et au playbook de configuration front seul.

Pour utiliser un fichier JSON distant à la place du template, définir dans `site.yml` :

```yaml
mviewerstudio_config_url: "https://37.58.165.46:2249/projets-externes/mviewer-galaxy-ansible/-/blob/main/mviewerstudio/config.json"
```

Cette option s'applique à l'installation et à `upgrade_mviewerstudio.yml`. Les liens GitLab `/-/blob/` sont convertis en `/-/raw/` pour récupérer le contenu. Le téléchargement est effectué depuis la cible avec vérification TLS ; le fichier doit être accessible sans session de navigateur. Le JSON est validé avant de remplacer `mviewerstudio_front_config`. En cas d'erreur HTTP ou de contenu invalide, la tâche échoue en conservant le fichier existant. Pour un contenu invalide, le diagnostic indique le statut HTTP, le type de contenu et une éventuelle redirection vers la connexion GitLab. Une réponse HTTP 200 peut contenir une page de connexion HTML : vérifier les droits d'accès au fichier sans session navigateur.

Le contenu distant est installé tel quel : le template, les chemins calculés et `mviewerstudio_front_config_overrides` ne sont pas appliqués. Une URL vide utilise le template si aucun fichier local n’est défini. En mode `--check`, le téléchargement et l'installation du fichier sont ignorés.

Pour personnaliser des options, ajouter dans `site.yml` :

```yaml
mviewerstudio_front_config_overrides:
  app_conf:
    studio_title: Mon Studio
    map:
      center: [0, 0]
      zoom: 5
```

Les personnalisations sont fusionnées récursivement en dernier ; les listes sont remplacées. Le marqueur Studio `{{config}}` dans l'URL de publication reste littéral. Pour remplacer entièrement le rendu, définir `mviewerstudio_front_config_template` avec le chemin absolu d'un autre template sur le contrôleur. La destination est `mviewerstudio_front_config` (`/var/www/mviewergalaxy/public/config.json` par défaut). Le répertoire parent est créé automatiquement. Pour une installation existante utilisant l'ancien chemin, appliquer également la configuration Nginx avec `install.yml --tags nginx` (et les mêmes options d'inventaire et de site) pour actualiser l'alias après le déploiement du nouveau fichier. La génération nécessite le fichier source de Studio et reste ignorée en mode `--check`, comme précédemment.

Pour créer ou actualiser uniquement `public/config.json` sur une installation existante, exécuter depuis `ansible/` :

```bash
ansible-playbook playbooks/configure_mviewerstudio_frontend.yml \
  -e @site.yml --ask-become-pass
```

Ajouter `-i` pour l'inventaire et le Vault si nécessaire pour les accès SSH/sudo. Ce playbook réutilise `roles/mviewerstudio/tasks/frontend.yml`, également appelé à la première installation et lors de la mise à jour Studio. Il crée le répertoire public puis copie le JSON local, télécharge le JSON distant ou génère le template selon `mviewerstudio_config_file` et `mviewerstudio_config_url`. Les sources Studio doivent déjà être présentes pour le mode template. Le venv et les services ne sont pas modifiés. Ce playbook est idempotent : à paramètres et contenu identiques, une seconde exécution ne modifie aucun fichier (`changed=0`). En mode URL, le JSON est relu à chaque passage pour détecter une modification distante. Le playbook `upgrade_mviewerstudio.yml` reconstruit volontairement le venv et redémarre Studio à chaque exécution ; il n'est donc pas idempotent au sens du compteur Ansible. Lors d'un changement de chemin, appliquer également la configuration Nginx comme indiqué ci-dessus.

Pour diagnostiquer un problème sur la cible :

```bash
sudo journalctl -u mviewerstudio -u geoserver -n 100 --no-pager
sudo tail -n 100 /srv/logs/nginx/error.log
sudo tail -n 100 /srv/logs/mviewerstudio/error.log
sudo tail -n 100 /srv/logs/geoserver/jetty.log
sudo ls /srv/logs/postgresql/
sudo logrotate --debug /etc/logrotate.conf
sudo systemctl status logrotate.timer
```

La rotation quotidienne conserve 14 archives par défaut. Pour changer cette rétention, ajouter `logging_rotate` dans `site.yml` puis rejouer le déploiement. Les valeurs internes du rôle sont dans `roles/logging/defaults/main.yml`.

`copytruncate` conserve les fichiers ouverts sans redémarrer les applications ; quelques lignes peuvent être perdues pendant la rotation.

Pour PostgreSQL, les liens de journaux sont gérés par cluster ; seuls les clusters actifs concernés par un changement sont redémarrés.

Pour personnaliser les noms de `store` et `public`, les chemins ou les ports, consulter le [guide d'adaptation à l'environnement](../docs/src/content/docs/guides/ansible/environnement.md).

Le [guide d'installation détaillé](../docs/src/content/docs/guides/installation-ansible.md) couvre également les accès aux applications et CORS.
