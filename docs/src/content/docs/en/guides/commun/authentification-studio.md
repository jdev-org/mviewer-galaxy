---
title: "Studio authentication"
description: "Choose and configure Studio public, OIDC or proxy authentication with Ansible or Docker."
sidebar:
  order: 0
---

Studio can allow access without sign-in, handle OIDC itself through Authlib, or
receive identity from a proxy. Choose the mode according to which component
handles authentication; the supplied Ansible roles configure only the first two.

## mviewerstudio public

To open mviewerstudio without authentication, explicitly select `public` mode:
`mviewerstudio_auth_mode: public` with Ansible, or
`MVIEWERSTUDIO_AUTH_MODE=public` with Docker. The examples below explain
[public access with Ansible](#public-access) and
[public access with Docker](#public-access-1), including how to apply changes.
Keep a random session key even in this mode.

:::caution[Access without authentication is strongly discouraged]
Exposing mviewerstudio on the Internet without authentication is **strongly
discouraged**, especially in production. Anyone who can reach Studio can access
its features without sign-in or OIDC group filtering. Public mode applies to the
map authoring tool, not just viewing published maps. The default `public`
organization does not provide access control.

Reserve this mode for testing in an isolated environment with restricted network
access. For an exposed service, use OIDC authentication with Authlib or an
authentication proxy. HTTPS encrypts traffic but does not replace authentication.
:::

## Choose the mode

| Mode | Behavior | Ansible | Docker |
|---|---|---|---|
| `public` | Access without sign-in; maps use the default organization. | Default deployment mode. | Explicitly set `MVIEWERSTUDIO_AUTH_MODE=public`. |
| `authlib` | Studio redirects to the OIDC provider, handles the callback and manages its session. | Set `mviewerstudio_auth_mode: authlib`. | Mode in the supplied `.envs-mviewerstudio` file. |
| `proxy` | A proxy authenticates users and forwards identity headers. | Not supported by the supplied roles. | Available with a separately configured Gateway or authentication proxy. |

The Studio mode is independent of Docker profiles: `studio` starts the
application and `keycloak` adds the local development provider. Enabling
`keycloak` does not automatically select Studio's authentication mode.

## Ansible configuration

From `ansible/`, keep public settings in `site.yml` and secrets in
`secrets.vault.yml`. A random `mviewerstudio_secret_key` of at least 32 characters
is required in both supported modes. Follow the [Vault guide](/mviewer-galaxy/en/guides/installation-ansible/#install-secrets)
to prepare and encrypt the file.

### Public access

In `site.yml`:

```yaml
mviewerstudio_auth_mode: public
mviewerstudio_default_org: public
```

Studio does not receive `mviewerstudio_oidc_*` settings in this mode. There is no
user sign-in or OIDC group filtering. Here, `public` is the map organization name,
controlled by `mviewerstudio_default_org`.

### OIDC sign-in with Authlib

Prepare a confidential Authorization Code client in the provider, then configure
`site.yml`. For example, with an existing Keycloak server:

```yaml
nginx_server_name: maps.example.org
galaxy_public_scheme: https
mviewerstudio_url_prefix: mviewerstudio
mviewerstudio_auth_mode: authlib
mviewerstudio_oidc_issuer: https://sso.example.org/realms/mviewer
mviewerstudio_oidc_metadata_url: https://sso.example.org/realms/mviewer/.well-known/openid-configuration
mviewerstudio_oidc_client_id: mviewerstudio
mviewerstudio_oidc_scope: openid profile email
mviewerstudio_oidc_allowed_groups: MVIEWER_ACCESS
mviewerstudio_oidc_claims_mapping:
  organization: studio_organization
```

Complete the existing Vault with two separate secrets, retaining its other
settings. If encrypted, open it with `ansible-vault edit secrets.vault.yml`.
Fill in this structure:

```yaml
mviewerstudio_secret_key: "" # Random key of at least 32 characters.
mviewerstudio_oidc_client_secret: "" # Secret of the client registered in the provider.
```

Do not leave these values empty. A full deployment also needs the PostgreSQL and GeoServer
credentials described in the installation guide. Ansible configures Studio but
does not install the OIDC provider.

| Provider setting | Value for this example |
|---|---|
| Client | `mviewerstudio`, with client authentication and the secret stored in Vault. |
| Allowed callback | `https://maps.example.org/mviewerstudio/auth/callback` |
| Post-logout return | `https://maps.example.org/mviewer/`, or `/accueil/` on the same domain when `galaxy_home_enabled: true`. |
| Roles or groups | The token must contain a role or group matching `MVIEWER_ACCESS`. |
| Studio organization | A text `studio_organization` claim, or another claim with an appropriate mapping. |

`openid profile email` is the basic OIDC scope example. With Keycloak, add
`organization` only when the client also needs native organization memberships:
the scope must be assigned to the client and the user must belong to an
organization. The application mapper's `studio_organization` text claim is
independent of this scope. See the [OIDC reference](/mviewer-galaxy/en/reference/oidc/#studio-organization).

`galaxy_public_scheme: https` sets public URLs but does not enable TLS by itself.
Configure the local certificate or external proxy using the
[HTTPS guide](/mviewer-galaxy/en/guides/commun/https/).

### Apply a mode change

From `ansible/`, reuse the installation inventory and configuration files:

```bash
ansible-playbook playbooks/install.yml -i inventories/dev/hosts.ini \
  -e @site.yml -e @secrets.vault.yml --ask-vault-pass --ask-become-pass
```

The role regenerates `/etc/mviewerstudio/environment` and restarts Studio when
that environment changes. Start a new sign-in flow to inspect new claims:
previously issued tokens do not change when a mapper or scope is updated.

## Docker configuration

Set the mode and variables in `docker/.envs-mviewerstudio`. The supplied file
contains development examples; do not commit real secrets. Keep a random
`SECRET_KEY` specific to Studio.

### Public access

```dotenv
MVIEWERSTUDIO_AUTH_MODE=public
DEFAULT_ORG=public
SECRET_KEY=replace-with-a-long-random-session-key
```

Existing Authlib settings are not used when `public` mode is explicit.

### OIDC sign-in with Authlib

For an existing provider reachable from both the browser and the container:

```dotenv
MVIEWERSTUDIO_AUTH_MODE=authlib
MVIEWERSTUDIO_AUTHLIB_ISSUER=https://sso.example.org/realms/mviewer
MVIEWERSTUDIO_AUTHLIB_METADATA_URL=https://sso.example.org/realms/mviewer/.well-known/openid-configuration
MVIEWERSTUDIO_AUTHLIB_CLIENT_ID=mviewerstudio
MVIEWERSTUDIO_AUTHLIB_CLIENT_SECRET=replace-with-the-client-secret
MVIEWERSTUDIO_AUTHLIB_SCOPE=openid profile email
MVIEWERSTUDIO_AUTHLIB_ALLOWED_GROUPS=MVIEWER_ACCESS
MVIEWERSTUDIO_AUTHLIB_CLAIMS_MAPPING='{"organization":"studio_organization"}'
SECRET_KEY=replace-with-a-long-random-session-key
```

Prepare callbacks and claims as in the Ansible example. For the repository's
local server and internal URLs, follow the [local Keycloak guide](/mviewer-galaxy/en/guides/authentification/keycloak/local/).

After changing the mode or variables, recreate Studio from the repository root:

```bash
docker compose --env-file docker/.env.docker -f docker/docker-compose.yml \
  --profile studio up -d --build
```

Add `--profile keycloak` for the local provider and retain other profiles needed
by the deployment. A plain `restart` does not reload container environment values.

### Identity supplied by a proxy

Set `MVIEWERSTUDIO_AUTH_MODE=proxy` only behind a proxy that authenticates users
and replaces identity headers. Studio must be reachable through that trusted
proxy. The header contract is described in the
[geOrchestra Gateway page](/mviewer-galaxy/en/guides/authentification/georchestra-gateway/).
Authlib settings do not handle sign-in in this mode.
