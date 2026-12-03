---
title: "Reverse proxy and HTTPS"
description: "Expose the applications using their public domain name."
sidebar:
  order: 1
---

To publish the applications over HTTPS, choose the setup that matches your
installation: Ansible can manage the certificate on the server, while Docker
uses an external reverse proxy. In either case, public URLs must match the URLs
used for OIDC callbacks.

## Ansible deployment

For a systemd installation, `install.yml` runs `playbooks/configure_https.yml`
after nginx starts when `nginx_https_enabled: true`. With `false`, the default,
it leaves HTTPS unchanged. The playbook can also run on an existing installation.

Point the public DNS name to the server and make ports 80 and 443 reachable,
including over IPv6 if you publish an AAAA record. Set these values in `site.yml`:

```yaml
nginx_https_enabled: true
nginx_https_email: admin@example.org # Replace with your email address.
galaxy_public_scheme: https
nginx_http_port: 80
```

The full installation then configures HTTPS without a separate command. To run
only the HTTPS configuration on an existing installation, from `ansible/`:

```bash
ansible-playbook playbooks/configure_https.yml -e @site.yml --ask-become-pass --check --diff
ansible-playbook playbooks/configure_https.yml -e @site.yml --ask-become-pass
```

The playbook checks that Galaxy is installed and installs Certbot and its nginx
plugin through APT if needed. It configures the certificate, HTTP-to-HTTPS
redirection and automatic renewal. Keep `nginx_https_enabled: true` for later
deployments. With an external TLS terminator, leave it set to `false` and use
`galaxy_public_scheme: https`.

See the [HTTPS settings](/mviewer-galaxy/en/guides/ansible/environnement/)
and [troubleshooting guide](/mviewer-galaxy/en/guides/ansible/depannage/).

## Docker deployment with an external reverse proxy

If an existing nginx server handles TLS, configure it to forward requests to the
`proxy` service’s HTTP port. Forward these headers so Studio can build its public
callback URL:

| Header | Value to forward |
|---|---|
| `Host` | Public hostname from the request. |
| `X-Forwarded-For` | Client address, preserving the proxy chain. |
| `X-Forwarded-Proto` | `https` when the browser uses HTTPS. |

Then allow the same callback URL in the Keycloak client.

Set the published port using `PROXY_HTTP_PORT`; Compose publishes it on the host interfaces. The nginx template resolves the local Keycloak hostname when receiving requests, allowing startup in either mode.

## TLS certificates for the external reverse proxy

### If you do not have certificates yet

A straightforward production setup is to use Let's Encrypt with `certbot` on the VPS that already hosts nginx.

Prerequisites:

- The DNS name `maps.example.org` must point to the VPS IP address.
- Ports `80` and `443` must be open.
- The deployed nginx must be able to answer the Let's Encrypt challenge, or be stopped temporarily when using `certbot --standalone`.

Typical installation on Debian/Ubuntu:

```bash
sudo apt update
sudo apt install certbot
```

Issue a certificate in standalone mode:

```bash
sudo certbot certonly --standalone -d maps.example.org
```

Alternatively, if the deployed nginx is already configured for the domain:

```bash
sudo certbot --nginx -d maps.example.org
```

Once the certificate has been issued, use these files in nginx:

| File | Contents |
|---|---|
| `/etc/letsencrypt/live/maps.example.org/fullchain.pem` | Certificate and certificate chain. |
| `/etc/letsencrypt/live/maps.example.org/privkey.pem` | Certificate private key. |

These certificates are used by the nginx server already deployed on the host.

### Renewal

Let's Encrypt certificates have a limited lifetime. They are generally renewed with:

```bash
sudo certbot renew
```

After renewal, reload the deployed nginx server so it reads the updated certificates.
