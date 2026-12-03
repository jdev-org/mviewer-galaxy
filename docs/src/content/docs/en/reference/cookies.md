---
title: "Cookies and privacy"
description: "Reference information about sessions and cookies in the stack."
sidebar:
  order: 3
---

## Identify session cookies

When OIDC authentication is used, Studio and Keycloak may set technical cookies
to maintain the session. Start by identifying them before preparing information
for users.

| Component | Cookie purpose |
|---|---|
| Studio with Authlib | Maintain the application session. |
| Keycloak | Maintain the session with the identity provider. |

## Record the deployment's cookie inventory

The default Flask session cookie name is `session`. Studio uses server-side
sessions (`SESSION_TYPE=filesystem`) with `SESSION_PERMANENT=False`: the cookie
contains a signed session identifier, while tokens and claims stay on the server.
Studio does not configure a persistent browser lifetime for this session cookie.

| Component | Names to look for | Lifetime and attributes to record |
|---|---|---|
| Studio | `session`, unless Flask is customized | Session cookie; record `Domain`, `Path`, `Secure`, `HttpOnly` and `SameSite` on the public site. |
| Keycloak | Typically `AUTH_SESSION_ID`, `KEYCLOAK_IDENTITY`, `KEYCLOAK_SESSION` and, depending on the flow, `KC_RESTART` | Depend on the version, flow and realm SSO settings; record `Expires` / `Max-Age` and browser attributes. |

Keycloak names are pointers, not a guaranteed list for every flow. To complete
the inventory, open a private browser window and inspect **Storage / Application
→ Cookies** before sign-in, after sign-in and after logout. Document the actual
cookies by domain and path, along with realm SSO lifetimes. Do not publish cookie
values or session identifiers.

TLS termination alone does not prove that `Secure` is set: inspect public
responses. This page describes the supplied settings and inventory method; it
does not claim to measure a particular deployment.

## Prepare information for users

Cookies strictly necessary for authentication and session continuity are generally
exempt from consent requirements when they are essential to the service explicitly
requested by the user. Information requirements still apply: describe them in the
privacy policy or cookie policy.

With only this installation’s OIDC authentication, a cookie banner is therefore
not automatically needed solely for technical session cookies. Their presence
must still be documented in the GDPR privacy information.

## Review cookies when adding a service

If the site also uses analytics, non-essential personalization, advertising or
third-party trackers, reassess the need for consent and a cookie banner. This
includes adding Matomo, third-party scripts, social widgets, embedded videos,
tracking pixels or marketing tools. Some analytics cookies may be exempt, but
only under the conditions set by the French data protection authority, the CNIL.

This page provides technical and documentation context. If the site serves external
users or a local authority, have the DPO or legal adviser validate the cookie
policy and chosen legal basis.

## Consult the official references

To examine the applicable conditions, consult these sources:

- [CNIL: cookies and trackers, what does the law say? (French)](https://www.cnil.fr/fr/cookies-et-autres-traceurs/que-dit-la-loi)
- [CNIL: analytics tools and cookies (French)](https://www.cnil.fr/fr/cookies-solutions-pour-les-outils-de-mesure-daudience)
- [CNIL: websites, cookies and other trackers (French)](https://www.cnil.fr/fr/cookies-et-autres-traceurs)
- [ePrivacy Directive 2002/58/EC, Article 5(3)](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32002L0058)
