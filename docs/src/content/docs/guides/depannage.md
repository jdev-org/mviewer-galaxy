---
title: "Dépannage Docker"
description: "Diagnostiquer les erreurs de démarrage et d'authentification du déploiement Docker."
sidebar:
  order: 2
---

Pour diagnostiquer un déploiement Docker Compose, commencer par consulter l’état
des services et leurs journaux, puis suivre la section correspondant au symptôme
rencontré. Pour une installation native, utiliser le
[Dépannage Ansible](/mviewer-galaxy/guides/ansible/depannage/).

## Consulter les journaux

```bash
docker compose --env-file docker/.env.docker -f docker/docker-compose.yml --profile keycloak ps -a
docker compose --env-file docker/.env.docker -f docker/docker-compose.yml --profile keycloak logs --tail 100 proxy mviewerstudio keycloak
```

## Connexion refusée vers Keycloak

Vérifier la disponibilité du service et la valeur de `MVIEWERSTUDIO_AUTHLIB_METADATA_URL`. Pour le serveur local, elle cible `http://keycloak:8080/keycloak/realms/mviewer/.well-known/openid-configuration`.

Le contrôle de disponibilité attend l'import du realm avant de démarrer Studio avec le profil `keycloak`.

## Invalid redirect uri

Comparer l’URL rejetée dans les journaux Keycloak aux URL autorisées pour le
client Studio : le protocole, le nom d’hôte, le port et le chemin doivent
correspondre aux adresses utilisées par le navigateur.

| Retour | URL locale autorisée |
|---|---|
| Après connexion | `http://localhost/mviewerstudio/auth/callback` |
| Après déconnexion | `http://localhost/mviewer/` |

Adapter ces adresses au domaine public pour un déploiement distant. Nginx adapte le retour après déconnexion vers `/mviewer/` en conservant le protocole public.

## Erreur 502 sur Studio

Commencer par vérifier que Studio a démarré, puis consulter ses journaux. Si une
erreur de permission concerne `apps/store/register.json`, aligner l’UID/GID du
processus sur le propriétaire des dossiers partagés et recréer le service :
Studio doit pouvoir accéder à ce fichier pour démarrer.

Voir [Volumes et exploitation](/mviewer-galaxy/guides/exploitation/).

## Erreur 500 après une connexion réussie

La trace Python de Studio permet d’identifier la cause de l’erreur. Si elle
contient `normalize() argument 2 must be str, not list`, le claim `organization`
reçu ne correspond pas au format attendu par l’application ; contrôler alors
les mappers du realm et le format des claims transmis à Studio.

## Accès refusé après connexion

Vérifier les autorisations de l'utilisateur et leur correspondance avec `MVIEWERSTUDIO_AUTHLIB_ALLOWED_GROUPS`.

## Le port configuré ne change pas

`env_file` alimente le conteneur ; `--env-file` alimente les expressions du Compose. Pour utiliser `PROXY_HTTP_PORT` depuis `.envs-proxy`, charger aussi ce fichier dans la commande.

Voir [Adapter à son environnement](/mviewer-galaxy/guides/environnement/).
