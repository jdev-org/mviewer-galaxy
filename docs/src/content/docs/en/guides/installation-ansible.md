---
title: "Installation"
description: "Install Mviewer, Studio, PostgreSQL/PostGIS and GeoServer on a server running systemd."
sidebar:
  order: 2
next:
  label: "Adapt to your environment"
  link: /mviewer-galaxy/en/guides/ansible/environnement/
---

The playbook installs Mviewer, Studio with Gunicorn, PostgreSQL/PostGIS, GeoServer with Jetty and
Java 21, nginx and logrotate. Applications run as systemd services.

Studio allows public access by default. To control access, enable OIDC with an
external identity provider as described in the steps below.

To choose public, OIDC or proxy mode and find deployment-specific settings,
see [Studio authentication](/mviewer-galaxy/en/guides/commun/authentification-studio/).

## Overall installation plan

| Step | Action | Expected result |
|---|---|---|
| 1. [Check prerequisites](#install-prerequisites) | Prepare Ansible on the control machine and a target with systemd, Python 3.11+ and Java 21 available through APT. | An environment compatible with the roles. |
| 2. [Customize the installation](#install-customization) | Choose the inventory, SSH account and service accounts. | A reachable server and identified accounts. |
| 3. [Set site parameters](#install-site) | Create `site.yml` with the public domain and desired settings. | Deployment-specific configuration. |
| 4. [Prepare the GIS database](#install-database) | Set the database, SQL user and password in `secrets.vault.yml`. | Credentials shared by PostgreSQL and GeoServer. |
| 5. [Prepare PostgreSQL access](#install-network) | Set server interfaces and allowed clients in `site.yml`. | Network rules ready before installation. |
| 6. [Prepare secrets](#install-secrets) | Set GeoServer credentials, the Studio key and optional OIDC secrets, then encrypt Vault. | Secrets available to the playbook. |
| 7. [Check and deploy](#install-deployment) | Check prerequisites, then run the playbook with site settings and secrets. | Applications installed and services configured. |
| Optional. [Configure HTTPS](#configure-https-with-lets-encrypt) | Set `nginx_https_enabled` in `site.yml` before deployment. | Certificate, redirection and renewal configured. |
| 8. [Check applications](#install-applications) | Open public URLs and [inspect services and logs](#install-operations). | Mviewer, Studio and GeoServer available; home portal when enabled. |
| 9. [Configure CORS if needed](#install-cors) | Allow client origins when maps query GeoServer from another origin. | Browser requests allowed for those clients. |

<div class="ansible-section-anchor" id="install-components"></div>

## Dependencies and versions

The versions below match the repository defaults. APT package versions depend on the target
distribution and configured repositories. The playbook does not pin them to specific releases.

| Component | Default version or reference | Installation and configuration |
|---|---|---|
| Mviewer | `master` branch | Git sources; `mviewer_version` also accepts a tag or SHA |
| Mviewer Studio | `oauth2-proxy-keycloak` branch | Git sources; `mviewerstudio_version` also accepts a tag or SHA |
| GeoServer | `3.0.2` | Official archive; `geoserver_version` and `geoserver_archive_checksum` |
| Jetty | `12.1.14` | Bundled with the GeoServer `3.0.2` archive; its version follows the GeoServer distribution |
| Java / OpenJDK | `21` | APT package `openjdk-21-jre-headless`; patches come from the target repositories |
| Python | `3.11` minimum | Existing Python or APT package `python3`, with `python3-pip` and `python3-venv` |
| Gunicorn | `>20` in the current Studio dependencies | Installed by pip in the Studio virtual environment, following `install/requirements.txt` from the deployed revision |
| PostgreSQL | Version provided by the target APT repositories | Package `postgresql`, configurable through `postgres_packages` |
| PostGIS | Version provided by the target APT repositories | Packages `postgresql-postgis` and `postgis`, for the PostgreSQL version supplied by those repositories |
| nginx | Version provided by the target APT repositories | Package `nginx`; serves pages and proxies Studio and GeoServer |
| logrotate | Version provided by the target APT repositories | Package `logrotate`, with `logrotate.timer` enabled |
| System tools and libraries | Versions provided by the target APT repositories | `git`, `ca-certificates`, `unzip`, `libxml2-dev`, `libxslt1-dev` |

Other Studio Python dependencies also follow its `install/requirements.txt`.

Git branches can change: use a tag or SHA to pin sources.

Ansible Core `2.16+` on the control machine and systemd on the target are prerequisites rather than
components installed by the playbook.

For detailed settings, see [Adapt to your
environment](/mviewer-galaxy/en/guides/ansible/environnement/). If a deployment fails, check
[Ansible troubleshooting](/mviewer-galaxy/en/guides/ansible/depannage/).

<div class="ansible-section-anchor" id="install-prerequisites"></div>

## Prerequisites

- Control machine: Ansible Core 2.16 or later, Python 3.11+, `unzip` for automatic GeoServer preparation and a copy of this repository.
- Target: Debian 12+ or Ubuntu 22.04+, running systemd, with an SSH account that can use sudo.
- Python 3.11+ and `openjdk-21-jre-headless` installed or available in the target's APT repositories.
- Outbound access to APT, Git and Python repositories, plus SourceForge and its mirrors for GeoServer.

The `common` role can install Python if it is missing and available through APT. The base
repositories of some releases, including Debian 12, do not provide Java 21: prepare a suitable
repository before deployment. The roles do not add a Java repository.

No external Ansible collection is required.

### Check prerequisites

On the control machine, check Ansible Core (2.16+) and Git:

```bash
ansible --version
git --version
```

Then connect to the target, replacing the user and server:

```bash
ssh deploy@server.example.org
```

In that SSH session, check the distribution (Debian 12+ or Ubuntu 22.04+),
the main process (`systemd`) and sudo privileges:

```bash
cat /etc/os-release
ps -p 1 -o comm=
sudo -v
```

Check installed versions, then the candidates available through APT:

```bash
python3 --version
java -version
apt-cache policy python3 openjdk-21-jre-headless
```

Python must be version 3.11+ and Java version 21. A missing command means the
component is not installed yet: check its APT candidate instead. A missing or
insufficient candidate requires preparing the repositories before deployment.
`apt-cache policy` uses the local APT cache; refresh it with `sudo apt-get update`
if necessary.

If `postgres_install: false`, also check the existing cluster and its version:

```bash
pg_lsclusters
sudo -u postgres psql -h /var/run/postgresql -p 5432 -d postgres -c 'SHOW server_version;'
sudo -u postgres psql -h /var/run/postgresql -p 5432 -d postgres -c "SELECT name, default_version FROM pg_available_extensions WHERE name = 'postgis';"
```

Adjust the socket and port to `postgres_socket_dir` and `postgres_port`. The
default minimums are PostgreSQL 14 and PostGIS 3. The last command checks whether
PostGIS is available for that server; it does not enable it in a database.

Return to the control machine for the remaining steps.

Run every command below from the repository's `ansible/` directory so that Ansible loads `ansible.cfg` and its local modules:

```bash
cd ansible
```

<div class="ansible-section-anchor" id="install-customization"></div>

## Customize the installation

Prepare your deployment settings before running the playbook. Keep repository
files as defaults and put your overrides in the following files:

| File | What to customize |
|---|---|
| `inventories/<environment>/hosts.ini` | Target server address, SSH user, port and private key |
| `site.yml` | Public domain, service accounts, paths, ports and optional components |
| `secrets.vault.yml` | SQL password, GeoServer administrator credentials and Studio secrets |

The repository provides `ansible/site.example.yml`, a commented example without
secrets. Copy it to `ansible/site.yml` on the control machine, then adapt it as
explained in [Set the site parameters](#install-site). To use another location,
pass its path with `-e @/path/to/site.yml`.

The SSH account must already exist on the target. Ansible creates the service
accounts and provisions the application SQL account. GeoServer administrator
accounts and Studio OIDC users are managed in their respective applications.

<div class="ansible-section-anchor" id="install-ssh"></div>

### Choose the host and SSH account

If the deployment account does not exist yet, an administrator can create it
**on the target** (example for Debian/Ubuntu):

```bash
sudo adduser deploy
sudo usermod -aG sudo deploy
```

From the **control machine**, install your public SSH key:

```bash
ssh-copy-id -i ~/.ssh/id_ed25519.pub deploy@server.example.org
```

Replace the account, hostname and key with your own values. The key pair must
already exist; add `-p <port>` to `ssh-copy-id` if SSH uses a nonstandard port.
The playbook does not create its own SSH access account or change the SSH port.

Edit `inventories/dev/hosts.ini`:

```ini
[galaxy]
mviewer-dev ansible_host=server.example.org ansible_user=deploy
```

| Element | Explanation |
|---|---|
| `[galaxy]` | Server group targeted by the playbooks; keep this name. |
| `mviewer-dev` | Arbitrary alias to customize when identifying the server in Ansible. |
| `ansible_host` | Target server domain name or IP address, reachable from the control machine. |
| `ansible_user` | SSH account with sudo that performs the installation; replace the example `deploy` account. |
| `ansible_port` | Target SSH port; add this variable if the port differs from `22`. |
| `ansible_ssh_private_key_file` | Private key path on the control machine when a specific key is needed. |

By default, the `mviewer` system account created by the `common` role runs Mviewer Studio and writes to its data and log directories.

To use a specific key, add `ansible_ssh_private_key_file=/path/to/key` to the server line.

For production, create a separate inventory, for example
`inventories/production/hosts.ini`:

```ini
[galaxy]
maps-prod ansible_host=192.0.2.20 ansible_user=deploy ansible_port=22 ansible_ssh_private_key_file=~/.ssh/id_ed25519
```

`ansible_host` is the address used for SSH. It can differ from the public domain
configured through `nginx_server_name`. Replace the example IP and verify access:

```bash
ansible galaxy -i inventories/production/hosts.ini -m ping
```

This Ansible check requires Python on the target. Keep SSH/sudo passwords in
Vault when needed, rather than in the inventory.


<div class="ansible-section-anchor" id="install-site"></div>

### Set the site parameters

From `ansible/`, copy the provided example:

```bash
cp site.example.yml site.yml
```

Edit `site.yml` with your deployment settings. The full example covers service
accounts, paths, PostgreSQL, the optional portal and GeoServer. Its basic public
settings include:

```yaml
nginx_server_name: maps.example.org
mviewerstudio_auth_mode: public
geoserver_workspace: donnessig
geoserver_datastore: postgis
```

| Element | Explanation |
|---|---|
| `nginx_server_name` | Public site domain; replace `maps.example.org` and configure its DNS. |
| `mviewerstudio_auth_mode` | `public` allows access without signing in; `authlib` enables OIDC. |
| `geoserver_workspace` | GeoServer workspace to create and select as default: `donnessig` in this example. |
| `geoserver_datastore` | Name of the PostGIS store inside the workspace: `postgis` in this example. |

`nginx_server_name` is the public hostname of the site. Point its DNS record to the server.

Variables are split between `group_vars/all/common.yml` and one file per application under
`group_vars/all/`. Secrets belong in `secrets.vault.yml`. Both playbooks explicitly load the
application settings and extension list in `group_vars/all/`. Deployment overrides in `-e @site.yml`
take precedence.

Sources are cloned from their Git repositories on the target. Local submodule changes are not
transferred.

For a public HTTPS URL, use the [optional HTTPS playbook](#configure-https-with-lets-encrypt) or a TLS terminator in front of nginx. In either case, set `galaxy_public_scheme: https` to adjust public URLs and forwarded headers. The HTTPS playbook or TLS terminator handles certificate configuration.

| File | Settings |
|---|---|
| `group_vars/all/common.yml` | System accounts, shared paths, common packages and public URL scheme |
| `group_vars/all/mviewer.yml` | Git source and version, shared apps/store/public directories |
| `group_vars/all/mviewerstudio.yml` | Git source and version, Gunicorn, paths and public OIDC settings |
| `group_vars/all/nginx.yml` | Public server name, HTTP port, logs and HTTPS options |
| `group_vars/all/postgres.yml` | Packages, database and user defaults, port, socket and pg_hba template |
| `group_vars/all/geoserver.yml` | Version, archive checksum, Java, paths, ports and PostGIS catalog |
| `group_vars/all/geoserver_extensions.yml` | Extension list, archive URLs and SHA-256 checksums |

### Customize service and application accounts

Choose service account names in `site.yml` before the first deployment:

```yaml
galaxy_user: cartographie
galaxy_group: cartographie
geoserver_user: geoserver_service
geoserver_group: geoserver_service
```

| Account | Variables | How it is managed |
|---|---|---|
| SSH deployment user | `ansible_user` in the inventory | Created beforehand by a system administrator, with sudo access |
| Studio Linux service account | `galaxy_user`, `galaxy_group` in `site.yml` | Created by Ansible; defaults to `mviewer` |
| GeoServer Linux service account | `geoserver_user`, `geoserver_group` in `site.yml` | Created by Ansible; defaults to `geoserver` |
| Application SQL user | `postgres_username`, `postgres_password` in Vault | Created or configured by Ansible; owns the GIS database and `public` schema |
| GeoServer web/API administrator | `geoserver_admin_username`, `geoserver_admin_password` in Vault | Existing account by default; created/configured when `geoserver_manage_admin: true` |
| Studio users in OIDC mode | Accounts in your identity provider, such as Keycloak | Created in that provider; no Linux account is required for each user |

Service accounts have no interactive login and are separate from `ansible_user`.
PostgreSQL's Linux administrator account remains `postgres`; `postgres_username`
is an application SQL account. The GeoServer administrator can be replaced by
Ansible as described below, or managed manually through GeoServer. See
[application secrets](#install-secrets) and [GIS database settings](#install-database).

#### Automatically replace the GeoServer administrator

Enable account management and identify the old user in `site.yml`:

```yaml
geoserver_manage_admin: true
geoserver_bootstrap_admin_username: admin
geoserver_remove_bootstrap_admin: true
```

Set the new credentials and the old account’s current password in `secrets.vault.yml`:

```yaml
geoserver_admin_username: maps_administrator
geoserver_admin_password: "" # Fill in the NEW password.
geoserver_bootstrap_admin_password: "" # The old account’s CURRENT password.
```

A fresh official distribution uses `admin` with the initial password `geoserver`.
For an existing installation, supply its current credentials. Create/encrypt Vault
as described in [application secrets](#install-secrets), then run installation or
only the GeoServer role:

```bash
ansible-playbook playbooks/install.yml --tags geoserver \
  -e @site.yml -e @secrets.vault.yml --ask-vault-pass --ask-become-pass
```

Ansible creates or repairs and enables the new user, then assigns the `ADMIN` role
from the `default` role service. It verifies the new credentials against the
administrator-only user API before removing the old user’s role associations and
account. If verification fails, the old account is preserved. Subsequent runs try
the new administrator first, so the old password can be removed from Vault after
a successful migration.

The new username must differ from the old one when deletion is enabled.
`geoserver_remove_bootstrap_admin: false` keeps the old account, or allows rotating
a password with the same username. For customized security, adapt
`geoserver_admin_user_service`, `geoserver_admin_role_service` and
`geoserver_admin_role` to writable services. Like other steps requiring a running
server, this migration is skipped in `--check` mode. Without
`geoserver_manage_admin: true`, Ansible uses an existing administrator.

### Enable optional components and deploy your settings

Examples of additional `site.yml` settings:

```yaml
galaxy_home_enabled: false # Optional home page, shared header and catalog.
postgres_install: false # Reuse PostgreSQL/PostGIS already installed.
```

Use `postgres_install: true` (the default) when Ansible should install the database
packages. Keep the same inventory, site settings and Vault on subsequent runs:

```bash
ansible-playbook playbooks/install.yml \
  -i inventories/production/hosts.ini \
  -e @site.yml -e @secrets.vault.yml \
  --ask-vault-pass --ask-become-pass
```

Run this after completing the database, network and Vault sections below.
`-e @site.yml` overrides the defaults explicitly loaded by the playbooks, including
when using a custom inventory. Changing an inventory alias does not create a
server, configure its public DNS or create application users.

<div class="ansible-section-anchor" id="install-database"></div>

## Prepare the GIS database

```bash
cp secrets.example.yml secrets.vault.yml
chmod 600 secrets.vault.yml
```

The `secrets.example.yml` template provides the structure for the local
`secrets.vault.yml` file, which holds your deployment’s PostgreSQL credentials.

Edit `secrets.vault.yml` with the desired values and your own password:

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

The password is required. Values follow YAML syntax and are passed to the modules without shell
interpretation. Git ignores `secrets.vault.yml`. Ansible reads it on the control machine. Load the
encrypted file with `-e @secrets.vault.yml --ask-vault-pass`.

The role reuses the database if present and creates it only if absent. Existing tables and data are
preserved; SQL credentials and database/schema ownership are still reconciled with the configured
values. The user owns both the database and the `public` schema, can log in and has no superuser
privileges. SQL accounts are separate from Linux and SSH accounts.

Set `postgres_install: false` in `site.yml` to reuse PostgreSQL/PostGIS already installed on the
target, without installing their packages. The default is `true`. A missing cluster stops deployment
even in check mode. Version checks, database creation/reuse, SQL credentials, logging and network
configuration remain managed by Ansible. The `check` tag excludes PostgreSQL/PostGIS packages from
its APT check when this option is false.

Before installing packages, the role detects an existing cluster on `postgres_port` and keeps its
major version. Only that cluster is started and configured; a port mismatch stops deployment.

The minimum versions are `postgres_minimum_version: 14` and `postgres_minimum_postgis_version: 3`,
configurable in `site.yml`. Versions are checked before SQL writes. An incompatible version stops
deployment without automatic migration or extension upgrade. An existing database is reused; PostGIS
is enabled only if absent. SQL credentials and database/schema ownership are still reconciled.

<div class="ansible-section-anchor" id="install-network"></div>

### Prepare network access before installation

Configure these lists in `site.yml`, loaded with `-e @site.yml`:

```yaml
postgres_listen_addresses:
  - 127.0.0.1
  - '::1'
  - 192.0.2.20
postgres_allowed_clients:
  - 192.0.2.10/32
  - 10.0.0.0/24
```

Replace the examples with your addresses. `postgres_listen_addresses` contains server interfaces, not client addresses. Keep loopback if GeoServer uses it. `postgres_allowed_clients` contains client IPs/networks in CIDR format (`/32` for one IPv4 address, `/128` for one IPv6 address).

The default template preserves local access and inserts client rules before the rejection rules for the SIG database and user. It replaces the entire `pg_hba.conf`: include any other rules you need in a custom template. By default, only local interfaces are used (`['127.0.0.1', '::1']`) and no remote clients are added (`[]`). Configure the firewall for the desired access.

For rule syntax and authentication methods, see the [PostgreSQL documentation on `pg_hba.conf` (French)](https://docs.postgresql.fr/12/auth-pg-hba-conf.html).

<div class="ansible-section-anchor" id="install-secrets"></div>

## Complete and encrypt the application Vault

Ansible Vault encrypts files containing deployment passwords and secrets. Use `secrets.example.yml` as a template to create your `secrets.vault.yml` file, which is decrypted when running playbooks using the Vault password.

```bash
# Use the file prepared for the GIS database.
python3 -c 'import secrets; print(secrets.token_hex(32))'
```

| Element | Explanation |
|---|---|
| `secrets.example.yml` / `secrets.vault.yml` | Supplied example and deployment secrets file to customize and encrypt. |
| `mviewerstudio_secret_key` | Random session key of at least 32 characters, required even in public mode. |
| `geoserver_admin_username`, `geoserver_admin_password` | Desired GeoServer REST credentials when account management is enabled, otherwise current credentials; required from the first installation. |
| `mviewerstudio_oidc_client_secret` | OIDC client secret in `authlib` mode. |
| `ansible_password`, `ansible_become_password` | Optional SSH/sudo passwords; keep these in Vault when needed. |

Set `mviewerstudio_secret_key` in `secrets.vault.yml` to the generated value. Set
`geoserver_admin_username` and `geoserver_admin_password` to the desired credentials when
`geoserver_manage_admin: true`, otherwise to the current credentials. Account migration also needs
the current password in `geoserver_bootstrap_admin_password` on its first run.

Encrypt the file:

```bash
ansible-vault encrypt secrets.vault.yml
```

A fresh GeoServer distribution initially uses `admin` / `geoserver`. For an existing server, use its
current credentials. With `geoserver_manage_admin: false`, the role uses these credentials without
changing the account.

Edit the encrypted file later with `ansible-vault edit secrets.vault.yml`; keep an existing Vault
instead of replacing it with the template. The file is not loaded automatically: add `-e @secrets.vault.yml --ask-vault-pass` to commands that need it.


Keep this file on the control machine; Git ignores it. Studio still requires a
session key in `public` mode.

To enable OIDC, set `mviewerstudio_auth_mode: authlib` in `site.yml` and provide the issuer and
client secret using the `mviewerstudio_oidc_*` variables. The target must be able to reach the
issuer. The public callback is `https://maps.example.org/mviewerstudio/auth/callback`. Adapt it to
your site. The playbook does not install Keycloak.

<div class="ansible-section-anchor" id="install-deployment"></div>

## Check and deploy

Check the inventory, syntax and prerequisites:

```bash
ansible-inventory --graph
ansible-playbook playbooks/install.yml --syntax-check
ansible-playbook playbooks/install.yml --tags check -e @site.yml --ask-become-pass
```

| Element | Explanation |
|---|---|
| `ansible-inventory --graph` | Displays groups and servers in the loaded inventory. |
| `playbooks/install.yml` | Main Mviewer Galaxy installation playbook. |
| `--syntax-check` | Checks playbook syntax without deploying applications. |
| `--tags check` | Runs only prerequisite checks. |
| `-e @site.yml` | Loads custom site settings from the control machine. |
| `--ask-become-pass` | Prompts for the SSH account sudo password; omit for passwordless sudo. |

The prerequisite check requires no application secrets. If SSH/sudo passwords are stored in Vault,
load it for this command too. It checks sudo privileges, the target system, APT packages and access
to Git repositories.

Once the prerequisites are checked, preview the changes with the first command
(`--check --diff`), then apply the deployment with the second:

```bash
ansible-playbook playbooks/install.yml -e @site.yml -e @secrets.vault.yml --ask-vault-pass --ask-become-pass --check --diff
ansible-playbook playbooks/install.yml -e @site.yml -e @secrets.vault.yml --ask-vault-pass --ask-become-pass
```

| Element | Explanation |
|---|---|
| `playbooks/install.yml` | Deploys all roles on servers in the `galaxy` group. |
| `-e @site.yml` | Loads site-specific variables. |
| `-e @secrets.vault.yml` | Loads encrypted secrets. |
| `--ask-vault-pass` | Prompts for the password used to decrypt the Vault file. |
| `--ask-become-pass` | Prompts for the SSH account sudo password. |
| `--check` | Simulates changes supported by the roles. |
| `--diff` | Displays differences for unhidden files; sensitive tasks remain protected by `no_log`. |
| `-i inventories/production/hosts.ini` | Optional argument selecting another inventory. |

Omit `--ask-become-pass` if sudo does not require a password. To use another inventory, add `-i inventories/production/hosts.ini` to each command.

Check mode requires Python to be installed on the target. It does not validate service startup, SQL
provisioning, PostgreSQL access rules or GeoServer catalog configuration.

Subsequent runs preserve data and reconcile the configuration. Changing the password in
`secrets.vault.yml` updates PostgreSQL and the GeoServer store.

Repeating the playbook with unchanged sources and parameters lets you check idempotence. Pin Git
versions to tags or SHAs for a reproducible deployment.

Changing a database name creates a new database without migrating the old one.

Initial installation automatically prepares GeoServer and its selected extensions on the control machine before transfer (`geoserver_prepare_archive: true`). No separate command is needed. An empty `geoserver_extensions: []` selection is supported and adds no plugins. An explicitly configured `geoserver_local_archive` replaces automatic preparation. The selection of 14 extensions and their SHA-256 checksums is defined in `group_vars/all/geoserver_extensions.yml`. To add extensions after installation, run `playbooks/geoserver_extensions.yml` manually; `install.yml` does not run it. See [extension management](/mviewer-galaxy/en/guides/ansible/environnement/#add-or-update-geoserver-extensions). GDAL raster support is excluded; OGR and Image Pyramid install the `gdal-bin` and `python3-gdal` tools.

<div class="ansible-section-anchor" id="install-applications"></div>

The preflight check also checks `nginx_http_port` before installation. If the port is occupied, it asks you to change the value in `site.yml` (for example to `8081`) and stops deployment. It does not select another port. Rerunning on the port already used by the managed Galaxy site is allowed. See [HTTP port checks](/mviewer-galaxy/en/guides/ansible/environnement/#check-the-http-port-before-installation).

## Dedicated nginx site

Installation uses the dedicated `/etc/nginx/sites-available/mviewergalaxy` configuration and leaves existing configurations (`default`, other sites and `nginx.conf`) in place.

Logs are configured at site level with rotation through `/etc/logrotate.d/mviewergalaxy-nginx`.

> Note: the site configuration file is backed up before each change (`.back`).

The old `mviewer-galaxy` site is migrated only if marked `# Géré par Ansible.`:

- Back up to `mviewer-galaxy.backup`.
- Enable the new site.
- Remove the old name.

Uninstallation targets Galaxy files and retains unrelated sites and backups unless full removal is requested. The old rotation rule in `/etc/logrotate.d/nginx` is moved to `/etc/nginx/nginx.logrotate.galaxy.backup` only if it carries the Ansible marker and targets Galaxy logs, preventing two rules from rotating the same files.

An nginx rule without both markers remains unchanged.

Global changes from older installations are not automatically reverted; use an earlier backup if needed.

## Configure HTTPS with Let's Encrypt

Follow the [Ansible section of the shared HTTPS guide](/mviewer-galaxy/en/guides/commun/https/#ansible-deployment)
for DNS and network prerequisites, `site.yml` settings, deployment commands,
certificate verification and renewal.

<div class="ansible-section-anchor" id="install-geoserver"></div>

## GeoServer: Jetty, binaries and data directory

GeoServer is installed from its binary distribution, which includes the Jetty server. The `geoserver.service` unit runs Java 21 with `start.jar` from `geoserver_install_dir`, under the `geoserver` account, and listens on `127.0.0.1:8080` by default. Nginx exposes the application under `/geoserver/`.

Settings are defined in `ansible/group_vars/all/geoserver.yml`. To customize paths, override them in `site.yml` before deployment; the locations below show the defaults for GeoServer `3.0.2`.

| Location | Purpose | Ansible setting |
|---|---|---|
| `/opt/geoserver/3.0.2/` | GeoServer binary distribution and embedded Jetty; service working directory | `geoserver_install_dir` |
| `/opt/geoserver/3.0.2/start.jar` | Jetty launcher executed by Java through systemd | Under `geoserver_install_dir` |
| `/opt/geoserver/3.0.2/webapps/geoserver/` | GeoServer web application deployed in Jetty | Under `geoserver_install_dir` |
| `/opt/geoserver/3.0.2/webapps/geoserver/WEB-INF/lib/` | Java libraries and extension JARs | `geoserver_extensions_lib_dir` |
| `/srv/data/geoserver/datadir/` | Catalog, workspaces, stores, styles and security configuration | `geoserver_data_dir` |
| `/srv/logs/geoserver/` | Application log `geoserver.log` and Jetty console output `jetty.log` | `geoserver_log_dir` |
| `/var/cache/geoserver/` | Java and Jetty temporary files | `geoserver_work_dir` |
| `/var/cache/geoserver-downloads/` | Cached archives and PostGIS catalog configuration state | `geoserver_download_dir` |
| `/etc/systemd/system/geoserver.service` | Service startup unit, Java options and effective paths | Generated by the `geoserver` role |

The service uses a data directory outside the distribution: `GEOSERVER_DATA_DIR` and the Java option `-DGEOSERVER_DATA_DIR` point to `geoserver_data_dir`. During initialization, the role copies the distribution’s `data_dir/` contents there if the target data directory is empty. Back up the active data directory to preserve the catalog and security settings; it may reference external data, including the PostGIS database, which requires a separate backup.

After installation, check the effective paths and local response on the target:

```bash
sudo systemctl cat geoserver
sudo systemctl status geoserver --no-pager
curl -I http://127.0.0.1:8080/geoserver/
```

To add extensions, follow [GeoServer extension management](/mviewer-galaxy/en/guides/ansible/environnement/#add-or-update-geoserver-extensions).

## Access the applications

The home page and catalogue are optional and disabled by default. Their table
entries require `galaxy_home_enabled: true` in `site.yml`. Without the portal,
`/` redirects to `/mviewer/`, which is also the OIDC post-logout destination.

Examples use `maps.example.org` as the public domain and `server.example.org` as the SSH target.
Ports shown below are the defaults.

| Service | URL or connection | Access port | Destination on the server |
|---|---|---|---|
| Home page | `http://maps.example.org/` or `/accueil/` | `80` | nginx, static files |
| Catalogue | `http://maps.example.org/catalogue/` | `80` | nginx, static files |
| Mviewer | `http://maps.example.org/mviewer/` | `80` | nginx, static files |
| Studio | `http://maps.example.org/mviewerstudio/` | `80` | Gunicorn on `127.0.0.1:5007` |
| GeoServer | `http://maps.example.org/geoserver/` | `80` | Jetty on `127.0.0.1:8080` |
| PostgreSQL | `postgresql://usersig@server.example.org:5432/donneessig` | `5432`, if the client is allowed | Direct SQL connection, controlled by `pg_hba.conf` and the firewall |
| SSH / Ansible | `ssh://deploy@server.example.org:22` | `22`, depending on inventory settings | Existing SSH service on the target |

Web applications share the nginx port, `nginx_http_port`. The proxy uses `mviewerstudio_port` and
`geoserver_port` internally. Browsers use the public URLs from the table. `postgres_port` selects
the PostgreSQL port used by the roles, and `ansible_port` sets the SSH port in the inventory.

With HTTPS, the public port is `443` on local nginx when TLS management is enabled, or on the external TLS terminator. Nginx retains the configured HTTP port for requests or redirection. Set `galaxy_public_scheme: https` and adapt URLs, ports, prefixes and credentials to `site.yml`, the inventory and `secrets.vault.yml`.

GeoServer runs on Java 21 and Jetty, listening locally on `127.0.0.1:8080`. The role creates
**`donnessig`** as the default workspace and configures the **`postgis`** store to connect to
**`donneessig`** using **`usersig`** and the password from `secrets.vault.yml`. The connection is
checked without automatically publishing layers.

A fresh GeoServer distribution initially uses `admin` / `geoserver`. Replace these credentials
before publication, automatically with `geoserver_manage_admin: true` or manually in GeoServer.
Provide its current value through `geoserver_admin_password` in the Vault file for subsequent
deployments. Administrator creation/password changes and old account removal are automated only when
`geoserver_manage_admin: true`.

When enabled, the home page and catalogue are deployed from the local `home/`, `header/` and `catalogue/` directories. See [home-page customization and redeployment](/mviewer-galaxy/en/guides/ansible/environnement/#home-page-header-and-catalogue). For OIDC, also allow the public `/accueil/` URL as a post-logout redirect.

<div class="ansible-section-anchor" id="install-cors"></div>

## CORS: access GeoServer from another origin

When maps and GeoServer use different origins, follow the shared
[CORS and GeoServer access guide](/mviewer-galaxy/en/guides/commun/cors/). It covers
GeoServer settings, service restarts and browser checks. The Ansible playbook
does not configure CORS automatically.

<div class="ansible-section-anchor" id="install-operations"></div>

## Data, logs and services

These useful directories match the default installation.

| Server directory | Contents and purpose |
|---|---|
| `/var/www/mviewergalaxy/home/` | Static home page |
| `/var/www/mviewergalaxy/header/` | Shared header and theme |
| `/var/www/mviewergalaxy/catalogue/` | Map catalogue |
| `/var/www/mviewergalaxy/mviewer/` | Mviewer sources and `apps`, `store`, `public` links |
| `/srv/apps/mviewerstudio/` | Studio sources and `.venv/` virtual environment |
| `/opt/geoserver/3.0.2/` | GeoServer and Jetty distribution; path follows `geoserver_version` |
| `/srv/data/mviewer/apps/` | Mviewer maps |
| `/srv/data/mviewer/store/` | Maps generated by Studio |
| `/srv/data/mviewer/public/` | Maps published from `store` |
| `/srv/data/geoserver/datadir/` | GeoServer catalog, data and security |
| `/var/lib/postgresql/<version>/<cluster>/` | PostgreSQL cluster data; check the actual path with `pg_lsclusters` |
| `/var/www/mviewergalaxy/public/` | Generated `config.json` front-end configuration |
| `/var/lib/mviewer-galaxy/sessions/` | Private Studio sessions |
| `/srv/logs/nginx/` | HTTP access and proxy error logs |
| `/srv/logs/mviewerstudio/` | Gunicorn logs and application output |
| `/srv/logs/geoserver/` | GeoServer logs and Jetty console output |
| `/srv/logs/postgresql/` | PostgreSQL cluster logs |
| `/var/cache/geoserver/` | Java and Jetty temporary files |
| `/var/cache/geoserver-downloads/` | GeoServer archive and store configuration fingerprint |
| `/etc/nginx/` | nginx configuration; site in `sites-available/mviewergalaxy` |
| `/etc/mviewerstudio/` | Studio variables and secrets in `environment`, root access |
| `/etc/postgresql/<version>/<cluster>/` | Cluster configuration, including `postgresql.conf` and `pg_hba.conf` |
| `/etc/systemd/system/` | `mviewerstudio.service` and `geoserver.service` units |
| `/etc/logrotate.d/` | Application log rotation rules |

Mviewer's `apps`, `store` and `public` directories are symbolic links to their destinations under
`/srv/data/mviewer/`. The `geoserver` and `postgres` accounts run their respective services.

Log rotation runs daily and keeps 14 archives by default.

On the target:

```bash
sudo systemctl status nginx mviewerstudio geoserver postgresql logrotate.timer
sudo nginx -t
sudo logrotate --debug /etc/logrotate.conf
sudo tail -n 100 /srv/logs/geoserver/jetty.log
psql -h 127.0.0.1 -U usersig -d donneessig -W --command='SELECT PostGIS_Full_Version();'
```

| Element | Explanation |
|---|---|
| `/srv/logs/geoserver/jetty.log` | GeoServer console log for diagnosing Java and Jetty. |
| `-h 127.0.0.1` | Uses a local TCP connection governed by `host` rules in `pg_hba.conf`. |
| `-U usersig` | Connects using the SQL account configured in `postgres_username`. |
| `-d donneessig` | Selects the database configured in `postgres_database`. |
| `SELECT PostGIS_Full_Version();` | Returns PostGIS and library versions in the selected database. |

Adapt the credentials if you customized `secrets.vault.yml`.

Back up data and secrets before updates. Existing installation directories are not moved
automatically: migrate their contents before changing destinations.

<div class="ansible-section-anchor" id="install-updates"></div>

## Updates

Updates have dedicated guides:

- [Update Mviewer](/mviewer-galaxy/en/guides/ansible/mettre-a-jour-mviewer/)
- [Update mviewerstudio](/mviewer-galaxy/en/guides/ansible/mettre-a-jour-mviewerstudio/)

## Uninstall Galaxy

From `ansible/`, use the same inventory and `site.yml` as for installation.
Preview changes before applying them:

```bash
ansible-playbook playbooks/uninstall.yml -i inventories/dev/hosts.ini \
  -e @site.yml --ask-become-pass --check --diff
```

Remove `--check --diff` to apply. All removal options below default to `false`.
The playbook removes Studio and GeoServer services and sources, the Galaxy nginx
site and the web root `galaxy_install_dir`, including any backups inside that
root. Links to external data are removed without deleting their targets. Other
nginx sites remain configured.

| Option | Additional removal when `true` |
|---|---|
| `delete_data` | Studio internal data, `store`, `public` and GeoServer data. |
| `delete_mviwer_apps` | The `mviewer_apps_dir` directory. |
| `delete_service_user` | Galaxy service accounts and groups; their files are not removed by this option. |
| `full` | All preceding removals, plus the Galaxy SQL database and account, logs, known backups and the GeoServer download cache. |

`full: true` overrides individual options set to `false`. To explicitly preserve
data, accounts, logs and SQL resources, pass all four options as `false`.
`delete_mviewer_apps` is accepted as an alias. The legacy
`galaxy_uninstall_remove_data: true` removes data and map applications without
removing SQL resources or service accounts.

For full removal after backing up data:

```bash
ansible-playbook playbooks/uninstall.yml -i inventories/dev/hosts.ini \
  -e @site.yml -e @secrets.vault.yml -e '{"full": true}' \
  --ask-vault-pass --ask-become-pass
```

Load Vault when it supplies the installed database/user names or SSH/sudo
credentials. SQL removal uses local PostgreSQL administration and does not need
the SQL password. The PostgreSQL server, packages and unrelated databases remain.
A privileged SQL account or one used outside the Galaxy database blocks SQL
removal. Connections to the removed database are terminated.

If PostgreSQL logs point into Galaxy directories, the playbook redirects them to
`/var/log/postgresql/` and restarts the cluster before removing Galaxy logs. This
briefly interrupts the cluster's other connections. Full removal also deletes
known Mviewer, nginx and `mviewerstudio.sauvegarde-*` backups. External backups,
other GeoServer versions, certificates, packages and firewall rules remain.
Deleting service accounts while retaining their files leaves their former
UID/GID ownership on disk.
