---
title: "Adapt to your environment"
description: "Customize the inventory, variables, PostgreSQL, GeoServer and paths for an Ansible deployment."
---

Run commands from `ansible/` to load `ansible.cfg` and its local modules. For the full procedure,
see [Installation](/mviewer-galaxy/en/guides/installation-ansible/).

To choose public, OIDC or proxy mode and find deployment-specific settings,
see [Studio authentication](/mviewer-galaxy/en/guides/commun/authentification-studio/).

## Choose the right file

| File | Purpose |
|---|---|
| `inventories/dev/hosts.ini` | SSH address, sudo account and private key |
| `group_vars/all/` | One file per application and `common.yml` for shared settings |
| `site.yml` | Deployment settings, loaded with `-e @site.yml` |
| `secrets.vault.yml` | PostgreSQL and GeoServer credentials, Studio session key and optional OIDC/SSH/sudo secrets |
| `roles/postgres/templates/pg_hba.conf.j2` | PostgreSQL access rules to prepare before installation |

Variables passed with `-e` take precedence over playbook values. Ansible reads `secrets.vault.yml`
on the control machine without executing it through a shell.

## Variables by application

| File | Settings |
|---|---|
| `group_vars/all/common.yml` | System accounts, shared paths, common packages and public URL scheme |
| `group_vars/all/mviewer.yml` | Git source and version, shared apps/store/public directories |
| `group_vars/all/mviewerstudio.yml` | Git source and version, Gunicorn, paths and public OIDC settings |
| `group_vars/all/nginx.yml` | Public server name, HTTP port, logs and HTTPS settings |
| `group_vars/all/postgres.yml` | Packages, database and user defaults, port, socket and pg_hba template |
| `group_vars/all/geoserver.yml` | Version, archive checksum, Java, paths, ports and PostGIS catalog |
| `group_vars/all/geoserver_extensions.yml` | Extension list with URLs and SHA-256 checksums |

Both main playbooks explicitly load these files through `vars_files`, including when using a
different inventory. Keep deployment overrides in `site.yml`, loaded with `-e @site.yml`. Extra
variables override the supplied values; when several `-e @…` files define the same variable, the
last file takes precedence.

Only the reusable `logging` role retains internal defaults in `roles/logging/defaults/main.yml`.

## SSH connection and public domain

```ini
[galaxy]
production ansible_host=server.example.org ansible_user=deploy ansible_port=22
```

| Element | Explanation |
|---|---|
| `[galaxy]` | Server group targeted by the playbooks; keep this name. |
| `production` | Arbitrary alias to customize when identifying the server in Ansible. |
| `ansible_host` | Target server domain name or IP address, reachable from the control machine. |
| `ansible_user` | SSH account with sudo that performs the installation; replace the example `deploy` account. |
| `ansible_port` | Target SSH port; add this variable if the port differs from `22`. |
| `ansible_ssh_private_key_file` | Private key path on the control machine when a specific key is needed. |
| `--ask-become-pass` | Prompts for the SSH account sudo password. |

The application account is configured separately through `galaxy_user` and `galaxy_group`, both set to `mviewer` by default.

Set the public domain and ports in `site.yml`:

```yaml
nginx_server_name: maps.example.org
nginx_http_port: 80
mviewerstudio_port: 5007
geoserver_port: 8080
galaxy_public_scheme: http
```

| Element | Explanation |
|---|---|
| `nginx_server_name` | Public site domain; replace `maps.example.org` and configure its DNS. |
| `nginx_http_port` | HTTP port nginx listens on at the target; `80` by default. |
| `mviewerstudio_port` | Internal Gunicorn port; `5007` by default. |
| `geoserver_port` | Internal Jetty port; `8080` by default. |
| `galaxy_public_scheme` | Public `http` or `https` scheme forwarded to applications by nginx. |

Nginx serves `/mviewer/`, `/mviewerstudio/` and `/geoserver/`. Enable
`galaxy_home_enabled: true` to add `/accueil/`, `/header/` and `/catalogue/`.
Studio and GeoServer listen locally by default.

Behind a TLS terminator, use `galaxy_public_scheme: https`. This variable does not install a
certificate.

