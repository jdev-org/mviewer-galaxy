---
title: Update Mviewer
description: Deploy a Mviewer version with Ansible while preserving shared data.
---

From `ansible/`, use the same inventory and `site.yml` as for installation. Back up data and customizations before updating. Add `-i` to select the inventory and load the Vault if it contains SSH/sudo credentials.

Set the desired tag, branch or SHA in `mviewer_version` in `site.yml`. Run the Mviewer update
playbook:

```bash
ansible-playbook playbooks/upgrade_mviewer.yml -e @site.yml --ask-become-pass
```

| Element | Explanation |
|---|---|
| `playbooks/upgrade_mviewer.yml` | Deploys the requested Mviewer Git reference while preserving data links. |
| `mviewer_version` | Target tag, branch or SHA set in `site.yml`. |
| `-e @site.yml` | Loads the target version and site settings. |
| `--ask-become-pass` | Prompts for the sudo password used during the update. |

This playbook preserves shared links and their data and does not require Studio or PostgreSQL secrets.

Updates preserve shared data. By default, `mviewer_force_update: false` refuses
to overwrite local changes to tracked source files; explicitly set it to `true`
only when those changes should be discarded.

After updating, open a map and check its layers and shared data.
