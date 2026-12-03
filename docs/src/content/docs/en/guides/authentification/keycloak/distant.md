---
title: "Remote Keycloak"
description: "Connect Studio to an external realm and configure its OIDC redirects."
sidebar:
  order: 3
---

## Prepare the client

In the remote realm, configure an OpenID Connect client for Studio with client authentication and the authorization code flow (Standard Flow). Copy its ID and secret into the configuration below.

Provide the scopes and claims requested by Studio. The local realm supplied in `resources/keycloak/mviewer-realm.json` can serve as a reference for the mappers.

The supplied realm uses the standard **User Attribute** mapper to emit
`studio_organization` as text. For an existing realm, configure the same claim or
adapt Studio mapping as described in the
[OIDC reference](/mviewer-galaxy/en/reference/oidc/#studio-organization).

## Configure Studio

In `docker/.envs-mviewerstudio`, enter the remote server values:

| Setting | Value to provide |
|---|---|
| `MVIEWERSTUDIO_AUTHLIB_ISSUER` | Public URL of the remote realm. |
| `MVIEWERSTUDIO_AUTHLIB_METADATA_URL` | OIDC discovery URL for that realm, reachable from Studio. |
| `MVIEWERSTUDIO_AUTHLIB_CLIENT_ID` | ID of the client created for Studio. |
| `MVIEWERSTUDIO_AUTHLIB_CLIENT_SECRET` | Secret for that client. |
| `SECRET_KEY` | Long random session key specific to Studio. |

For example, for the `mviewer` realm:

```bash
MVIEWERSTUDIO_AUTHLIB_ISSUER=https://sso.example.org/realms/mviewer
MVIEWERSTUDIO_AUTHLIB_METADATA_URL=https://sso.example.org/realms/mviewer/.well-known/openid-configuration
MVIEWERSTUDIO_AUTHLIB_CLIENT_ID=mviewerstudio
MVIEWERSTUDIO_AUTHLIB_CLAIMS_MAPPING='{"organization":"studio_organization"}'
MVIEWERSTUDIO_AUTHLIB_CLIENT_SECRET=client-secret
SECRET_KEY=replace-with-a-long-random-secret
```

Update `MVIEWERSTUDIO_AUTHLIB_METADATA_URL` for the remote server; the local value in `.envs-mviewerstudio` points to the `keycloak:8080` service.
The remote server endpoints must be reachable from the browser for sign-in and from Studio for OIDC exchanges.

Then configure the allowed return URLs in the Keycloak client:

| Redirect | Remote site | Local test |
|---|---|---|
| After sign-in | `https://your-domain/mviewerstudio/auth/callback` | `http://localhost/mviewerstudio/auth/callback` |
| After sign-out | `https://your-domain/mviewer/` | `http://localhost/mviewer/` |

Claims must match the access control configured by `MVIEWERSTUDIO_AUTHLIB_ALLOWED_GROUPS` (`MVIEWER_ACCESS` by default).

Once the configuration is saved, start Studio:

```bash
docker compose --env-file docker/.env.docker -f docker/docker-compose.yml --profile studio up -d --build
```

## Switch from the local server to the remote server

If Keycloak is already running locally, stop it first:

```bash
docker compose --env-file docker/.env.docker -f docker/docker-compose.yml --profile keycloak stop keycloak
```

Update Studio's values, then run the remote mode startup command again. The profile controls services; it does not change Authlib URLs or stop a container that is already running.

## Publish over HTTPS

The browser must be able to reach the sign-in page. Studio must be able to reach the discovery, token and public key endpoints advertised by the realm. HTTPS certificates must be trusted by the container environment.

See the [Reverse proxy and HTTPS guide](/mviewer-galaxy/en/guides/commun/https/).
