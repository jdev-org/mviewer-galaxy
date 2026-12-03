# Catalogue des cartes Mviewer Galaxy

Le catalogue présente les cartes définies dans `catalogue/data.json`. Ansible le
publie sous `/catalogue/` lorsque `galaxy_home_enabled: true` ; le déploiement
Docker standard ne publie pas ce portail.

## Organisation

| Fichier ou dossier | Rôle |
|---|---|
| `catalogue/index.html` | Page du catalogue et intégration de l’en-tête partagé. |
| `catalogue/data.json` | Paramètres de recherche et liste des cartes. |
| `catalogue/template/catalogue.mst` | Template Mustache des cartes. |
| `catalogue/js/catalogue.js` | Chargement des données, affichage et recherche. |
| `catalogue/css/` et `catalogue/img/` | Styles et images propres au catalogue. |
| `header/config.js` | Identité du portail et liens de navigation partagés. |

Le catalogue fourni est vide. Ajouter les cartes dans le tableau `data`, en
conservant l’objet `config` existant. Par exemple :

```json
{
  "id": "carte-territoire",
  "title": "Carte du territoire",
  "tags": "territoire, équipements",
  "description": "Présentation des équipements du territoire.",
  "level": "simple",
  "url_source": "/apps/territoire.xml",
  "url_demo": "/mviewer/?config=/apps/territoire.xml",
  "favorite": true
}
```

| Champ | Usage |
|---|---|
| `id` | Identifiant unique de la carte. |
| `title`, `description` | Titre et description affichés. |
| `tags` | Mots-clés utilisés par la recherche. |
| `level` | Niveau affiché ; reprendre les valeurs prévues par les styles existants. |
| `url_source` | URL publique du XML ; le bouton Code apparaît si ce champ est renseigné. |
| `url_demo` | URL publique du visualiseur ; le bouton Démo apparaît si ce champ est renseigné. |
| `favorite` | Avec `true`, sélectionne la carte pour la mise en avant sur l’accueil. |

Placer le XML correspondant dans le répertoire configuré par `mviewer_apps_dir`
(`/srv/data/mviewer/apps` par défaut), puis adapter les URL aux chemins publics.
Les chemins `/apps/` sont exposés par nginx. Les démonstrations du sous-module
Mviewer restent dans `mviewer/demo/` et ne remplissent pas automatiquement le
catalogue Galaxy.

## Déployer les modifications

Depuis `ansible/`, avec le même inventaire et le même fichier de site que pour
l’installation, et `galaxy_home_enabled: true` dans `site.yml` :

```bash
ansible-playbook playbooks/update_home.yml \
  -i inventories/dev/hosts.ini -e @site.yml --ask-become-pass
```

Cette commande copie les fichiers du portail, pas les XML de `mviewer_apps_dir`.
Gérer ces derniers séparément ou utiliser `playbooks/update_apps.yml` lorsqu’un
dépôt Git de cartes est configuré. Recharger le catalogue après le déploiement.
Pour personnaliser le rendu, modifier les sources HTML et Mustache, puis les
redéployer ; une nouvelle copie depuis le dépôt remplace les modifications faites
directement sur le serveur.
