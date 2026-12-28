---
title: Mettre à jour mviewerstudio
description: Mettre à jour les sources, le virtualenv et la configuration front de mviewerstudio avec Ansible.
---

Sur une installation existante, renseigner la branche, le tag ou le SHA cible dans
`mviewerstudio_version` de `site.yml`. Utiliser le même inventaire que pour
l’installation et sauvegarder les données et les personnalisations.

Le playbook abandonne les modifications locales des fichiers suivis par Git.
Il arrête Studio pour reconstruire son environnement Python ; prévoir une
interruption du service.

Depuis `ansible/`, lancer la mise à jour :

```bash
ansible-playbook playbooks/upgrade_mviewerstudio.yml \
  -e @site.yml --ask-become-pass
```

Ajouter `-i` pour sélectionner l’inventaire et charger le Vault si les accès
SSH/sudo s’y trouvent. Aucun secret applicatif n’est requis par cette mise à jour.
Ajouter `--check --diff` pour une prévision, sans installation Python ni redémarrage.

Chaque exécution déploie la référence Git demandée, supprime puis recrée le
virtualenv `mviewerstudio_venv`, réinstalle les dépendances et le backend, puis
redémarre le service. En cas d’échec après l’arrêt, corriger l’erreur et relancer
le playbook pour remettre Studio en service.

La configuration front est également régénérée à partir des sources et de
`mviewerstudio_front_config_overrides`. Les modifications manuelles du fichier
généré sont remplacées. Si `mviewerstudio_config_file` ou
`mviewerstudio_config_url` est renseignée, le JSON choisi remplace ce rendu,
avec priorité au fichier local.

Après la mise à jour, vérifier le service `mviewerstudio`, ouvrir Studio dans le
navigateur et tester l’enregistrement, la prévisualisation et la publication d’une carte.
