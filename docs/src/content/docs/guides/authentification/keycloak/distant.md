---
title: "Keycloak distant"
description: "Relier Studio à un realm externe et configurer ses retours OIDC."
sidebar:
  order: 3
---

## Préparer le client

Pour connecter Studio à un Keycloak existant, créer dans le realm distant un
client OpenID Connect avec authentification du client et flux d’autorisation
par code (Standard Flow). Son identifiant et son secret serviront ensuite
à configurer Studio dans le déploiement Docker.

Prévoir les scopes et claims demandés par Studio. Le realm local fourni dans `resources/keycloak/mviewer-realm.json` peut servir de référence pour les mappers.

Le realm fourni utilise le mapper standard **User Attribute** pour émettre
`studio_organization` comme texte. Pour un realm existant, configurer le même
claim ou adapter le mapping de Studio, comme décrit dans la
[référence OIDC](/mviewer-galaxy/reference/oidc/#organisation-studio).

## Configurer Studio

Dans `docker/.envs-mviewerstudio`, renseigner les valeurs du serveur distant :

| Paramètre | Valeur à renseigner |
|---|---|
| `MVIEWERSTUDIO_AUTHLIB_ISSUER` | URL publique du realm distant. |
| `MVIEWERSTUDIO_AUTHLIB_METADATA_URL` | URL de découverte OIDC de ce realm, accessible depuis Studio. |
| `MVIEWERSTUDIO_AUTHLIB_CLIENT_ID` | Identifiant du client créé pour Studio. |
| `MVIEWERSTUDIO_AUTHLIB_CLIENT_SECRET` | Secret de ce client. |
| `SECRET_KEY` | Clé de session aléatoire longue, propre à Studio. |

Par exemple, pour le realm `mviewer` :

```bash
MVIEWERSTUDIO_AUTHLIB_ISSUER=https://sso.example.org/realms/mviewer
MVIEWERSTUDIO_AUTHLIB_METADATA_URL=https://sso.example.org/realms/mviewer/.well-known/openid-configuration
MVIEWERSTUDIO_AUTHLIB_CLIENT_ID=mviewerstudio
MVIEWERSTUDIO_AUTHLIB_CLAIMS_MAPPING='{"organization":"studio_organization"}'
MVIEWERSTUDIO_AUTHLIB_CLIENT_SECRET=secret-du-client
SECRET_KEY=remplacer-par-un-secret-aleatoire-long
```

Adapter `MVIEWERSTUDIO_AUTHLIB_METADATA_URL` au serveur distant ; la valeur
locale renseignée dans `.envs-mviewerstudio` cible le service `keycloak:8080`.
Les endpoints du serveur distant doivent être accessibles depuis le navigateur
pour la connexion, et depuis Studio pour les échanges OIDC.

Configurer ensuite les URL de retour autorisées dans le client Keycloak :

| Retour | Site distant | Test local |
|---|---|---|
| Après connexion | `https://votre-domaine/mviewerstudio/auth/callback` | `http://localhost/mviewerstudio/auth/callback` |
| Après déconnexion | `https://votre-domaine/mviewer/` | `http://localhost/mviewer/` |

Les claims doivent correspondre au contrôle d'accès configuré par
`MVIEWERSTUDIO_AUTHLIB_ALLOWED_GROUPS` (par défaut `MVIEWER_ACCESS`).

Une fois la configuration enregistrée, démarrer Studio :

```bash
docker compose --env-file docker/.env.docker -f docker/docker-compose.yml --profile studio up -d --build
```

## Passer du serveur local au serveur distant

Si Keycloak fonctionne déjà localement, commencer par l’arrêter :

```bash
docker compose --env-file docker/.env.docker -f docker/docker-compose.yml --profile keycloak stop keycloak
```

Une fois le service local arrêté, renseigner les valeurs du serveur distant
dans la configuration de Studio, puis relancer la commande de démarrage.
Ces modifications restent nécessaires lors d’un changement de profil, car
celui-ci contrôle les services sans modifier les URL Authlib ni arrêter
les conteneurs déjà actifs.

## Publier en HTTPS

Pour que la connexion fonctionne en HTTPS, le navigateur doit pouvoir joindre
la page de connexion et Studio doit accéder aux endpoints de découverte, de
jetons et de clés publiques annoncés par le realm. Vérifier également que
l’environnement du conteneur reconnaît les certificats du serveur.

Voir le guide [Reverse proxy et HTTPS](/mviewer-galaxy/guides/commun/https/).
