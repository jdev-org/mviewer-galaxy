---
title: "GeoServer and PostGIS with Docker"
description: "Use the official GeoServer image with mounted extensions and a local or existing PostGIS database."
sidebar:
  order: 2
---

## Prepare credentials before startup

From the repository root, copy the templates if the local files do not exist yet.
Keep any files you have already customized:

```bash
cp -n docker/.envs-geoserver.example docker/.envs-geoserver
cp -n docker/.envs-geoserver-oidc.example docker/.envs-geoserver-oidc
cp -n docker/.envs-postgres.example docker/.envs-postgres
```

Set the desired `GEOSERVER_ADMIN_USER` and `GEOSERVER_ADMIN_PASSWORD` in
`.envs-geoserver`. For a fresh installation, also set
`GEOSERVER_BOOTSTRAP_ADMIN_USER=admin` and `GEOSERVER_BOOTSTRAP_ADMIN_PASSWORD=geoserver`,
the official initial credentials. For an existing server, use its current
credentials. This lets OIDC and PostGIS tasks run before the initial account is
replaced; they do not create the new administrator. The dedicated procedure below
replaces it after GeoServer starts.

Set the client secret in `.envs-geoserver-oidc` and the `GALAXY_*` credentials in
`.envs-postgres`. For a local database, also set `POSTGRES_PASSWORD`. Git ignores
these local files.

## Configure the official image and extensions