## Check the HTTP port before installation

Ansible checks `nginx_http_port` before installation, including with `--tags check`
and `--check`. If another service uses the port, update `site.yml`, for example:

```yaml
nginx_http_port: 8081
```

The playbook does not choose another port. It permits an existing Galaxy nginx
site on the same port. The check requires `ss` (`iproute2`) and also runs with
`--tags nginx`. Update the firewall, public URLs and OIDC callbacks when changing
the port. Local HTTPS requires port 80; use an external TLS terminator for an
alternative HTTP port and leave `nginx_https_enabled: false`.

## Dedicated Galaxy nginx site

Galaxy uses `/etc/nginx/sites-available/mviewergalaxy` and its link under
`sites-enabled/mviewergalaxy`. The role retains `default`, other sites and
`nginx.conf`. Galaxy log rotation uses `/etc/logrotate.d/mviewergalaxy-nginx`.
It backs up the site before changes and migrates the former `mviewer-galaxy`
site only when it carries its Ansible marker. Uninstallation retains other sites and backups unless full removal is requested. See [the detailed behavior](/mviewer-galaxy/en/guides/installation-ansible/#dedicated-nginx-site).

## Configure the HTTPS certificate

Local TLS management is disabled by default. With `nginx_https_enabled: true`, `install.yml` automatically calls `playbooks/configure_https.yml` at the end, after deploying and starting nginx. The playbook can also run on an existing installation; no separate run is needed during a full installation.

| Variable | Default | Purpose |
|---|---|---|
| `nginx_https_enabled` | `false` | Set explicitly to `true` to enable HTTPS. With `false`, the standalone HTTPS playbook makes no changes. |
| `nginx_https_email` | Empty string | Required Let's Encrypt contact address when HTTPS is enabled. |
| `nginx_https_certificate_name` | `nginx_server_name` | Existing or new certificate name under `/etc/letsencrypt/live/`. |

Set these values in the `site.yml` file loaded for each deployment:

```yaml
nginx_https_enabled: true
nginx_https_email: admin@example.org # Replace with your email address.
galaxy_public_scheme: https
nginx_http_port: 80
```

The playbook checks that Galaxy is installed, then installs `certbot` and `python3-certbot-nginx` through APT if needed. With the option set to `false`, it performs no remote checks or installation. The domain must reach the target on ports 80/443, including over IPv6 if an AAAA record is published. The playbook accepts the Let's Encrypt terms.

To rerun only HTTPS, from `ansible/`:

```bash
ansible-playbook playbooks/configure_https.yml -e @site.yml --ask-become-pass --check --diff
ansible-playbook playbooks/configure_https.yml -e @site.yml --ask-become-pass
```

Add `-i` for another inventory. No application secrets are required; load Vault only if it contains SSH/sudo credentials. Check mode plans package installation without installing packages or refreshing the APT cache; it does not request certificates and uses any that already exist.

The playbook obtains or reuses the certificate, configures the IPv4/IPv6 listener on port 443 and HTTP-to-HTTPS redirection, enables `certbot.timer` and installs a hook to validate and reload nginx after renewal. Keep the option set to `true` so subsequent nginx deployments retain TLS. Without a certificate and key, the nginx role stays on HTTP until the HTTPS step at the end of installation.

Setting the option to `false` skips the HTTPS playbook. Rerunning `install.yml --tags nginx` with this value removes local TLS and redirection without deleting certificates or disabling renewal. With an external TLS terminator, leave the option set to `false` and retain `galaxy_public_scheme: https`.

See the [HTTPS installation procedure](/mviewer-galaxy/en/guides/commun/https/#ansible-deployment) and [HTTPS troubleshooting](/mviewer-galaxy/en/guides/ansible/depannage/#https-unreachable-or-invalid-certificate).

## One Vault for application secrets

| Variables | Required for |
|---|---|
| `postgres_password` | PostgreSQL and GeoServer |
| `postgres_database`, `postgres_username` | Shared database identifiers; defaults are supplied by `postgres.yml` and can be overridden in Vault |
| `geoserver_admin_username`, `geoserver_admin_password` | GeoServer REST access, from the first installation |
| `mviewerstudio_secret_key` | Full deployment; at least 32 random characters, including in `public` mode |
| `mviewerstudio_oidc_client_secret` | Full deployment in `authlib` mode, together with the issuer and client ID |
| `ansible_password`, `ansible_become_password` | Optional SSH/sudo passwords, if required for connection |

Copy `secrets.example.yml` once, fill in the required values and encrypt it with `ansible-vault encrypt secrets.vault.yml`. For later changes, use `ansible-vault edit secrets.vault.yml`; keep the
existing secrets and database identifiers.

Load it explicitly with `-e @secrets.vault.yml --ask-vault-pass`. The `.vault.yml` suffix alone does
not encrypt a file or make Ansible load it. Use separate Vault files for separate environments,
selecting the matching inventory and Vault at deployment time.

Secret-bearing tasks use `no_log`; Studio environment rendering also disables `--diff` and writes a
root-only `0600` file under `/etc/mviewerstudio/` (`0700`). Vault encryption protects the source
file on the control machine.

## GIS database and network access

Copy `secrets.example.yml` to `secrets.vault.yml` if it does not exist, then configure the GIS credentials before encryption. Use `ansible-vault edit secrets.vault.yml` if it is already encrypted:

```yaml
postgres_database: donneessig
postgres_username: usersig
postgres_password: ""
```

| Element | Explanation |
|---|---|
| `postgres_database` | GIS database to reuse if present, or create if absent; `donneessig` is the default. |
| `postgres_username` | SQL account owning the database and `public` schema; `usersig` is the default. |
| `postgres_password` | Required SQL password to fill in; do not leave it empty. |

Enter the password before encrypting the file. Database and user names accept
1 to 63 lowercase letters, digits and underscores, without a leading digit.
Values follow YAML syntax: `$`, `%`, `#` and `=` remain literal. For strings
containing special characters, use single quotes and double embedded single quotes.

Then encrypt the file with `ansible-vault encrypt secrets.vault.yml` and load it
with `-e @secrets.vault.yml --ask-vault-pass`. Use
`ansible-vault edit secrets.vault.yml` for later changes.

Set the server and network access parameters in `site.yml`:

| Setting | Default | Purpose |
|---|---|---|
| `postgres_port` | See `group_vars/all/postgres.yml` | Port of the local PostgreSQL cluster to configure. |
| `postgres_socket_dir` | See `group_vars/all/postgres.yml` | Socket of the local PostgreSQL server. |
| `postgres_install` | `true` | Set to `false` to reuse installed PostgreSQL/PostGIS without installing their packages. |
| `postgres_minimum_version` | `14` | Minimum PostgreSQL major version. |
| `postgres_minimum_postgis_version` | `3` | Minimum PostGIS version. |
| `postgres_allowed_clients` | `[]` | Allowed remote clients in CIDR format, for example `[192.0.2.10/32, 10.0.0.0/24]`. |
| `postgres_listen_addresses` | `['127.0.0.1', '::1']` | Server interfaces to listen on; add `192.0.2.20`, for example, for a network interface. |

Before installing packages, the role detects the cluster on `postgres_port` and
keeps its major version. Only that cluster is started and configured; a port
mismatch stops deployment. With `postgres_install: false`, a missing cluster also
stops check mode, and the `check` tag excludes PostgreSQL/PostGIS packages from
its APT check. Ansible still manages versions, the database, SQL credentials,
logging and network access.

Versions are checked before SQL writes. An incompatible version stops deployment
without automatic migration or extension upgrade. An existing database is reused,
and PostGIS is enabled only if absent. SQL credentials and ownership of the
database and `public` schema are reconciled with the configuration; existing
tables retain their own owners.

To allow remote connections, configure clients, listening interfaces and the
firewall together. `postgres_listen_addresses` contains server addresses; keep
loopback if GeoServer uses it. Changing interfaces restarts the affected cluster.

The role replaces the whole `pg_hba.conf` file using the configured template.
The default template preserves local administration and inserts
`postgres_allowed_clients` before the `reject` rules for the SIG database and
user. A custom template must include the required rules and handle this variable
explicitly.

To change the password, edit Vault and rerun the full deployment to update both
PostgreSQL and GeoServer. Changing a database name does not migrate the old
database’s data.

## GeoServer and Studio

```yaml
geoserver_workspace: donnessig
geoserver_datastore: postgis
geoserver_postgres_host: 127.0.0.1
geoserver_postgres_port: 5432
mviewerstudio_auth_mode: public
```

| Element | Explanation |
|---|---|
| `geoserver_workspace` | GeoServer workspace to create and select as default: `donnessig` in this example. |
| `geoserver_datastore` | Name of the PostGIS store inside the workspace: `postgis` in this example. |
| `geoserver_postgres_host` | PostgreSQL address as seen by GeoServer; `127.0.0.1` for the local database. |
| `geoserver_postgres_port` | SQL port used by the GeoServer store; must match the PostgreSQL server port. |
| `mviewerstudio_auth_mode` | `public` allows access without signing in; `authlib` enables OIDC. |

The GeoServer role creates the default workspace and a store connected to the database from
`secrets.vault.yml`, without publishing layers.

Supply `geoserver_admin_username` and `geoserver_admin_password` in Vault from the first
installation. By default these are existing credentials. With `geoserver_manage_admin: true`, they
are the desired credentials; provide the current password in `geoserver_bootstrap_admin_password`
for the first migration. The old account (`geoserver_bootstrap_admin_username`, default `admin`) is
removed after the new administrator is verified, unless `geoserver_remove_bootstrap_admin: false`.
See [administrator
replacement](/mviewer-galaxy/en/guides/installation-ansible/#automatically-replace-the-geoserver-administrator).
When administrator management is disabled, the role uses these credentials without changing them.

Studio always requires `mviewerstudio_secret_key`. For OIDC, set `mviewerstudio_auth_mode: authlib`.
Configure the issuer, client and secret through `mviewerstudio_oidc_*`. The callback must match the
domain, public scheme and `mviewerstudio_url_prefix`.

The default mapping reads the text claim `studio_organization`. Configure the
provider’s **User Attribute** mapper or adapt `mviewerstudio_oidc_claims_mapping`
to its claim format, following the [OIDC reference](/mviewer-galaxy/en/reference/oidc/#studio-organization).

## Install without the home portal

Set this option in `site.yml` and load it with `-e @site.yml`:

```yaml
galaxy_home_enabled: false
```

The default is `false`. Set `galaxy_home_enabled: true` to enable the portal.
When disabled, Ansible skips copying the home page,
shared header, catalogue and fallback map. nginx redirects `/` to `/mviewer/`,
and Studio uses the same landing page.

For an existing installation, rerun the full deployment with this setting to
update nginx and the Studio environment. Existing static files are retained on
disk but no longer served. `update_home.yml` skips copying when the option is
disabled; it does not update nginx routes.

## Home page, header and catalogue

With `galaxy_home_enabled: true`, Ansible copies the local `home/`, `header/` and `catalogue/` directories to the
target. Keep them alongside `ansible/` in the control-machine checkout. The
`nginx` role copies their contents without rendering JavaScript or Mustache
as Jinja templates.

| Local source | Target directory variable | Public URL |
|---|---|---|
| `home/` | `galaxy_home_dir` | `/accueil/` (the public root redirects here) |
| `header/` | `galaxy_header_dir` | `/header/` |
| `catalogue/` | `galaxy_catalogue_dir` | `/catalogue/` |

Edit `header/config.js` for branding and navigation, `home/config.js` for the hero image and
`catalogue/data.json` for maps and favorites.

When the catalogue is empty, the home page links to `/apps/default.xml`. The `nginx` role provisions
it from `resources/mviewer/apps/default.xml` only if missing. Existing maps are preserved; set
`mviewer_default_map_source` to use a different initial example. Override `galaxy_home_source_dir`,
`galaxy_header_source_dir` and `galaxy_catalogue_source_dir` in `site.yml` when using different
local source directories.

On an installed server, run `ansible-playbook playbooks/update_home.yml -e @site.yml --ask-become-pass` to update the home page, shared header and catalogue. Omit the site file if
absent; load Vault only if connection passwords require it. Add `--check --diff` to preview changes.
This playbook copies static files only and requires no service restart. Reload the page to see
changes. Use `playbooks/install.yml --tags nginx` when nginx routes or configuration also need
updating.

The Studio link points directly to `/mviewerstudio/`. If its prefix is customized, update
`header/config.js`, `home/index.html` and `catalogue/index.html`. The `/portal/login`,
`/portal/logout` and `/portal/session` routes use the configured Studio prefix. For OIDC, allow the
public `https://your-domain/accueil/` post-logout redirect. A full deployment updates the Studio
environment so anonymous visitors return to the home page.

## Add or update GeoServer extensions

### Prepare the GeoServer archive with extensions

Initial installation automatically prepares the archive on the control machine
(`geoserver_prepare_archive: true` by default), including when using
`install.yml --tags geoserver`. You do not need to run `prepare_geoserver.yml` or
set `geoserver_local_archive`. The control machine needs Python 3.11+, Ansible
and `unzip`.

Extensions come from `group_vars/all/geoserver_extensions.yml`. To install
GeoServer without additional plugins, set the following in `site.yml`:

```yaml
geoserver_extensions: []
```

An empty list is supported: no plugin is downloaded or integrated. The archive
contains the official distribution and a manifest recording the empty selection.
Versions and checksums are verified for nonempty selections. Automatic archives
and caches are isolated per target under `ansible/artifacts/geoserver/`, ignored
by Git, to avoid collisions between servers. Preparation prints the output path.

Preparation is skipped in `--check` mode and when a distribution is already
installed. Changing the selection therefore leaves an existing server’s extensions
unchanged: run `playbooks/geoserver_extensions.yml` manually to update them.

Manual preparation remains available from `ansible/`:

```bash
ansible-playbook playbooks/prepare_geoserver.yml -e @site.yml
```

By default, manual preparation produces
`ansible/artifacts/geoserver/geoserver-3.0.2-bundle.zip` for GeoServer 3.0.2.
To use that archive instead of automatic preparation, set its absolute path on
the control machine in `site.yml`:

```yaml
geoserver_local_archive: /path/ansible/artifacts/geoserver/geoserver-3.0.2-bundle.zip
```

Its version and selection must match the deployment settings. The manifest and
SHA-256 transfer checksum are verified before extraction. To use the official
distribution directly without extensions, set `geoserver_prepare_archive: false`
and leave `geoserver_local_archive: ""`.

After installation, add extensions only by manually running:

```bash
ansible-playbook playbooks/geoserver_extensions.yml -e @site.yml --ask-become-pass
```

`install.yml` does not run this extension update playbook. Required system tools,
such as GDAL utilities, remain installed on the target.

### Edit the extension list

Open `group_vars/all/geoserver_extensions.yml`. It contains the target version
and each extension's name, HTTPS URL and SHA-256 checksum. Extensions are
integrated into a prepared archive or added later by manually running the dedicated playbook.

| Feature | Extension identifier |
|---|---|
| OGC API Features | `ogcapi-features` |
| SLD service | `sldservice` |
| DXF, Excel, GeoPackage, KML/KMZ output | `dxf`, `excel`, `geopkg-output`, `kml` |
| OGR output and vector tiles | `ogr-wfs`, `vectortiles` |
| Image Pyramid coverage | `pyramid` |
| Data import | `importer` |
| YSLD, CSS and Chart Symbolizer styling | `ysld`, `css`, `charts` |
| Cross-layer filtering | `querylayer` |

The default selection includes 14 extensions. It excludes GDAL raster support.
DXF, Excel and OGR output target WFS; WPS is not installed. The DXF entry uses
`exclude_jars` to skip its optional WPS JAR, following the
[DXF installation instructions](https://docs.geoserver.org/stable/en/user/extensions/dxf/).

OGR requires `gdal-bin` for `ogr2ogr`. Image Pyramid adds `python3-gdal` for the
`gdal_retile.py` preparation tool. These packages are installed according to the
selection when using a prepared archive or manually running the extension playbook. This selection requires no GDAL
Java/JNI bindings.

To add an extension, append an entry to the list. This is the supplied CSS entry:

```yaml
  - name: css
    url: https://downloads.sourceforge.net/project/geoserver/GeoServer/3.0.2/extensions/geoserver-3.0.2-css-plugin.zip
    checksum: sha256:fd067a425f883f9aafbeb555c5f0033daa45e55652df7ea53d2700cea68e402d
```

Match the archive version exactly to `geoserver_version` and compute its SHA-256
from the downloaded file:

```bash
sha256sum geoserver-3.0.2-css-plugin.zip
```

See the [official GeoServer release page](https://geoserver.org/release/3.0.2/)
for the release and available extensions.

### Apply changes to an installed GeoServer

Run from `ansible/` on the control machine, first in check mode, then normally:

```bash
ansible-playbook playbooks/geoserver_extensions.yml -e @site.yml --ask-become-pass --check --diff
ansible-playbook playbooks/geoserver_extensions.yml -e @site.yml --ask-become-pass
```

Omit `-e @site.yml` if the file does not exist. This playbook requires no
application secrets and does not rerun PostgreSQL, Studio or catalog configuration.
If SSH/sudo passwords are stored in Vault, add
`-e @secrets.vault.yml --ask-vault-pass`.

The dedicated `geoserver_extensions` role verifies checksums and shared libraries
before changing the service. When JAR files differ, it stops GeoServer, installs
only new or changed files, starts the service and waits for the web interface.
An unchanged second run does not restart GeoServer.

Check mode reports archives missing from cache without downloading them; their
contents will be validated during a normal run.

The role installs and updates listed extensions. Removing an entry does not
delete its installed JAR files, as libraries may be shared.

### Verify installation

Open `http://<server>/geoserver/web/` and check module status. Verify output
formats in WFS/WMS capabilities, available style formats and Image Pyramid when
creating a raster store. OGC API Features is served at `/geoserver/ogc/features/v1`.

## Paths and versions

| Variable | Default | Purpose |
|---|---|---|
| `galaxy_install_dir` | `/var/www/mviewergalaxy` | Site root containing the home page and Mviewer sources |
| `mviewerstudio_install_dir` | `/srv/apps/mviewerstudio` | Studio sources and its Python virtual environment |
| `mviewer_apps_dir` | `/srv/data/mviewer/apps` | Mviewer map configurations |
| `mviewer_store_dir` | `/srv/data/mviewer/store` | Maps saved by Studio |
| `mviewer_public_dir` | `/srv/data/mviewer/public` | Maps published by Studio |
| `geoserver_data_dir` | `/srv/data/geoserver/datadir` | GeoServer catalog, data and security configuration |
| `galaxy_logs_dir` | `/srv/logs` | Log root with one directory per application |

Mviewer links, nginx and Studio permissions follow these variables. Back up the existing data
directories. Move existing data before changing paths: the playbook does not migrate data
automatically.

Pin `mviewer_version` and `mviewerstudio_version` to tags or SHAs for reproducible deployments. For
GeoServer, update `geoserver_version` together with `geoserver_archive_checksum`.

`logging_rotate` sets the number of retained log archives (14 by default).

## Run a single role or upgrade

```bash
ansible-playbook playbooks/install.yml --tags check -e @site.yml --ask-become-pass
ansible-playbook playbooks/install.yml --tags postgres -e @site.yml -e @secrets.vault.yml --ask-vault-pass --ask-become-pass
ansible-playbook playbooks/install.yml --tags geoserver -e @site.yml -e @secrets.vault.yml --ask-vault-pass --ask-become-pass
ansible-playbook playbooks/upgrade_mviewer.yml -e @site.yml --ask-become-pass
```

Omit `-e @site.yml` if no site file was created, and `--ask-become-pass` when sudo does not require
a password.

The `postgres` and `geoserver` tags do not require Studio secrets. GeoServer needs an existing
PostGIS database; run `postgres` first if necessary. Checks and Mviewer upgrades need no application
secrets; load Vault if it contains the SSH/sudo passwords required for connection.
