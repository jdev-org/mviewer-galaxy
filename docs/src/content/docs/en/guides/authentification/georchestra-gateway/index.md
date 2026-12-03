---
title: "geOrchestra Gateway"
description: "Identity header contract and limits of geOrchestra Gateway integration."
---

Studio includes a proxy authentication mode that reads geOrchestra identity
headers. This repository does not deploy geOrchestra Gateway or supply its
routing configuration; this page documents Studio's expected contract.

## Identity forwarded by the Gateway

For Docker Studio behind a Gateway configured to handle sign-in, set:

```dotenv
MVIEWERSTUDIO_AUTH_MODE=proxy
```

| Header | Information forwarded to Studio |
|---|---|
| `sec-username` | User identifier. |
| `sec-firstname` | First name. |
| `sec-lastname` | Last name. |
| `sec-org` | Organization name as text. |
| `sec-roles` | Roles separated by semicolons, commas or spaces. |

The Gateway must authenticate users and replace identity headers received from
the browser. Studio must be reachable only through this trusted proxy because
`proxy` mode relies on forwarded identity. Public URLs, the Studio prefix and
sign-in/logout return URLs must match Gateway routing.

## Ansible deployment scope

The supplied roles accept `mviewerstudio_auth_mode: public` or `authlib`.
They do not configure `proxy` mode or the Gateway. Setting that value in
`site.yml` alone does not integrate geOrchestra. When Studio handles OIDC itself,
use `authlib` and the [OIDC reference](/mviewer-galaxy/en/reference/oidc/).
A complete connection to an existing Gateway still needs adaptation and
validation for that environment.
