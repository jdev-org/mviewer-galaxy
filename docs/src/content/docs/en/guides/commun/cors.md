---
title: "CORS and GeoServer access"
description: "Allow maps to query GeoServer from another origin with Docker or Ansible."
sidebar:
  order: 2
---

CORS rules depend on the URLs used by the browser, regardless of how you deploy
the services. This page explains when to configure them in GeoServer and how to
check its responses.

## Understand origins

An origin consists of the protocol, hostname and port. In the default deployment, Mviewer and
GeoServer share the same nginx endpoint: a map served from `https://maps.example.org/mviewer/` can
query `/geoserver/` on that same origin without additional CORS configuration.

| Client application | Requested service | Configure CORS for JavaScript requests |
|---|---|---|
| `https://maps.example.org/mviewer/` | `https://maps.example.org/geoserver/` | No, same origin |
| `https://gis.example.org/` | `https://maps.example.org/geoserver/` | Yes, different hostname |
| `http://localhost:4321/` | `http://localhost:8080/geoserver/` | Yes, different port |

Use GeoServer's public URL in maps rather than its internal address, `127.0.0.1:8080`. For a service
hosted elsewhere, that remote service must allow the map's origin.

### Configure GeoServer

For both Docker and Ansible, configure CORS in GeoServer when maps come from another
origin; the Ansible playbook does not do this automatically. In the administration
interface of GeoServer **3.0.2**, the default version, open **Security > CORS**,
enable CORS and configure the required options:

| Option | Purpose | Example for an allowed client |
|---|---|---|
| Allowed Origin Patterns | Client application origins allowed to read responses | `https://gis.example.org`, without a path |
| Allowed Methods | HTTP methods allowed for requests | `GET, HEAD, OPTIONS`; add `POST` if needed |
| Allowed Headers | Headers the browser is allowed to send | `Accept, Content-Type`; add `Authorization` if used |
| Supports Credentials | Allows the browser to send cookies or credentials | Disabled for public data accessed without credentials |
| Max Age | How long to cache a preflight result | `600` seconds |

Save the CORS settings in GeoServer. Restart GeoServer, as described in the [GeoServer
documentation](https://docs.geoserver.org/stable/en/user/production/container/#enable-cors):

```bash
sudo systemctl restart geoserver
```

This command applies to an Ansible deployment. With Docker, restart GeoServer
from the repository root:

```bash
docker compose --env-file docker/.env.docker -f docker/docker-compose.yml restart geoserver
```

For requests sending cookies or credentials, enable the corresponding support and allow explicit
origins: `Access-Control-Allow-Origin: *` is incompatible with credentialed requests. See [MDN's
explanation](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CORS/Errors/CORSNotSupportingCredentials).

The current nginx template proxies GeoServer responses without adding CORS headers. Keep this
configuration in GeoServer: adding the same headers in nginx can produce duplicate values that
browsers reject. See [CORS
errors](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CORS/Errors).

The **Security > CORS** menu applies to the 3.0.2 distribution. The upstream
container documentation may still describe **Server > Global Settings**; use the
menu for your installed version, with the same settings and restart requirement.

### Check the response and preflight

Test with the client application's actual origin:

```bash
curl -sS -D - -o /dev/null \
  -H 'Origin: https://gis.example.org' \
  'https://maps.example.org/geoserver/donnessig/wms?service=WMS&request=GetCapabilities'
```

| Element | Explanation |
|---|---|
| `-H 'Origin: …'` | Simulates the client application origin; substitute its actual protocol, host and port. |
| `/geoserver/donnessig/wms` | WMS service in the `donnessig` workspace through the public server URL. |
| `service=WMS` | Selects the WMS map service protocol. |
| `request=GetCapabilities` | Requests service capabilities and metadata. |

The response must allow `https://gis.example.org` through the `Access-Control-Allow-Origin` header.
Also check an `OPTIONS` preflight for a client sending a `Content-Type` header:

```bash
curl -i -X OPTIONS \
  -H 'Origin: https://gis.example.org' \
  -H 'Access-Control-Request-Method: GET' \
  -H 'Access-Control-Request-Headers: content-type' \
  'https://maps.example.org/geoserver/donnessig/wms'
```

| Element | Explanation |
|---|---|
| `-X OPTIONS` | Sends a preflight request to check CORS permissions. |
| `Origin` | Actual client application origin to allow. |
| `Access-Control-Request-Method: GET` | Indicates that the actual request will use `GET`. |
| `Access-Control-Request-Headers: content-type` | Indicates that the client wants to send a `Content-Type` header. |

Check `Access-Control-Allow-Origin`, `Access-Control-Allow-Methods` and
`Access-Control-Allow-Headers`. Test in the browser. `curl` does not enforce browser CORS
restrictions. HTTP 200 alone is insufficient.

Public WMS/WFS reads do not require allowing administrative `PUT` or `DELETE` methods. Layer and
database access permissions remain separate from CORS.
