---
title: "Local Keycloak"
description: "Configure the local profile and test accounts."
sidebar:
  order: 2
---

Use this guide to test Studio sign-in with the `mviewer` realm supplied in the
repository. Configure Studio first, then start the services and sign in with
one of the test accounts.

The supplied realm uses the standard **User Attribute** mapper to emit
`studio_organization` as text. For an existing realm, configure the same claim or
adapt Studio mapping as described in the
[OIDC reference](/mviewer-galaxy/en/reference/oidc/#studio-organization).

## Configure Studio

In `docker/.envs-mviewerstudio`, use the test realm values:

| Setting | Purpose |
|---|---|
| `MVIEWERSTUDIO_AUTHLIB_ISSUER` | Public realm URL used for browser sign-in. |
| `MVIEWERSTUDIO_AUTHLIB_METADATA_URL` | OIDC discovery address reachable from Studio over the Docker network. |
| `MVIEWERSTUDIO_AUTHLIB_CLIENT_ID` | Studio client ID, `mviewerstudio` in the supplied realm. |
| `MVIEWERSTUDIO_AUTHLIB_CLIENT_SECRET` | Studio client secret, `mviewerstudio-local-secret` for this local test. |
| `SECRET_KEY` | Session key to replace with a long random secret. |

Apply these settings in the file:

```bash
MVIEWERSTUDIO_AUTHLIB_ISSUER=http://localhost/keycloak/realms/mviewer
MVIEWERSTUDIO_AUTHLIB_METADATA_URL=http://keycloak:8080/keycloak/realms/mviewer/.well-known/openid-configuration
MVIEWERSTUDIO_AUTHLIB_CLIENT_ID=mviewerstudio
MVIEWERSTUDIO_AUTHLIB_CLAIMS_MAPPING='{"organization":"studio_organization"}'
MVIEWERSTUDIO_AUTHLIB_CLIENT_SECRET=mviewerstudio-local-secret
SECRET_KEY=replace-with-a-long-random-secret
```

## Configure Keycloak

Next, set the local server values in `docker/.envs-keycloak`:

| Setting | Local value | Purpose |
|---|---|---|
| `KC_HOSTNAME` | `http://localhost/keycloak` | Public server URL. |
| `KC_BOOTSTRAP_ADMIN_USERNAME` | `admin` | Initial administrator username. |
| `KC_BOOTSTRAP_ADMIN_PASSWORD` | `admin` | Initial administrator password. |

For this local test, use the following configuration:

```bash
KC_HOSTNAME=http://localhost/keycloak
KC_BOOTSTRAP_ADMIN_USERNAME=admin
KC_BOOTSTRAP_ADMIN_PASSWORD=admin
```

## Start and test sign-in

Once both files are ready, start with the `keycloak` and `studio` profiles:

```bash
docker compose --env-file docker/.env.docker -f docker/docker-compose.yml --profile keycloak --profile studio up -d --build
```

The profile selects the services; Authlib values remain those defined in the environment file. The imported realm is `mviewer`.
With these profiles, Studio and the proxy wait for the realm's OIDC discovery endpoint to return HTTP 200 before starting. This check accounts for the time needed to initialize local Keycloak and import the realm.

When the services are ready, open Studio and sign in with an account from the table:

| Purpose | Username | Local password |
|---|---|---|
| Studio | `john.doe` | `john` |
| Test | `test` | `test` |
| Administration | `admin` | `admin` |

The server runs in development mode; its data is stored inside the container. Recreating it imports the realm again and resets any changes made in the console.

## GeoServer client

The imported realm also includes the `geoserver` client. Set the shared secret in
`docker/.envs-geoserver-oidc` before starting Keycloak. With the `geoserver`
profile, its extension and OIDC filter are configured automatically; see the
[GeoServer guide](/mviewer-galaxy/en/guides/geoserver-docker/#default-keycloak-and-oidc-configuration).

If the development container already exists, recreate it to import the updated
realm. Recreation resets its data; to retain an existing server, add the mapper
in its console and update user attributes. A restart does not import changes
to an existing realm.
