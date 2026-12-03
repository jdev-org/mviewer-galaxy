---
title: "GeoNode"
description: "GeoNode integration scope and OIDC settings to prepare."
---

This repository supplies neither a GeoNode deployment nor a reference identity
provider configuration for it. This page outlines integration prerequisites;
it does not describe a connection validated against a particular version.

## Prepare an OIDC connection

Studio can use an OIDC provider through Authlib. Before connecting it to a
GeoNode installation, identify which component actually provides identity and
record these settings from its configuration:

- the issuer and OIDC discovery URL;
- the confidential client, its secret and the Authorization Code flow;
- Studio's public callback, `/mviewerstudio/auth/callback` with the default prefix;
- role and organization claims, adapting mapping to their format.

Do not derive GeoNode endpoints from Keycloak paths. The shared
[OIDC reference](/mviewer-galaxy/en/reference/oidc/) maps Docker and Ansible
settings. Keycloak examples illustrate an OIDC client, without guaranteeing
compatibility with particular GeoNode versions.

## Limits of the supplied configuration

Installation, discovery URLs, mappers and logout rules depend on the provider
used by the GeoNode installation. Define them for that installation before
publishing the service. This repository provides no GeoNode Docker profile
or Ansible role.
