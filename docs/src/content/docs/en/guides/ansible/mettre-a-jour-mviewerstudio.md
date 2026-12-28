---
title: Update mviewerstudio
description: Update mviewerstudio sources, virtualenv and frontend configuration with Ansible.
---

On an existing installation, set the target branch, tag or SHA in
`mviewerstudio_version` in `site.yml`. Use the same inventory as for installation
and back up data and customizations.

The playbook discards local changes to files tracked by Git. It stops Studio
to rebuild its Python environment, so plan for service downtime.

From `ansible/`, run the update:

```bash
ansible-playbook playbooks/upgrade_mviewerstudio.yml \
  -e @site.yml --ask-become-pass
```

Add `-i` to select the inventory and load the Vault if it contains SSH/sudo
credentials. This update does not require application secrets.
Add `--check --diff` to preview changes without installing Python packages or restarting.

Each run deploys the requested Git reference, deletes and recreates
`mviewerstudio_venv`, reinstalls dependencies and the backend, then restarts
the service. If a failure occurs after Studio stops, fix the error and rerun
the playbook to restore service.

The frontend configuration is also regenerated from the sources and
`mviewerstudio_front_config_overrides`. Manual changes to the generated file
are replaced. If `mviewerstudio_config_file` or `mviewerstudio_config_url` is
set, the selected JSON replaces this template output, with the local file taking priority.

After updating, check the `mviewerstudio` service, open Studio in the browser
and test saving, previewing and publishing a map.