Compose uses `docker.osgeo.org/geoserver:3.0.2`. Extensions are supplied as JAR
files in the directory mounted at `/opt/additional_libs`, following the
[official instructions](https://github.com/geoserver/docker#how-to-install-additional-extensions-from-local-folder).
The image copies these JARs into its libraries at startup.

Set the following in `docker/.env.docker`:

```dotenv
GEOSERVER_IMAGE=docker.osgeo.org/geoserver:3.0.2
GEOSERVER_HTTP_PORT=8080
GEOSERVER_EXTENSIONS_PATH=./geoserver/extensions
```

| Setting | Purpose |
|---|---|
| `GEOSERVER_IMAGE` | Official image and GeoServer version. |
| `GEOSERVER_HTTP_PORT` | REST port published on `127.0.0.1`, accessible from the Docker host. |
| `GEOSERVER_EXTENSIONS_PATH` | JAR directory, relative to `docker/` or absolute, or the named volume `geoserver_extensions`. |

- Place the extension JARs and their dependencies directly in the chosen directory, without subdirectories. The default directory is `docker/geoserver/extensions/`.

- Use extensions matching the image version exactly. For the native selection, refer to `ansible/group_vars/all/geoserver_extensions.yml`; Docker loads the JARs actually present in the mounted directory.

- For DXF without WPS, keep WFS output and omit `gs-dxf-wps-*.jar`, as in the Ansible selection.

- GeoServer reads the mount read-only and uses `INSTALL_EXTENSIONS=false`. The preparation service writes the `sec-oidc` JARs and dependencies into this directory before startup. Other extensions remain supplied by the mount.

- To use a Docker volume, set `GEOSERVER_EXTENSIONS_PATH=geoserver_extensions` and populate the volume declared by Compose with the desired JARs.

- For extensions requiring native GDAL tools, select the official `-gdal` variant matching the GeoServer version; JARs alone do not provide these tools.

After adding, replacing or removing JARs, recreate the container to start with
the image libraries and the current mount contents:

```bash
docker compose --env-file docker/.env.docker -f docker/docker-compose.yml \
  up -d --no-deps --force-recreate geoserver
```

The catalogue remains in the `geoserver_data` volume, mounted at
`/opt/geoserver_data`. `SKIP_DEMO_DATA=true` initializes the service without demo
data. Compose retains the official image’s health check.

## Use the Compose PostgreSQL/PostGIS service

The `postgres` profile adds PostgreSQL 17 and PostGIS 3.7. The service is
accessible on the Docker network without publishing an SQL port on the host.

```bash
cp -n docker/.envs-postgres.example docker/.envs-postgres
```

Configure the database, its owner administrator and both passwords in the copied
file, which is ignored by Git:

| Setting | Purpose |
|---|---|
| `POSTGRES_PASSWORD` | Password for the `postgres` cluster administrator. |
| `GALAXY_PASSWORD` | Application account password; also use this value for `postgres_password` in the Vault. |
| `GALAXY_DATABASE` | Database created during deployment, `donneessig` by default. |
| `GALAXY_USERNAME` | Database owner administrator, `usersig` by default; distinct from `postgres`. |

If you previously set `POSTGRES_DB` and `POSTGRES_USER` in `.env.docker`, move
their values to `GALAXY_DATABASE` and `GALAXY_USERNAME` in `.envs-postgres`.

The initialization script creates the owner account without superuser
privileges, its database and the PostGIS extension. It runs only on a fresh
volume. Changing the variables does not update an existing database’s credentials.

### Network access

Set the network variables in `docker/.envs-postgres`:

```dotenv
POSTGRES_LISTEN_ADDRESSES=*
POSTGRES_ALLOWED_CLIENTS=samenet
```

These two settings control complementary aspects of network access:

| Setting | Default | Purpose |
|---|---|---|
| `POSTGRES_LISTEN_ADDRESSES` | `*` | Container interfaces PostgreSQL listens on (`listen_addresses` in `postgresql.conf`). Keep `*` for GeoServer access over Docker, or provide comma-separated local IPs such as `127.0.0.1,::1`. |
| `POSTGRES_ALLOWED_CLIENTS` | `samenet` | Client IPs or CIDR networks allowed in `pg_hba.conf`, separated by commas or spaces. |

To allow specific clients, adapt this example to your networks, including
GeoServer’s Docker network:

```dotenv
POSTGRES_ALLOWED_CLIENTS=172.18.0.0/16,192.168.1.20,2001:db8::/64
```

Place client IPs in `POSTGRES_ALLOWED_CLIENTS`. The `samenet` value allows directly
connected networks, while `samehost` allows the server’s own addresses. An empty
value limits TCP connections to loopback addresses; other clients are rejected.
Allowed TCP connections require a password with `scram-sha-256`. Local socket
administration uses `peer`. These network rules apply to all databases and roles.

The startup script generates `/etc/galaxy-postgres/pg_hba.conf` and
`/etc/galaxy-postgres/postgresql.conf`. The latter includes the existing cluster
configuration and sets the listening interfaces and HBA file. Both files are
regenerated at each startup, including with an existing data volume.
After editing the variables, recreate the container to load its new environment:

```bash
docker compose --env-file docker/.env.docker -f docker/docker-compose.yml \
  --profile postgres up -d --no-deps --force-recreate postgres
```

No SQL port is published on the host. Adding a client address does not create
network connectivity to PostgreSQL by itself.

If Compose reports `Skipped: optional dependency "postgres" failed to start`,
read the `postgres` service logs. The error `superuser password is not specified`
means `POSTGRES_PASSWORD` is missing; check that `docker/.envs-postgres`
exists and set both passwords, then recreate the container while keeping its
volume:

```bash
docker compose --env-file docker/.env.docker -f docker/docker-compose.yml \
  --profile postgres up -d --no-deps --force-recreate postgres
```

With local Keycloak:

```bash
docker compose --env-file docker/.env.docker -f docker/docker-compose.yml \
  --profile geoserver --profile postgres --profile keycloak up -d
```

With existing Keycloak, keep `--profile geoserver --profile postgres` and omit
`--profile keycloak`. Add `--profile studio` before `up` and `--build` after it
to include Mviewer Studio.

## Use an existing database

- Start with `--profile geoserver` and without `--profile postgres`; the PostgreSQL container is then optional.

- Prepare a PostgreSQL database with PostGIS and an account with the required permissions.

- In `docker/.envs-geoserver`, set `GEOSERVER_POSTGIS_HOST` to the address reachable **from the GeoServer container**, then set `GEOSERVER_POSTGIS_PORT`. Set the database and credentials using `GALAXY_DATABASE`, `GALAXY_USERNAME` and `GALAXY_PASSWORD` in `docker/.envs-postgres`, which is also loaded without the `postgres` profile.

- For a database on the Docker host, use `host.docker.internal`; `127.0.0.1` refers to the GeoServer container itself. Configure the PostgreSQL interfaces and `pg_hba.conf` to allow the Docker network.

- When switching from an already running Docker PostgreSQL service to an external database, explicitly stop `postgres`; removing the profile does not stop it.

## Default Keycloak and OIDC configuration

GeoServer 3 uses `sec-oidc`, which replaces the old `sec-keycloak` adapter.
The `geoserver` profile starts two one-off tasks using the same official image:

| Service | Purpose |
|---|---|
| `geoserver-extensions` | Downloads the extension archive matching the image version, extracts its JARs into the extension directory/volume and records their checksums. |
| `geoserver-oidc` | Configures the `keycloak` filter and the `web`, `rest` and `default` chains through REST after GeoServer and the proxy have started. |

GeoServer remains supplied by the official image. Extensions load from the
mount without building a custom image.

Before the first startup, copy `docker/.envs-geoserver-oidc.example` to
`docker/.envs-geoserver-oidc` and set the client secret. This file is ignored
by Git and loaded by Keycloak, extension preparation and the OIDC task.

| Variable | Local value or purpose |
|---|---|
| `GEOSERVER_PUBLIC_URL` in `.env.docker` | `http://localhost/geoserver`; public base URL shared by links and OIDC callbacks. |
| `GEOSERVER_OIDC_ENABLED` | `true` by default; `false` disables both OIDC tasks. |
| `GEOSERVER_OIDC_ISSUER` | `http://localhost/keycloak/realms/mviewer`; public Keycloak address. |
| `GEOSERVER_OIDC_BACKEND_ISSUER` | `http://keycloak:8080/keycloak/realms/mviewer`; address used for tokens, user information and signing keys. |
| `GEOSERVER_OIDC_CLIENT_ID` | `geoserver`, separate from the Studio client. |
| `GEOSERVER_OIDC_CLIENT_SECRET` | Random client secret, injected into the local realm at import and used by GeoServer. |
| `GEOSERVER_OIDC_FILTER_NAME` | `keycloak`, included in the callback path. |

The local realm imports the `geoserver` client with these callbacks:

- Login: `http://localhost/geoserver/web/login/oauth2/code/keycloak__oidc`; the realm also accepts an explicit local HTTP port.

- Post-logout redirect: `http://localhost/geoserver/web/`.

Realm roles are added to the `roles` token claim: `ADMIN` maps to
`ROLE_ADMINISTRATOR`, and `USERS` maps to `ROLE_USERS`. The Keycloak `admin`
account can administer GeoServer; `john.doe` and `test` remain ordinary users.
Local GeoServer login and Basic Auth remain available. Layer access rules
are unchanged.

Start the profiles as described in the [startup guide](/mviewer-galaxy/en/guides/demarrage/),
then open `http://localhost/geoserver/web/` and use the OpenID Connect button.
The direct login endpoint is `/geoserver/web/oauth2/authorization/keycloak__oidc`.
Both tasks must finish with exit code `0`.
The filter is created when absent; running the task again updates the existing
filter while keeping the identifier assigned by GeoServer.

If the local realm was already imported, add the new client in Keycloak or
recreate the development Keycloak container to import the realm again.
Startup import skips an existing realm.

For an existing Keycloak server, create the client with the same settings,
replace URLs and the secret in `.envs-geoserver-oidc`, then omit the `keycloak`
profile. Also update Keycloak callbacks when changing the domain, port or filter
name. Public URLs must use HTTPS when the site uses HTTPS. With TLS terminated
at a reverse proxy, internal exchanges can use HTTP over a trusted network;
`GEOSERVER_OIDC_BACKEND_ISSUER` must target endpoints reachable from GeoServer.
Signature validation remains enabled.

The task uses the new administrator from `.envs-geoserver`. On the very first
installation it can use the initial account credentials supplied in that file.
It does not recreate that account after deletion.

To reapply only the configuration after changing settings:

```bash
docker compose --env-file docker/.env.docker -f docker/docker-compose.yml \
  --profile geoserver up -d --no-deps --force-recreate geoserver-oidc
```

Preparation is tied to the exact image version. When upgrading, prepare an
extension directory for the new version rather than mixing old and new
dependencies.

References: [migration to sec-oidc](https://docs.geoserver.org/3.0.x/en/user/extensions/oidc/migrating/),
[Keycloak configuration](https://docs.geoserver.org/main/en/user/extensions/oidc/oauth2/keycloak/),
[Keycloak import variables](https://www.keycloak.org/server/importExport#_using_environment_variables_within_the_realm_configuration_files).

## Replace the default administrator

The dedicated `ansible/playbooks/geoserver_admin.yml` task creates the new
account, grants the administrator role, verifies its REST access, then removes
the initial account and its role associations. If the new credentials cannot
be verified, the initial account is kept.

In `docker/.envs-geoserver`, prepared before startup, check these settings:

| Variable | Purpose |
|---|---|
| `GEOSERVER_REST_URL` | URL reachable from the control machine, `http://127.0.0.1:8080/geoserver` by default. |
| `GEOSERVER_ADMIN_USER` | New account, `galaxy_admin` in the template; different from `admin`. |
| `GEOSERVER_ADMIN_PASSWORD` | New account password. |
| `GEOSERVER_BOOTSTRAP_ADMIN_USER` | Account to remove, `admin` by default. |
| `GEOSERVER_BOOTSTRAP_ADMIN_PASSWORD` | Current password for the old account; `geoserver` on a fresh official distribution. |

Install Ansible Core on the control machine as described in the
[Ansible prerequisites](/mviewer-galaxy/en/guides/installation-ansible/#install-prerequisites),
then run from `ansible/`:

```bash
ansible-playbook playbooks/geoserver_admin.yml
```

The local file is ignored by Git. It is read by Ansible and the Docker REST
configuration tasks. Accounts remain in the persistent catalogue; the
task can be run again and no longer requires the old password once migration
is complete. It does not modify PostgreSQL.

## Configure the catalogue

### Automatic Docker PostGIS connection

The `geoserver-postgis` task runs with the `geoserver` profile after GeoServer
and the optional local PostgreSQL service are healthy. It creates or updates
the `postgis` datastore in workspace `donnessig`, using the database owner from
`docker/.envs-postgres`:

| Variable | Connection setting |
|---|---|
| `GALAXY_DATABASE` | Database name. |
| `GALAXY_USERNAME` | Database owner account, rather than the cluster superuser. |
| `GALAXY_PASSWORD` | Owner account password. |

REST authentication uses `GEOSERVER_ADMIN_USER` and `GEOSERVER_ADMIN_PASSWORD`
from `.envs-geoserver`. If these credentials are rejected during the initial
installation, the task uses the `GEOSERVER_BOOTSTRAP_ADMIN_*` credentials from
the same file. It does not create or remove administrator accounts.

The settings below can be added to `docker/.envs-geoserver`; the neighbouring
example file includes their defaults:

| Variable | Default |
|---|---|
| `GEOSERVER_POSTGIS_ENABLED` | `true`; set to `false` to disable the task. |
| `GEOSERVER_POSTGIS_REST_URL` | `http://geoserver:8080/geoserver`, reachable from the task container. |
| `GEOSERVER_WORKSPACE` | `donnessig`. |
| `GEOSERVER_DATASTORE` | `postgis`. |
| `GEOSERVER_POSTGIS_HOST` | `postgres`, reachable from GeoServer. |
| `GEOSERVER_POSTGIS_PORT` | `5432`. |
| `GEOSERVER_POSTGIS_SCHEMA` | `public`. |

When the local `postgres` service is absent, the task skips the default local
connection. To connect an existing database, set its hostname and port, along
with the `GALAXY_*` credentials. PostgreSQL must allow GeoServer's client address
in its network rules. The task lists available feature types to verify the real
PostGIS connection; it does not publish layers. A connection failure exits with
a nonzero code, without printing passwords. Existing workspaces and stores are
reused, including on subsequent runs and password changes. An existing default
workspace is preserved.

To apply this change to an already deployed stack, or rerun after editing settings:

```bash
docker compose --env-file docker/.env.docker -f docker/docker-compose.yml \
  --profile geoserver --profile postgres up -d --no-deps --force-recreate geoserver-postgis
```

This command assumes GeoServer and PostgreSQL are already running. Check the
result with `docker compose --env-file docker/.env.docker -f docker/docker-compose.yml logs geoserver-postgis`;
a successful run ends with `GeoServer PostGIS datastore configured and connection verified.`

## Check and preserve data

- Open `http://localhost/geoserver/web/` through nginx, adjusting the public port if necessary.

- Check the workspace, PostGIS connection and module list in the GeoServer administration interface.

- View logs with `docker compose --env-file docker/.env.docker -f docker/docker-compose.yml logs --tail 100 geoserver postgres`.

| Named volume | Contents |
|---|---|
| `geoserver_data` | GeoServer catalogue, security, styles, data and application logs. |
| `geoserver_extensions` | Additional JARs when this volume is selected as the mount source. |
| `postgres_data` | PostgreSQL cluster for the local profile. |

Volumes are preserved by `docker compose down`. The `down -v` option deletes
them. Back up data before changing PostgreSQL or GeoServer versions; changing
images does not automatically migrate data.

References: [GeoServer Docker](https://docs.geoserver.org/3.0.x/en/user/installation/docker/),
[official image configuration](https://github.com/geoserver/docker#readme),
[PostGIS image](https://github.com/postgis/docker-postgis).

For maps hosted on another origin, follow the shared
[CORS and GeoServer access guide](/mviewer-galaxy/en/guides/commun/cors/).
See [Reverse proxy and HTTPS](/mviewer-galaxy/en/guides/commun/https/) to publish
the site over HTTPS.
