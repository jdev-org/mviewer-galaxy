---
title: "Reverse proxy et HTTPS"
description: "Exposer les applications avec leur nom de domaine public."
sidebar:
  order: 5
---

## Déploiement Ansible

Pour une installation avec systemd, `install.yml` appelle automatiquement
`playbooks/configure_https.yml` en fin de déploiement, après le démarrage de nginx,
si `nginx_https_enabled: true`. Avec `false` (valeur par défaut), aucun changement
HTTPS n'est effectué. Le playbook reste utilisable seul sur une installation existante.

Ansible vérifie la présence de Galaxy et installe Certbot et son plugin nginx
via APT si nécessaire, uniquement lorsque HTTPS est activé. Définir dans `site.yml` :

```yaml
nginx_https_enabled: true
nginx_https_email: admin@example.org # À remplacer.
galaxy_public_scheme: https
```

L'installation complète configure alors HTTPS sans commande supplémentaire.
Pour relancer uniquement HTTPS sur une installation existante, depuis `ansible/` :

```bash
ansible-playbook playbooks/configure_https.yml -e @site.yml --ask-become-pass
```

Le playbook configure le certificat, la redirection HTTP vers HTTPS et le
renouvellement automatique. Conserver l'option à `true` aux déploiements suivants.
Voir [les prérequis et vérifications](/mviewer-galaxy/guides/installation-ansible/#configurer-https-avec-lets-encrypt),
[les variables HTTPS](/mviewer-galaxy/guides/ansible/environnement/#configurer-le-certificat-https)
et [le dépannage](/mviewer-galaxy/guides/ansible/depannage/#https-inaccessible-ou-certificat-invalide).

## Déploiement Docker avec un reverse proxy externe

Si un nginx existant prend en charge TLS, le configurer pour relayer les requêtes
vers le port HTTP du service `proxy`. Transmettre les en-têtes suivants afin que
Studio puisse construire son URL de retour publique :

| En-tête | Valeur à transmettre |
|---|---|
| `Host` | Nom d’hôte public de la requête. |
| `X-Forwarded-For` | Adresse du client, en conservant la chaîne des proxys. |
| `X-Forwarded-Proto` | `https` lorsque le navigateur utilise HTTPS. |

Autoriser ensuite cette même URL de retour dans le client Keycloak.

Le port publié se règle avec `PROXY_HTTP_PORT` ; le Compose le publie sur les
interfaces de l'hôte. Le template nginx résout le nom du Keycloak local à la
réception des requêtes, ce qui permet de démarrer dans les deux modes.

## Certificats TLS

### Si vous n'avez pas encore de certificats

Le plus simple en production est d'utiliser Let's Encrypt avec `certbot` sur le VPS qui héberge déjà nginx.

Pré-requis :

- le nom DNS `maps.example.org` doit pointer vers l'adresse IP du VPS
- les ports `80` et `443` doivent être ouverts
- le nginx déjà déployé doit pouvoir répondre au challenge Let's Encrypt, ou être arrêté temporairement si vous utilisez `certbot --standalone`

Installation typique sur Debian/Ubuntu :

```bash
sudo apt update
sudo apt install certbot
```

Émission d'un certificat standalone :

```bash
sudo certbot certonly --standalone -d maps.example.org
```

Alternative si le nginx déjà déployé est déjà configuré sur le domaine :

```bash
sudo certbot --nginx -d maps.example.org
```

Une fois le certificat émis, utiliser les fichiers suivants dans nginx :

| Fichier | Contenu |
|---|---|
| `/etc/letsencrypt/live/maps.example.org/fullchain.pem` | Certificat et chaîne de certification. |
| `/etc/letsencrypt/live/maps.example.org/privkey.pem` | Clé privée du certificat. |

Ces certificats restent utilisés par le nginx déjà déployé sur le serveur, pas par la stack Docker applicative.

### Renouvellement

Let's Encrypt délivre des certificats à durée limitée. Le renouvellement se fait généralement avec :

```bash
sudo certbot renew
```

Après le renouvellement, recharger le nginx déjà déployé pour qu’il utilise les
certificats actualisés.
