---
title: Mettre à jour Mviewer
description: Déployer une version de Mviewer avec Ansible en conservant les données partagées.
---

Depuis `ansible/`, utiliser le même inventaire et le même `site.yml` que pour l’installation. Sauvegarder les données et les personnalisations avant la mise à jour. Ajouter `-i` pour sélectionner l’inventaire et charger le Vault si les accès SSH/sudo s’y trouvent.

Pour choisir la version à déployer, renseigner un tag, une branche ou un SHA dans
`mviewer_version` de `site.yml`, puis lancer le playbook de mise à jour :

```bash
ansible-playbook playbooks/upgrade_mviewer.yml -e @site.yml --ask-become-pass
```

| Élément | Explication |
|---|---|
| `playbooks/upgrade_mviewer.yml` | Déploie la référence Git demandée pour Mviewer en conservant les liens de données. |
| `mviewer_version` | Tag, branche ou SHA cible, défini dans `site.yml`. |
| `-e @site.yml` | Charge la version et les paramètres propres au site. |
| `--ask-become-pass` | Demande le mot de passe sudo utilisé pendant la mise à jour. |

Ce playbook conserve les liens partagés et leurs données et ne demande pas les
secrets de Studio ou de PostgreSQL. Par défaut,
`mviewer_force_update: false` refuse d’écraser des modifications locales des sources
suivies ; définir explicitement `true` uniquement pour les abandonner.

Après la mise à jour, ouvrir une carte et vérifier ses couches ainsi que les données partagées.
