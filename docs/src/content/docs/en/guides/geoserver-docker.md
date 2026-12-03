---
title: "GeoServer and PostGIS with Docker"
description: "Use the official GeoServer image with mounted extensions and a local or existing PostGIS database."
sidebar:
  order: 2
---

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

- The mount is read-only and `INSTALL_EXTENSIONS=false`: libraries are supplied by the mount. An empty directory starts GeoServer without additional extensions.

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
cp docker/.envs-postgres.example docker/.envs-postgres
```

Set both passwords in the copied file, which is ignored by Git:

| Setting | Purpose |
|---|---|
| `POSTGRES_PASSWORD` | Password for the `postgres` cluster administrator. |
| `GALAXY_PASSWORD` | Application account password; also use this value for `postgres_password` in the Vault. |
| `POSTGRES_DB` in `docker/.env.docker` | Application database, `donneessig` by default. |
| `POSTGRES_USER` in `docker/.env.docker` | Application account owning the database, `usersig` by default; distinct from `postgres`. |

The initialization script creates the application account without superuser
privileges, its database and the PostGIS extension. It runs only on a fresh
volume. Changing the variables does not update an existing database’s credentials.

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

- In the catalogue configuration file below, set `geoserver_postgres_host` to the address reachable **from the GeoServer container**, then adjust the port, database and account.

- For a database on the Docker host, use `host.docker.internal`; `127.0.0.1` refers to the GeoServer container itself. Configure the PostgreSQL interfaces and `pg_hba.conf` to allow the Docker network.

- When switching from an already running Docker PostgreSQL service to an external database, explicitly stop `postgres`; removing the profile does not stop it.

## Replace the default administrator

The dedicated `ansible/playbooks/geoserver_admin.yml` task creates the new
account, grants the administrator role, verifies its REST access, then removes
the initial account and its role associations. If the new credentials cannot
be verified, the initial account is kept.

Create `docker/.envs-geoserver` from `docker/.envs-geoserver.example`:

| Variable | Purpose |
|---|---|
| `GEOSERVER_REST_URL` | URL reachable from the control machine, `http://127.0.0.1:8080/geoserver` by default. |
| `GEOSERVER_ADMIN_USER` | New account, `galaxy_admin` in the template; different from `admin`. |
| `GEOSERVER_ADMIN_PASSWORD` | New account password. |
| `GEOSERVER_BOOTSTRAP_ADMIN_USER` | Account to remove, `admin` by default. |
| `GEOSERVER_BOOTSTRAP_ADMIN_PASSWORD` | Current password for the old account; `geoserver` on a fresh official distribution. |

From `ansible/`:

```bash
ansible-playbook playbooks/geoserver_admin.yml
```

The local file is ignored by Git. It is read by Ansible and is not injected
when the container starts. Accounts remain in the persistent catalogue; the
task can be run again and no longer requires the old password once migration
is complete. It does not modify PostgreSQL.

## Configure the catalogue

After startup, use the same Ansible REST modules as the native installation to
configure the default `donnessig` workspace and the `postgis` datastore:

```bash
cp docker/geoserver/site.example.yml docker/geoserver/site.yml
```

| `site.yml` setting | Value to adjust |
|---|---|
| `geoserver_rest_url` | URL seen from the control machine, `http://127.0.0.1:8080/geoserver` by default. Adjust when changing the Docker port. |
| `geoserver_postgres_host` | `postgres` for the local profile, or the existing database address. |
| `geoserver_postgres_port` | `5432` by default, SQL server port seen from GeoServer. |
| `postgres_database`, `postgres_username` | The same database and account as those created or supplied. |
| `geoserver_manage_admin` | `true` to create the new Vault administrator and remove the initial account after verification. |
| `geoserver_catalog_state_file` | State file on the control machine; the example path is ignored by Git. |

Create the Vault as described in the
[Ansible guide](/mviewer-galaxy/en/guides/installation-ansible/#install-secrets).
Set `postgres_password`, `geoserver_admin_username` and
`geoserver_admin_password`. To replace the initial administrator, also set
`geoserver_bootstrap_admin_password` and choose a new username other than `admin`.
A fresh distribution initially uses `admin` / `geoserver`.
If the dedicated task above has already replaced this account, use the username
and password from `docker/.envs-geoserver` in the Vault and keep
`geoserver_manage_admin: false` to configure the catalogue only.

From `ansible/`, using your Vault path:

```bash
ansible-playbook playbooks/configure_geoserver.yml \
  -e @../docker/geoserver/site.yml -e @secrets.vault.yml --ask-vault-pass
```

This playbook configures GeoServer through REST only; it creates no systemd
service and does not modify the PostgreSQL server. Run it again after changing
credentials or catalogue settings.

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
