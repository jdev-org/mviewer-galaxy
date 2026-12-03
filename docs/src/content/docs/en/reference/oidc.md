---
title: "OpenID Connect (OIDC)"
description: "Understand OIDC and the authentication settings used by Mviewer Galaxy."
sidebar:
  order: 2
---

OpenID Connect (OIDC) lets an application delegate user sign-in to an identity
provider such as Keycloak. In Mviewer Galaxy, Studio uses Authlib for this
connection, while GeoServer uses its own client and the `sec-oidc` connector.
Both applications can use the same realm, with separate clients and secrets.

For complete `site.yml`, Vault and Docker examples for each mode,
see [Studio authentication](/mviewer-galaxy/en/guides/commun/authentification-studio/).

## Key terms

| Term | Role in sign-in |
|---|---|
| Identity provider | Server that authenticates the user; Keycloak fills this role in the repository examples. |
| Realm | Keycloak space containing users, clients and sign-in rules; the local realm is `mviewer`. |
| Issuer | Identifier of the provider for that realm, expressed as a URL, such as `https://sso.example.org/realms/mviewer`. |
| Client | Application registered in Keycloak with a `client_id`; the supplied clients are `mviewerstudio` and `geoserver`. |
| Client secret | Secret used by the application to authenticate with the provider; it is separate from the user's password. |
| OIDC discovery | The realm's `/.well-known/openid-configuration` document, which advertises sign-in, token and public key endpoints, among other settings. |
| Callback URL | Application address to which the browser returns after sign-in; it must be allowed in the Keycloak client. |
| Scope | Set of information requested during sign-in, such as `openid`, `profile` or `email`. |
| Claim | Information about the user, such as their email address, groups or organization. |

## How sign-in works

The Authorization Code flow, called Standard Flow in Keycloak, involves several
exchanges:

1. The application redirects the browser to Keycloak to sign the user in.
2. After sign-in, Keycloak sends the browser back to the allowed callback with a temporary code.
3. The application exchanges this code with Keycloak for the tokens used by the connection.

Both the browser and the application must be able to reach their respective
endpoints. With Docker, the internal name `keycloak:8080` can serve exchanges
between services, while the browser uses the public address. The guides distinguish
these URLs for each application. See the [Keycloak OIDC documentation](https://www.keycloak.org/securing-apps/oidc-layers)
for the endpoints and flow.

## Find Studio settings

With Docker, settings are in `docker/.envs-mviewerstudio`. With Ansible, public
settings belong in `site.yml` and secrets in `secrets.vault.yml`;
`mviewerstudio_auth_mode: authlib` enables OIDC. The default Ansible mode,
`public`, allows access to Studio without authentication.

| Setting | Docker | Ansible |
|---|---|---|
| Issuer | `MVIEWERSTUDIO_AUTHLIB_ISSUER` | `mviewerstudio_oidc_issuer` |
| Discovery | `MVIEWERSTUDIO_AUTHLIB_METADATA_URL` | `mviewerstudio_oidc_metadata_url` |
| Client | `MVIEWERSTUDIO_AUTHLIB_CLIENT_ID` | `mviewerstudio_oidc_client_id` |
| Client secret | `MVIEWERSTUDIO_AUTHLIB_CLIENT_SECRET` | `mviewerstudio_oidc_client_secret` in the Vault |
| Scopes | `MVIEWERSTUDIO_AUTHLIB_SCOPE` | `mviewerstudio_oidc_scope` |
| Allowed groups | `MVIEWERSTUDIO_AUTHLIB_ALLOWED_GROUPS` | `mviewerstudio_oidc_allowed_groups` |
| Claims mapping | `MVIEWERSTUDIO_AUTHLIB_CLAIMS_MAPPING` | `mviewerstudio_oidc_claims_mapping` |
| Studio session key | `SECRET_KEY` | `mviewerstudio_secret_key` in the Vault |

The session key belongs to Studio and is separate from the OIDC client secret.
Successful sign-in alone does not grant access: received claims must also match
the allowed groups and the format expected by the application. The realm in
`resources/keycloak/mviewer-realm.json` provides example mappers.

## Studio organization

Studio uses an organization name as a string to organize saved maps. The supplied
realm exposes this application value in `studio_organization`, using Keycloak's
standard **User Attribute** mapper:

| Mapper option | Value |
|---|---|
| User Attribute | `organizations` |
| Token Claim Name | `studio_organization` |
| Claim JSON Type | `String` |
| Multivalued | Disabled |
| Add to ID token / access token / userinfo | Enabled |

The mapper uses the first value of the user's `organizations` attribute. This
contract defines Studio's map organization; it does not replace Keycloak's native
`organization` object, which continues to describe memberships through its scope.

The supplied configuration maps this claim to Studio's internal field:

```dotenv
MVIEWERSTUDIO_AUTHLIB_CLAIMS_MAPPING='{"organization":"studio_organization"}'
```

With Ansible, the corresponding value in `site.yml` is:

```yaml
mviewerstudio_oidc_claims_mapping:
  organization: studio_organization
```

For an existing provider, create this mapper or adapt the path to the text claim
it actually emits. If the provider emits a list, `organization[0]` can select its
first item; that path does not work with Keycloak's native object. Without a
value, Studio falls back to `DEFAULT_ORG` (`public` in the supplied configuration).
Set user attributes before opening access to users.

## Configure the applications

To apply these settings, follow the guide for your deployment:

- **Studio with Docker**: [local Keycloak](/mviewer-galaxy/en/guides/authentification/keycloak/local/) or [remote Keycloak](/mviewer-galaxy/en/guides/authentification/keycloak/distant/).
- **Studio with Ansible**: [GeoServer and Studio settings](/mviewer-galaxy/en/guides/ansible/environnement/#geoserver-and-studio) and [Vault preparation](/mviewer-galaxy/en/guides/installation-ansible/#install-secrets).
- **GeoServer with Docker**: [Keycloak and OIDC](/mviewer-galaxy/en/guides/geoserver-docker/#default-keycloak-and-oidc-configuration), with its own client, roles and callbacks.
- **Public URLs and sessions**: [Reverse proxy and HTTPS](/mviewer-galaxy/en/guides/commun/https/) and [Cookies and privacy](/mviewer-galaxy/en/reference/cookies/).
