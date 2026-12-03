---
title: "OpenID Connect (OIDC)"
description: "Comprendre le rôle d’OIDC et les paramètres d’authentification de Mviewer Galaxy."
sidebar:
  order: 2
---

OpenID Connect (OIDC) permet à une application de confier la connexion des
utilisateurs à un fournisseur d’identité, comme Keycloak. Dans Mviewer Galaxy,
Studio utilise Authlib pour cette connexion, tandis que GeoServer dispose de
son propre client et du connecteur `sec-oidc`. Les deux applications peuvent
s’appuyer sur le même realm, avec des clients et des secrets distincts.

Pour les exemples complets `site.yml`, Vault et Docker selon le mode choisi,
consulter [Authentification de Studio](/mviewer-galaxy/guides/commun/authentification-studio/).

## Les termes à connaître

| Terme | Rôle dans la connexion |
|---|---|
| Fournisseur d’identité | Serveur qui authentifie l’utilisateur ; Keycloak remplit ce rôle dans les exemples du dépôt. |
| Realm | Espace Keycloak qui regroupe les utilisateurs, les clients et les règles de connexion ; le realm local est `mviewer`. |
| Issuer | Identifiant du fournisseur pour ce realm, sous forme d’URL, par exemple `https://sso.example.org/realms/mviewer`. |
| Client | Application déclarée dans Keycloak, identifiée par un `client_id` ; les clients fournis sont `mviewerstudio` et `geoserver`. |
| Secret client | Secret avec lequel l’application s’authentifie auprès du fournisseur ; il est distinct du mot de passe de l’utilisateur. |
| Découverte OIDC | Document `/.well-known/openid-configuration` du realm, qui annonce notamment les adresses de connexion, de jetons et de clés publiques. |
| URL de retour, ou callback | Adresse de l’application vers laquelle le navigateur revient après la connexion ; elle doit être autorisée dans le client Keycloak. |
| Scope | Ensemble d’informations demandé lors de la connexion, par exemple `openid`, `profile` ou `email`. |
| Claim | Information transmise sur l’utilisateur, comme son adresse e-mail, ses groupes ou son organisation. |

## Le parcours de connexion

Le flux d’autorisation par code (Authorization Code, ou Standard Flow dans
Keycloak) se déroule en plusieurs échanges :

1. L’application redirige le navigateur vers Keycloak pour connecter l’utilisateur.
2. Après la connexion, Keycloak renvoie le navigateur vers le callback autorisé, avec un code temporaire.
3. L’application échange ce code auprès du serveur Keycloak pour obtenir les jetons utilisés par la connexion.

Le navigateur et l’application doivent donc chacun pouvoir joindre les adresses
qui les concernent. Avec Docker, le nom interne `keycloak:8080` peut servir aux
échanges entre services, alors que le navigateur utilise l’adresse publique.
Les guides distinguent ces URL pour chaque application. Les endpoints et le flux
sont décrits dans la [documentation Keycloak sur OIDC](https://www.keycloak.org/securing-apps/oidc-layers).

## Retrouver les paramètres de Studio

Avec Docker, les variables se trouvent dans `docker/.envs-mviewerstudio`.
Avec Ansible, les réglages publics se définissent dans `site.yml` et les secrets
dans `secrets.vault.yml` ; le mode `mviewerstudio_auth_mode: authlib` active OIDC.
Le mode Ansible par défaut, `public`, donne accès à Studio sans authentification.

| Réglage | Docker | Ansible |
|---|---|---|
| Issuer | `MVIEWERSTUDIO_AUTHLIB_ISSUER` | `mviewerstudio_oidc_issuer` |
| Découverte | `MVIEWERSTUDIO_AUTHLIB_METADATA_URL` | `mviewerstudio_oidc_metadata_url` |
| Client | `MVIEWERSTUDIO_AUTHLIB_CLIENT_ID` | `mviewerstudio_oidc_client_id` |
| Secret client | `MVIEWERSTUDIO_AUTHLIB_CLIENT_SECRET` | `mviewerstudio_oidc_client_secret` dans le Vault |
| Scopes | `MVIEWERSTUDIO_AUTHLIB_SCOPE` | `mviewerstudio_oidc_scope` |
| Groupes autorisés | `MVIEWERSTUDIO_AUTHLIB_ALLOWED_GROUPS` | `mviewerstudio_oidc_allowed_groups` |
| Mapping des claims | `MVIEWERSTUDIO_AUTHLIB_CLAIMS_MAPPING` | `mviewerstudio_oidc_claims_mapping` |
| Clé de session Studio | `SECRET_KEY` | `mviewerstudio_secret_key` dans le Vault |

La clé de session appartient à Studio et reste distincte du secret client OIDC.
Une connexion réussie ne suffit pas à autoriser l’accès : les claims reçus doivent
aussi correspondre aux groupes autorisés et au format attendu par l’application.
Le realm `resources/keycloak/mviewer-realm.json` fournit un exemple de mappers.

## Organisation Studio

Studio utilise un nom d’organisation sous forme de chaîne pour ranger les cartes.
Le realm fourni expose ce nom dans le claim applicatif `studio_organization`,
avec le mapper standard Keycloak **User Attribute** :

| Option du mapper | Valeur |
|---|---|
| User Attribute | `organizations` |
| Token Claim Name | `studio_organization` |
| Claim JSON Type | `String` |
| Multivalued | Désactivé |
| Add to ID token / access token / userinfo | Activé |

Le mapper utilise la première valeur de l’attribut utilisateur `organizations`.
Ce contrat concerne l’organisation de classement de Studio ; il ne remplace pas
le claim natif Keycloak `organization`, qui décrit les appartenances sous forme
d’objet et reste disponible avec son scope.

La configuration fournie associe ce claim au champ interne de Studio :

```dotenv
MVIEWERSTUDIO_AUTHLIB_CLAIMS_MAPPING='{"organization":"studio_organization"}'
```

Avec Ansible, la valeur correspondante dans `site.yml` est :

```yaml
mviewerstudio_oidc_claims_mapping:
  organization: studio_organization
```

Pour un fournisseur existant, créer ce mapper ou adapter le chemin au claim
texte réellement émis. Si le fournisseur émet une liste, `organization[0]` peut
sélectionner son premier élément ; ce chemin ne convient pas à l’objet natif
Keycloak. En l’absence de valeur, Studio utilise `DEFAULT_ORG` (`public` dans
la configuration fournie). Définir les attributs avant d’ouvrir l’accès aux utilisateurs.

## Passer à la configuration

Pour appliquer ces réglages, suivre le guide adapté au déploiement :

- **Studio avec Docker** : [Keycloak local](/mviewer-galaxy/guides/authentification/keycloak/local/) ou [Keycloak distant](/mviewer-galaxy/guides/authentification/keycloak/distant/).
- **Studio avec Ansible** : [variables GeoServer et Studio](/mviewer-galaxy/guides/ansible/environnement/#geoserver-et-studio) et [préparation du Vault](/mviewer-galaxy/guides/installation-ansible/#install-secrets).
- **GeoServer avec Docker** : [Keycloak et OIDC](/mviewer-galaxy/guides/geoserver-docker/#keycloak-et-oidc-par-défaut), avec son client, ses rôles et ses callbacks propres.
- **URL publiques et sessions** : [Reverse proxy et HTTPS](/mviewer-galaxy/guides/commun/https/) et [Cookies et confidentialité](/mviewer-galaxy/reference/cookies/).
