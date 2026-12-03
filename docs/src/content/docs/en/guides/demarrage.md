---
title: "Getting started"
description: "Prepare the configuration and start the Docker services."
sidebar:
  order: 1
---

## Prepare the repository

This guide covers Docker. For a native installation with systemd,
PostgreSQL/PostGIS and GeoServer, follow the
[installation guide](/mviewer-galaxy/en/guides/installation-ansible/).

Use Docker Engine, Git and Docker Compose **2.24.0 or later**: optional
environment files require this Compose version. From the repository root,
initialize submodules before building Studio:

```bash
git submodule update --init --recursive
```

The `mviewer/` and `mviewerstudio/` directories provide the applications; Studio
is built from `mviewerstudio/docker/Dockerfile`.

Configure the following files:

| File | Purpose |
|---|---|
| `docker/.env.docker` | Published port and UID/GID |
| `docker/.envs-proxy` | nginx server name and Studio prefix |
| `docker/.envs-mviewerstudio` | Authlib, session and application paths |
| `docker/.envs-keycloak` | Local Keycloak server |
| `docker/.envs-postgres` | PostGIS database and credentials; copy the template for a local or external database |
| `docker/.envs-geoserver` | Administrator REST credentials and PostGIS connection; prepare before starting GeoServer |
| `docker/.envs-geoserver-oidc` | GeoServer Keycloak client and OIDC URLs; create from the template and fill in |

## Choose the profiles

The supplied `docker/.env.docker` leaves `COMPOSE_PROFILES` empty: a command
without profiles starts only Mviewer and nginx. Enable optional services with
`--profile` or set `COMPOSE_PROFILES`.

Mviewer and nginx always start. The `keycloak`, `geoserver`, `postgres` and
`studio` profiles are independent and can be combined.

| Deployment | Profiles |
|---|---|
| Local Keycloak, GeoServer and PostgreSQL/PostGIS | `keycloak,geoserver,postgres` |
| Local GeoServer and PostgreSQL/PostGIS, existing Keycloak | `geoserver,postgres` |
| Local Keycloak, existing GeoServer and PostgreSQL | `keycloak` |
| Existing Keycloak, GeoServer and PostgreSQL | None |
| Add Mviewer Studio to any deployment | Add `studio` |

Once you have chosen your profiles, prepare the database credentials and OIDC
secret for local GeoServer by following the
[GeoServer and PostGIS guide](/mviewer-galaxy/en/guides/geoserver-docker/).
The profile automatically prepares `sec-oidc` in the mount and configures the
Keycloak filter after startup.

If Studio is also enabled, choose its mode in
[Studio authentication](/mviewer-galaxy/en/guides/commun/authentification-studio/). For OIDC, configure Authlib for
[local Keycloak](/mviewer-galaxy/en/guides/authentification/keycloak/local/) or
[existing Keycloak](/mviewer-galaxy/en/guides/authentification/keycloak/distant/).

For existing services, keep their own URLs: set the Keycloak issuer in Authlib,
GeoServer service URLs in maps and Studio, and database access in the GeoServer
catalogue.

## Start the services

With local Keycloak, GeoServer and PostgreSQL/PostGIS:

```bash
docker compose --env-file docker/.env.docker -f docker/docker-compose.yml \
  --profile keycloak --profile geoserver --profile postgres up -d
```

With local GeoServer and PostgreSQL/PostGIS and existing Keycloak:

```bash
docker compose --env-file docker/.env.docker -f docker/docker-compose.yml \
  --profile geoserver --profile postgres up -d
```

With local Keycloak and existing GeoServer and PostgreSQL:

```bash
docker compose --env-file docker/.env.docker -f docker/docker-compose.yml \
  --profile keycloak up -d
```

To add Studio to any command, add `--profile studio` before `up` and `--build`
after it. For example, with existing services:

```bash
docker compose --env-file docker/.env.docker -f docker/docker-compose.yml \
  --profile studio up -d --build
```

Alternatively, set `COMPOSE_PROFILES=keycloak,geoserver,postgres,studio` in
`docker/.env.docker` and run the command without `--profile` flags.

Changing profiles does not stop existing containers. Explicitly stop services
you no longer want to run locally.

## Open the applications

The root URL `/` redirects to `/mviewer/`. Routes for disabled local services
return a proxy error; use the existing services’ own URLs.

| Application | Local address | Required profile |
|---|---|---|
| Mviewer | [Open Mviewer](http://localhost/mviewer/) | Always enabled |
| Studio | [Open Studio](http://localhost/mviewerstudio/) | `studio` |
| GeoServer | [Open GeoServer](http://localhost/geoserver/web/) | `geoserver` |
| Keycloak administration | [Open the console](http://localhost/keycloak/admin/) | `keycloak` |

These URLs use HTTP port `80`. For a different port, also update the public URLs and the allowed redirects in Keycloak.

For a public HTTPS site or maps that query GeoServer from another origin, follow
the shared [Reverse proxy and HTTPS](/mviewer-galaxy/en/guides/commun/https/)
and [CORS and GeoServer access](/mviewer-galaxy/en/guides/commun/cors/) guides.
