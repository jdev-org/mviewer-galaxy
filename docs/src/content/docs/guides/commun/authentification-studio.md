---
title: "Authentification de Studio"
description: "Choisir et configurer le mode public, OIDC ou proxy de Studio avec Ansible ou Docker."
sidebar:
  order: 0
---

Studio peut être ouvert sans connexion, gérer lui-même la connexion OIDC avec
Authlib, ou recevoir une identité transmise par un proxy. Le mode à choisir dépend
de l’endroit où l’authentification est prise en charge ; les rôles Ansible ne
configurent que les deux premiers cas.

## mviewerstudio public

Pour ouvrir mviewerstudio sans authentification, sélectionner explicitement le
mode `public` : `mviewerstudio_auth_mode: public` avec Ansible, ou
`MVIEWERSTUDIO_AUTH_MODE=public` avec Docker. Les exemples ci-dessous détaillent
la configuration de l’[accès public avec Ansible](#accès-public) et de
l’[accès public avec Docker](#accès-public-1), ainsi que l’application des changements.
Conserver une clé de session aléatoire même dans ce mode.

:::caution[Accès sans authentification fortement déconseillé]
Exposer mviewerstudio sans authentification sur Internet est **fortement
déconseillé**, particulièrement en production. Toute personne pouvant joindre
Studio accède à ses fonctions sans connexion ni filtrage par groupes OIDC.
Le mode public concerne l’outil de création de cartes, pas seulement la
consultation des cartes publiées. L’organisation par défaut `public` ne constitue
pas un contrôle d’accès.

Réserver ce mode aux essais dans un environnement isolé dont l’accès réseau est
restreint. Pour un service exposé, utiliser l’authentification OIDC avec Authlib
ou un proxy d’authentification. HTTPS chiffre les échanges mais ne remplace pas
l’authentification.
:::

## Choisir le mode

| Mode | Comportement | Ansible | Docker |
|---|---|---|---|
| `public` | Accès sans connexion ; les cartes utilisent l’organisation par défaut. | Mode fourni par défaut. | Définir explicitement `MVIEWERSTUDIO_AUTH_MODE=public`. |
| `authlib` | Studio redirige vers le fournisseur OIDC, traite le callback et gère sa session. | Définir `mviewerstudio_auth_mode: authlib`. | Mode du fichier `.envs-mviewerstudio` fourni. |
| `proxy` | Un proxy authentifie l’utilisateur et transmet son identité par en-têtes. | Non pris en charge par les rôles fournis. | Possible avec une Gateway ou un proxy d’authentification configuré séparément. |

Le mode de Studio est indépendant des profils Docker : `studio` démarre
l’application et `keycloak` ajoute le serveur de développement local. Activer
`keycloak` ne choisit pas automatiquement le mode de Studio.

## Configuration Ansible

Depuis `ansible/`, conserver les paramètres publics dans `site.yml` et les secrets
dans `secrets.vault.yml`. La clé `mviewerstudio_secret_key`, aléatoire et longue
d’au moins 32 caractères, reste obligatoire dans les deux modes pris en charge.
Pour préparer et chiffrer le fichier, suivre le [guide du Vault](/mviewer-galaxy/guides/installation-ansible/#install-secrets).

### Accès public

Dans `site.yml` :

```yaml
mviewerstudio_auth_mode: public
mviewerstudio_default_org: public
```

Les paramètres `mviewerstudio_oidc_*` ne sont pas transmis à Studio dans ce mode.
Il n’y a pas de connexion utilisateur ni de filtrage par groupes OIDC. Le nom
`public` est ici l’organisation de classement des cartes, configurée par
`mviewerstudio_default_org`.

### Connexion OIDC avec Authlib

Préparer un client confidentiel avec le flux Authorization Code dans le
fournisseur, puis renseigner `site.yml`. Exemple pour un Keycloak existant :

```yaml
nginx_server_name: maps.example.org
galaxy_public_scheme: https
mviewerstudio_url_prefix: mviewerstudio
mviewerstudio_auth_mode: authlib
mviewerstudio_oidc_issuer: https://sso.example.org/realms/mviewer
mviewerstudio_oidc_metadata_url: https://sso.example.org/realms/mviewer/.well-known/openid-configuration
mviewerstudio_oidc_client_id: mviewerstudio
mviewerstudio_oidc_scope: openid profile email
mviewerstudio_oidc_allowed_groups: MVIEWER_ACCESS
mviewerstudio_oidc_claims_mapping:
  organization: studio_organization
```

Compléter le Vault existant avec deux secrets distincts, sans remplacer ses
autres paramètres. S’il est déjà chiffré, l’ouvrir avec
`ansible-vault edit secrets.vault.yml`. Structure à renseigner :

```yaml
mviewerstudio_secret_key: "" # Clé aléatoire de 32 caractères minimum.
mviewerstudio_oidc_client_secret: "" # Secret du client créé dans le fournisseur.
```

Ne pas laisser ces valeurs vides. Le déploiement
complet exige aussi les accès PostgreSQL et GeoServer décrits dans le guide
d’installation. Ansible configure Studio mais n’installe pas le fournisseur OIDC.

| Élément à préparer dans le fournisseur | Valeur pour cet exemple |
|---|---|
| Client | `mviewerstudio`, avec authentification du client et le secret du Vault. |
| Callback autorisé | `https://maps.example.org/mviewerstudio/auth/callback` |
| Retour après déconnexion | `https://maps.example.org/mviewer/`, ou `/accueil/` sur le même domaine si `galaxy_home_enabled: true`. |
| Rôles ou groupes | Le token doit contenir un rôle ou groupe correspondant à `MVIEWER_ACCESS`. |
| Organisation Studio | Un claim texte `studio_organization`, ou un autre claim avec un mapping adapté. |

Les scopes `openid profile email` constituent l’exemple OIDC de base. Avec
Keycloak, ajouter `organization` uniquement si le client doit aussi recevoir les
appartenances natives : ce scope doit être affecté au client et l’utilisateur doit
appartenir à une organisation. Le claim texte `studio_organization` du mapper
applicatif reste indépendant de ce scope. Voir la [référence OIDC](/mviewer-galaxy/reference/oidc/#organisation-studio).

`galaxy_public_scheme: https` règle les URL publiques, sans activer TLS à lui seul.
Configurer également le certificat local ou le proxy externe selon le
[guide HTTPS](/mviewer-galaxy/guides/commun/https/).

### Appliquer un changement de mode

Depuis `ansible/`, reprendre l’inventaire et les fichiers de l’installation :

```bash
ansible-playbook playbooks/install.yml -i inventories/dev/hosts.ini \
  -e @site.yml -e @secrets.vault.yml --ask-vault-pass --ask-become-pass
```

Le rôle régénère `/etc/mviewerstudio/environment` et redémarre Studio si cet
environnement change. Utiliser un nouveau parcours de connexion pour examiner
les nouveaux claims : les tokens déjà émis ne changent pas après modification
d’un mapper ou d’un scope.

## Configuration Docker

Renseigner le mode et les variables dans `docker/.envs-mviewerstudio`. Le fichier
fourni contient des exemples de développement ; ne pas committer de secrets réels.
Conserver une `SECRET_KEY` aléatoire propre à Studio.

### Accès public

```dotenv
MVIEWERSTUDIO_AUTH_MODE=public
DEFAULT_ORG=public
SECRET_KEY=remplacer-par-une-cle-de-session-aleatoire-longue
```

Les réglages Authlib éventuellement présents ne sont pas utilisés lorsque le
mode `public` est explicite.

### Connexion OIDC avec Authlib

Pour un fournisseur existant accessible depuis le navigateur et le conteneur :

```dotenv
MVIEWERSTUDIO_AUTH_MODE=authlib
MVIEWERSTUDIO_AUTHLIB_ISSUER=https://sso.example.org/realms/mviewer
MVIEWERSTUDIO_AUTHLIB_METADATA_URL=https://sso.example.org/realms/mviewer/.well-known/openid-configuration
MVIEWERSTUDIO_AUTHLIB_CLIENT_ID=mviewerstudio
MVIEWERSTUDIO_AUTHLIB_CLIENT_SECRET=remplacer-par-le-secret-du-client
MVIEWERSTUDIO_AUTHLIB_SCOPE=openid profile email
MVIEWERSTUDIO_AUTHLIB_ALLOWED_GROUPS=MVIEWER_ACCESS
MVIEWERSTUDIO_AUTHLIB_CLAIMS_MAPPING='{"organization":"studio_organization"}'
SECRET_KEY=remplacer-par-une-cle-de-session-aleatoire-longue
```

Préparer les callbacks et les claims comme dans l’exemple Ansible. Pour le serveur
local du dépôt et ses URL internes, suivre le [guide Keycloak local](/mviewer-galaxy/guides/authentification/keycloak/local/).

Après modification du mode ou des variables, recréer Studio depuis la racine du dépôt :

```bash
docker compose --env-file docker/.env.docker -f docker/docker-compose.yml \
  --profile studio up -d --build
```

Ajouter `--profile keycloak` pour utiliser le serveur local, et conserver les autres
profils nécessaires au déploiement. Un simple `restart` ne recharge pas les valeurs
d’environnement du conteneur.

### Identité fournie par un proxy

Définir `MVIEWERSTUDIO_AUTH_MODE=proxy` uniquement derrière un proxy qui authentifie
les utilisateurs et remplace les en-têtes d’identité. Studio doit être accessible
par ce proxy de confiance. Le contrat des en-têtes est décrit dans la page
[geOrchestra Gateway](/mviewer-galaxy/guides/authentification/georchestra-gateway/).
Les paramètres Authlib n’assurent pas la connexion dans ce mode.
