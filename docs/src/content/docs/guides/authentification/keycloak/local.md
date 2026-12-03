---
title: "Keycloak local"
description: "Configurer le profil local et les comptes de test."
sidebar:
  order: 2
---

Le profil Docker `keycloak` fournit le realm `mviewer` pour tester la connexion
de Studio. Après avoir renseigné les paramètres de Studio et du serveur Keycloak,
démarrer les deux services et vérifier la connexion avec l’un des comptes de test.

Le realm fourni utilise le mapper standard **User Attribute** pour émettre
`studio_organization` comme texte. Pour un realm existant, configurer le même
claim ou adapter le mapping de Studio, comme décrit dans la
[référence OIDC](/mviewer-galaxy/reference/oidc/#organisation-studio).

## Configurer Studio

Dans `docker/.envs-mviewerstudio`, utiliser les valeurs du realm de test :

| Paramètre | Rôle |
|---|---|
| `MVIEWERSTUDIO_AUTHLIB_ISSUER` | URL publique du realm, utilisée pour la connexion depuis le navigateur. |
| `MVIEWERSTUDIO_AUTHLIB_METADATA_URL` | Adresse de découverte OIDC, accessible depuis Studio sur le réseau Docker. |
| `MVIEWERSTUDIO_AUTHLIB_CLIENT_ID` | Identifiant du client Studio, `mviewerstudio` dans le realm fourni. |
| `MVIEWERSTUDIO_AUTHLIB_CLIENT_SECRET` | Secret du client Studio, `mviewerstudio-local-secret` pour ce test local. |
| `SECRET_KEY` | Clé de session à remplacer par un secret aléatoire long. |

Appliquer ces paramètres dans le fichier :

```bash
MVIEWERSTUDIO_AUTHLIB_ISSUER=http://localhost/keycloak/realms/mviewer
MVIEWERSTUDIO_AUTHLIB_METADATA_URL=http://keycloak:8080/keycloak/realms/mviewer/.well-known/openid-configuration
MVIEWERSTUDIO_AUTHLIB_CLIENT_ID=mviewerstudio
MVIEWERSTUDIO_AUTHLIB_CLAIMS_MAPPING='{"organization":"studio_organization"}'
MVIEWERSTUDIO_AUTHLIB_CLIENT_SECRET=mviewerstudio-local-secret
SECRET_KEY=remplacer-par-un-secret-aleatoire-long
```

## Configurer Keycloak

Renseigner ensuite les paramètres du serveur local dans `docker/.envs-keycloak` :

| Paramètre | Valeur locale | Rôle |
|---|---|---|
| `KC_HOSTNAME` | `http://localhost/keycloak` | URL publique du serveur. |
| `KC_BOOTSTRAP_ADMIN_USERNAME` | `admin` | Nom du compte administrateur initial. |
| `KC_BOOTSTRAP_ADMIN_PASSWORD` | `admin` | Mot de passe du compte administrateur initial. |

Pour le test local, la configuration correspondante est :

```bash
KC_HOSTNAME=http://localhost/keycloak
KC_BOOTSTRAP_ADMIN_USERNAME=admin
KC_BOOTSTRAP_ADMIN_PASSWORD=admin
```

## Démarrer et vérifier la connexion

Une fois les deux fichiers renseignés, démarrer avec les profils `keycloak` et `studio` :

```bash
docker compose --env-file docker/.env.docker -f docker/docker-compose.yml --profile keycloak --profile studio up -d --build
```

Ces profils activent les services, qui utilisent les valeurs Authlib du fichier
d’environnement. Keycloak importe le realm `mviewer`, puis Studio et le proxy
attendent que sa découverte OIDC réponde en HTTP 200 avant de démarrer. Cette
attente laisse à Keycloak le temps de s’initialiser et d’importer le realm.

Lorsque les services sont prêts, ouvrir Studio et se connecter avec un compte du tableau :

| Usage | Utilisateur | Mot de passe local |
|---|---|---|
| Studio | `john.doe` | `john` |
| Test | `test` | `test` |
| Administration | `admin` | `admin` |

Le serveur fonctionne en mode développement et conserve ses données dans le
conteneur. Recréer ce dernier réimporte le realm : les modifications effectuées
dans la console sont alors réinitialisées.

## Client GeoServer

Le realm importé contient aussi le client `geoserver`. Renseigner le secret partagé
dans `docker/.envs-geoserver-oidc` avant de démarrer Keycloak. Avec le profil
`geoserver`, son extension et son filtre OIDC sont configurés automatiquement ;
voir le [guide GeoServer](/mviewer-galaxy/guides/geoserver-docker/#keycloak-et-oidc-par-défaut).

Si le conteneur de développement existe déjà, le recréer pour importer le
realm actualisé. Cette recréation réinitialise ses données ; pour conserver un
serveur existant, ajouter le mapper dans sa console et adapter les attributs des
utilisateurs. Un simple redémarrage n’importe pas les changements d’un realm existant.
