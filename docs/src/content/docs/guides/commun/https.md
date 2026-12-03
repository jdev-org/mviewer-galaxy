---
title: "Reverse proxy et HTTPS"
description: "Exposer les applications avec leur nom de domaine public."
sidebar:
  order: 1
---

Pour publier les applications en HTTPS, choisir la configuration adaptée à
l’installation : Ansible peut gérer le certificat sur le serveur, tandis que le
déploiement Docker s’appuie sur un reverse proxy externe. Dans les deux cas,
les URL publiques doivent correspondre à celles utilisées pour les retours OIDC.

## Déploiement Ansible

Ansible peut configurer HTTPS à la fin de `install.yml`, après le démarrage de
nginx. Pour activer cette étape facultative, définir `nginx_https_enabled: true`
avant l’installation : le déploiement appelle alors `playbooks/configure_https.yml`
sans commande supplémentaire. Avec `false`, la valeur par défaut, il conserve la
configuration HTTPS existante sans la modifier. Le playbook peut aussi s’exécuter
seul sur une installation déjà en service.

Lorsque HTTPS est activé, le playbook vérifie la présence du site Galaxy, puis
installe via APT les paquets `certbot` et `python3-certbot-nginx` s’ils sont absents,
en conservant ceux déjà installés. Avant de le lancer, faire pointer le DNS vers
le serveur et rendre les ports 80 et 443 accessibles. Si un enregistrement AAAA
est publié, vérifier aussi l’accès IPv6. Sur le poste de contrôle, renseigner
`site.yml` :

```yaml
nginx_https_enabled: true
nginx_https_email: admin@example.org # À remplacer par votre adresse.
galaxy_public_scheme: https
nginx_http_port: 80
```

L’exécution avec HTTPS activé accepte les conditions de Let’s Encrypt pour
l’adresse indiquée. Pour relancer uniquement cette configuration après
l’installation, exécuter les commandes suivantes depuis `ansible/` :

```bash
ansible-playbook playbooks/configure_https.yml -e @site.yml --ask-become-pass --check --diff
ansible-playbook playbooks/configure_https.yml -e @site.yml --ask-become-pass
```

Avec un inventaire personnalisé, ajouter `-i`. Ces commandes ne nécessitent aucun
secret applicatif ; charger toutefois le Vault s’il contient les mots de passe
SSH/sudo. La première commande simule les changements : elle prévoit l’installation
des paquets sans les installer ni actualiser le cache APT, et n’émet aucun
certificat ni ne teste le renouvellement.

Le playbook crée ou réutilise le certificat portant le nom de `nginx_server_name` ;
si le certificat porte un autre nom, le préciser avec `nginx_https_certificate_name`.
Il configure ensuite nginx sur 443 en IPv4/IPv6 avec une redirection de HTTP vers
HTTPS, puis active `certbot.timer` et un hook qui valide et recharge nginx après
chaque renouvellement. Conserver `nginx_https_enabled: true` lors des déploiements
suivants pour maintenir TLS.
Avant l'émission du premier certificat, le rôle nginx reste en HTTP ;
l'installation complète enchaîne ensuite avec la configuration HTTPS. Les
exécutions limitées aux tags `postgres`, `geoserver`, `check` ou `nginx` ne
lancent pas cette étape ; elle possède le tag `https`.

Depuis le poste de contrôle :

```bash
curl -4 -IL --max-time 15 https://cartes.example.org/mviewerstudio/
# Si un AAAA existe :
curl -6 -IL --max-time 15 https://cartes.example.org/mviewerstudio/
```

Sur la cible :

```bash
sudo certbot renew --dry-run
sudo systemctl status certbot.timer
```

Avec un terminateur TLS externe, laisser `nginx_https_enabled: false` et définir
`galaxy_public_scheme: https`. Voir [les options et la désactivation de TLS local](/mviewer-galaxy/guides/ansible/environnement/#configurer-le-certificat-https)
et [le dépannage HTTPS](/mviewer-galaxy/guides/ansible/depannage/#https-inaccessible-ou-certificat-invalide).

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

## Certificats TLS du reverse proxy externe

### Si vous n'avez pas encore de certificats

Si le reverse proxy externe ne dispose pas encore de certificat, utiliser
Let’s Encrypt avec `certbot` sur le VPS qui héberge nginx.

Avant de demander le certificat, vérifier que le nom DNS `maps.example.org`
pointe vers l’adresse IP du VPS et que les ports `80` et `443` sont ouverts.
Le nginx déjà déployé doit pouvoir répondre au challenge Let’s Encrypt ;
avec `certbot --standalone`, l’arrêter temporairement pour laisser Certbot
répondre au challenge.

Installation typique sur Debian/Ubuntu :

```bash
sudo apt update
sudo apt install certbot
```

Émission d'un certificat standalone :

```bash
sudo certbot certonly --standalone -d maps.example.org
```

Si nginx est déjà configuré pour ce domaine, utiliser plutôt :

```bash
sudo certbot --nginx -d maps.example.org
```

Une fois le certificat émis, utiliser les fichiers suivants dans nginx :

| Fichier | Contenu |
|---|---|
| `/etc/letsencrypt/live/maps.example.org/fullchain.pem` | Certificat et chaîne de certification. |
| `/etc/letsencrypt/live/maps.example.org/privkey.pem` | Clé privée du certificat. |

Le nginx du reverse proxy externe utilise ces fichiers pour terminer TLS ;
les applications Docker continuent à recevoir les requêtes sur leur port HTTP.

### Renouvellement

Let's Encrypt délivre des certificats à durée limitée. Le renouvellement se fait généralement avec :

```bash
sudo certbot renew
```

Après le renouvellement, recharger le nginx déjà déployé pour qu’il utilise les
certificats actualisés.
