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

Ansible can configure HTTPS at the end of `install.yml`, after nginx starts. Enable this optional step by setting `nginx_https_enabled: true` before installation: the deployment then calls `playbooks/configure_https.yml` without a separate command. With `false`, the default, the standalone HTTPS playbook makes no changes. However, a full deployment regenerates the nginx site without TLS when this option is `false`: keep it set to `true` to retain local HTTPS. The playbook can also run on an existing installation.

When HTTPS is enabled, the playbook checks that the Galaxy site exists, then installs `certbot` and `python3-certbot-nginx` through APT if they are missing, retaining existing packages. Point the public DNS name to the server and make ports 80 and 443 reachable before running it. If an AAAA record is published, also check IPv6 access. On the control machine, configure `site.yml`:

```yaml
nginx_https_enabled: true
nginx_https_email: admin@example.org # Replace with your email address.
galaxy_public_scheme: https
nginx_http_port: 80
```

Running with HTTPS enabled accepts the Let's Encrypt terms for the supplied email address. To rerun only this configuration after installation, execute these commands from `ansible/`:

```bash
ansible-playbook playbooks/configure_https.yml -e @site.yml --ask-become-pass --check --diff
ansible-playbook playbooks/configure_https.yml -e @site.yml --ask-become-pass
```

Add `-i` for a custom inventory. These commands do not require application secrets; load Vault if it contains SSH/sudo passwords. The first command previews changes: it plans package installation without installing packages or refreshing the APT cache, and neither issues certificates nor tests renewal.

The playbook creates or reuses the certificate named after `nginx_server_name`; set `nginx_https_certificate_name` if the certificate has another name. It configures nginx on port 443 for IPv4/IPv6 with HTTP-to-HTTPS redirection, then enables `certbot.timer` and a hook that validates and reloads nginx after each renewal. Keep `nginx_https_enabled: true` for subsequent deployments to retain TLS.

Before the first certificate is issued, the nginx role stays on HTTP; the full installation then runs the HTTPS configuration. Runs limited to the `postgres`, `geoserver`, `check` or `nginx` tags do not run this step; it has the `https` tag.

From the control machine:

```bash
curl -4 -IL --max-time 15 https://maps.example.org/mviewerstudio/
# If an AAAA record exists:
curl -6 -IL --max-time 15 https://maps.example.org/mviewerstudio/
```

On the target:

```bash
sudo certbot renew --dry-run
sudo systemctl status certbot.timer
```

With an external TLS terminator, leave `nginx_https_enabled: false` and set `galaxy_public_scheme: https`. See [local TLS settings and disabling TLS](/mviewer-galaxy/en/guides/ansible/environnement/#configure-the-https-certificate) and [HTTPS troubleshooting](/mviewer-galaxy/en/guides/ansible/depannage/#https-unreachable-or-invalid-certificate).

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

### Client addresses and trusted proxies

Since GeoServer 3.0.2, forwarded client addresses are trusted by default only
from a local proxy. The Docker proxy runs in another container: declare it with
`GEOSERVER_TRUSTED_PROXIES` to use the address it forwards to GeoServer. This
setting controls client addresses, not OIDC or TLS.

Find the `proxy` service address with `docker network inspect mviewer-galaxy_default`
and set it in `docker/.env.docker`. For example, if its address is `172.30.0.5`:

```dotenv
GEOSERVER_TRUSTED_PROXIES=172.30.0.5
```

Replace this example with the real address, which can change when recreating the
container. Trust only the proxy address or a dedicated network whose members you
control, never all addresses. Load the supplied Compose override while retaining
the profiles for your deployment:

```bash
cp -n docker/docker-compose.proxy.example.yml docker/docker-compose.proxy.yml
docker compose --env-file docker/.env.docker \
  -f docker/docker-compose.yml -f docker/docker-compose.proxy.yml \
  --profile geoserver --profile postgres up -d
```

This example uses local PostgreSQL; omit `--profile postgres` for an external
database. Keep both `-f` options on subsequent commands. Setting the variable in
`.env.docker` without loading the override does not pass it to GeoServer.

Galaxy templates forward the previous proxy's address to GeoServer, rather than
the full proxy chain. With an additional external proxy, configure nginx's
`real_ip` module in the managed configuration to recover the browser address.
For an external proxy at `192.0.2.10`, for example:

```nginx
set_real_ip_from 192.0.2.10;
real_ip_header X-Forwarded-For;
real_ip_recursive on;
```

Adapt the address and retain this setting in the source configuration so it
survives deployment. In a standard Ansible deployment, nginx and GeoServer run
on the same server and the local proxy is already trusted. See the
[GeoServer migration notes](https://docs.geoserver.org/3.0.x/en/user/installation/upgrade3/).

### nginx example on the same host

Reserve ports 80 and 443 for external nginx by setting `PROXY_HTTP_PORT=8081`
in `docker/.env.docker`, then recreate the `proxy` service. Configure an nginx
HTTP site for the public domain, for example:

```nginx
server {
    listen 80;
    server_name maps.example.org;

    location / {
        proxy_pass http://127.0.0.1:8081;
        proxy_set_header Host $http_host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Port 8081 is an example: choose an unused port, separate from the GeoServer REST
port (`GEOSERVER_HTTP_PORT`, 8080 by default). The Certbot nginx plugin below then
adds the certificate and HTTPS listener to this site.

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
sudo apt install certbot python3-certbot-nginx
```

When nginx already serves the domain, use its plugin:

```bash
sudo certbot --nginx -d maps.example.org
```

Standalone mode is an alternative when port 80 is available. If nginx uses that
port, stop it temporarily before running:

```bash
sudo certbot certonly --standalone -d maps.example.org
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

Certificates obtained in standalone mode also need port 80 to be available during
renewal. Configure stop and restart hooks in the renewal job, for example on a
server where nginx is the only HTTP service:

```bash
sudo certbot renew --pre-hook 'systemctl stop nginx' --post-hook 'systemctl start nginx'
```

With the nginx plugin, leave nginx running. Check scheduling with
`sudo systemctl status certbot.timer` and renewal with `sudo certbot renew --dry-run`.
See the [Certbot documentation](https://eff-certbot.readthedocs.io/en/stable/using.html#renewing-certificates).
