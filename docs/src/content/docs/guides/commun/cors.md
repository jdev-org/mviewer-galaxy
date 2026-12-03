---
title: "CORS et accès à GeoServer"
description: "Autoriser les cartes à interroger GeoServer depuis une autre origine, avec Docker ou Ansible."
sidebar:
  order: 2
---

Les règles CORS dépendent des URL utilisées par le navigateur, quel que soit le
mode de déploiement. Cette page explique quand les configurer dans GeoServer et
comment vérifier les réponses.

## Comprendre les origines

Une origine correspond au protocole, au nom d'hôte et au port. Dans le déploiement par défaut,
Mviewer et GeoServer passent par le même nginx : une carte servie depuis
`https://cartes.example.org/mviewer/` peut interroger `/geoserver/` sur cette même origine sans
réglage CORS supplémentaire.

| Application cliente | Service interrogé | CORS à configurer pour les requêtes JavaScript |
|---|---|---|
| `https://cartes.example.org/mviewer/` | `https://cartes.example.org/geoserver/` | Non, même origine |
| `https://sig.example.org/` | `https://cartes.example.org/geoserver/` | Oui, nom d'hôte différent |
| `http://localhost:4321/` | `http://localhost:8080/geoserver/` | Oui, port différent |

Utiliser l'URL publique de GeoServer, plutôt que son adresse interne `127.0.0.1:8080`, dans les
cartes. Pour un service hébergé ailleurs, c'est ce service distant qui doit autoriser l'origine de
la carte.

### Configurer GeoServer

Avec Docker comme avec Ansible, configurer CORS dans GeoServer lorsque les cartes
proviennent d’une autre origine ; le playbook Ansible ne le fait pas automatiquement.
Dans l’administration de GeoServer **3.0.2**, la version fournie par défaut, ouvrir
**Security > CORS**, puis activer CORS et renseigner les options nécessaires :

| Option | Rôle | Exemple pour un client autorisé |
|---|---|---|
| Allowed Origin Patterns | Origines des applications clientes autorisées à lire les réponses | `https://sig.example.org`, sans chemin |
| Allowed Methods | Méthodes HTTP autorisées pour les requêtes | `GET, HEAD, OPTIONS` ; ajouter `POST` si nécessaire |
| Allowed Headers | En-têtes que le navigateur pourra envoyer | `Accept, Content-Type` ; ajouter `Authorization` si utilisé |
| Supports Credentials | Autorise l'envoi de cookies ou d'identifiants par le navigateur | Désactivé pour les données publiques sans identifiants |
| Max Age | Durée de mise en cache du résultat d'un preflight | `600` secondes |

Enregistrer les paramètres CORS dans GeoServer. Redémarrer GeoServer, comme indiqué dans la
[documentation
GeoServer](https://docs.geoserver.org/stable/en/user/production/container/#enable-cors) :

```bash
sudo systemctl restart geoserver
```

Cette commande concerne le déploiement Ansible. Avec Docker, redémarrer le service
GeoServer depuis la racine du dépôt :

```bash
docker compose --env-file docker/.env.docker -f docker/docker-compose.yml restart geoserver
```

Pour des requêtes envoyant des cookies ou des identifiants, activer le support correspondant et
autoriser des origines explicites : une réponse `Access-Control-Allow-Origin: *` est incompatible
avec les requêtes utilisant des credentials. Voir [l'explication
MDN](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CORS/Errors/CORSNotSupportingCredentials).

Le template nginx actuel relaie les réponses de GeoServer sans ajouter d'en-têtes CORS. Conserver
cette gestion dans GeoServer : configurer en parallèle les mêmes en-têtes dans nginx peut produire
des valeurs dupliquées, refusées par le navigateur. Voir [les erreurs
CORS](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CORS/Errors).

Le menu **Security > CORS** correspond à la distribution 3.0.2. La page amont
sur les conteneurs peut encore décrire **Server > Global Settings** ; les options
et l’obligation de redémarrage restent celles de la version installée.

### Vérifier la réponse et le preflight

Tester avec l'origine réelle de l'application cliente :

```bash
curl -sS -D - -o /dev/null \
  -H 'Origin: https://sig.example.org' \
  'https://cartes.example.org/geoserver/donnessig/wms?service=WMS&request=GetCapabilities'
```

| Élément | Explication |
|---|---|
| `-H 'Origin: …'` | Simule l’origine de l’application cliente ; remplacer par son protocole, hôte et port réels. |
| `/geoserver/donnessig/wms` | Service WMS du workspace `donnessig`, via l’URL publique du serveur. |
| `service=WMS` | Sélectionne le protocole de service cartographique WMS. |
| `request=GetCapabilities` | Demande les capacités et les métadonnées du service. |

La réponse doit autoriser `https://sig.example.org` via l'en-tête `Access-Control-Allow-Origin`.
Vérifier aussi une requête préalable `OPTIONS` pour un client qui envoie l'en-tête `Content-Type` :

```bash
curl -i -X OPTIONS \
  -H 'Origin: https://sig.example.org' \
  -H 'Access-Control-Request-Method: GET' \
  -H 'Access-Control-Request-Headers: content-type' \
  'https://cartes.example.org/geoserver/donnessig/wms'
```

| Élément | Explication |
|---|---|
| `-X OPTIONS` | Envoie la requête préalable utilisée pour vérifier les autorisations CORS. |
| `Origin` | Origine réelle de l’application cliente à autoriser. |
| `Access-Control-Request-Method: GET` | Indique que la requête réelle utilisera la méthode `GET`. |
| `Access-Control-Request-Headers: content-type` | Indique que le client souhaite envoyer l’en-tête `Content-Type`. |

Contrôler les en-têtes `Access-Control-Allow-Origin`, `Access-Control-Allow-Methods` et
`Access-Control-Allow-Headers`. Compléter ce contrôle dans le navigateur, car `curl` n’applique pas les restrictions
CORS : un statut HTTP 200 seul ne suffit donc pas à valider la configuration.

La lecture WMS/WFS publique n'exige pas d'autoriser les méthodes d'administration `PUT` ou `DELETE`.
Les droits d'accès aux couches et à la base restent gérés séparément de CORS.
