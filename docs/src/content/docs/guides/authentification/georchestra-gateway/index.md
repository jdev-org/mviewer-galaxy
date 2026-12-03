---
title: "geOrchestra Gateway"
description: "Contrat des en-têtes d’identité et limites de l’intégration geOrchestra Gateway."
---

Studio possède un mode d’authentification par proxy qui lit les en-têtes d’identité
geOrchestra. Le dépôt ne déploie pas geOrchestra Gateway et ne fournit pas sa
configuration de routage : cette page décrit le contrat attendu par Studio.

## Identité transmise par la Gateway

Pour un Studio Docker placé derrière une Gateway configurée pour gérer la
connexion, le mode applicatif est :

```dotenv
MVIEWERSTUDIO_AUTH_MODE=proxy
```

| En-tête | Information transmise à Studio |
|---|---|
| `sec-username` | Identifiant de l’utilisateur. |
| `sec-firstname` | Prénom. |
| `sec-lastname` | Nom. |
| `sec-org` | Nom d’organisation sous forme de texte. |
| `sec-roles` | Rôles, séparés par des points-virgules, des virgules ou des espaces. |

La Gateway doit authentifier l’utilisateur et remplacer les en-têtes d’identité
reçus du navigateur. Studio doit être accessible uniquement par ce proxy de
confiance, puisque le mode `proxy` utilise l’identité transmise. Les URL publiques,
le préfixe Studio et les retours après connexion et déconnexion doivent correspondre
au routage configuré dans la Gateway.

## Périmètre du déploiement Ansible

Les rôles fournis acceptent `mviewerstudio_auth_mode: public` ou `authlib`.
Ils ne configurent pas le mode `proxy` ni la Gateway. Ne pas ajouter cette valeur
à `site.yml` en supposant qu’elle suffit à intégrer geOrchestra. Si Studio gère
lui-même OIDC, utiliser `authlib` et la [référence OIDC](/mviewer-galaxy/reference/oidc/).
La connexion complète à une Gateway existante reste à adapter et à valider pour
l’environnement concerné.
