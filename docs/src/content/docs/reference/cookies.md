---
title: "Cookies et confidentialité"
description: "Informations de référence sur les sessions et cookies de la stack."
sidebar:
  order: 3
---

## Identifier les cookies de session

Lorsque l’authentification OIDC est utilisée, Studio et Keycloak peuvent déposer
des cookies techniques pour maintenir la session. Commencer par les identifier
avant de préparer l’information destinée aux utilisateurs.

| Composant | Usage des cookies |
|---|---|
| Studio avec Authlib | Maintien de la session de l’application. |
| Keycloak | Maintien de la session auprès du fournisseur d’identité. |

## Inventaire à relever sur le déploiement

Le nom de session Flask est `session` par défaut. Studio utilise une session
côté serveur (`SESSION_TYPE=filesystem`) et `SESSION_PERMANENT=False` : le cookie
contient un identifiant de session signé, tandis que les jetons et claims restent
côté serveur. Sa durée côté navigateur est celle d’un cookie de session, sans
durée persistante configurée par Studio.

| Composant | Noms à rechercher | Durée et attributs à relever |
|---|---|---|
| Studio | `session`, sauf personnalisation Flask | Cookie de session ; relever `Domain`, `Path`, `Secure`, `HttpOnly` et `SameSite` sur le site publié. |
| Keycloak | Notamment `AUTH_SESSION_ID`, `KEYCLOAK_IDENTITY`, `KEYCLOAK_SESSION` et, selon le flux, `KC_RESTART` | Dépendent de la version, du parcours et des réglages SSO du realm ; relever `Expires` / `Max-Age` et les attributs du navigateur. |

Ces noms Keycloak sont des repères, pas une liste garantie pour tous les flux.
Pour compléter l’inventaire, ouvrir une fenêtre privée, consulter **Stockage /
Application → Cookies** dans les outils du navigateur, puis relever les cookies
avant connexion, après connexion et après déconnexion. Documenter les valeurs
effectivement constatées par domaine et chemin, ainsi que les durées SSO du realm.
Ne pas publier les valeurs des cookies ou les identifiants de session.

Une terminaison TLS ne suffit pas à prouver la présence de l’attribut `Secure` :
relever les attributs de la réponse publique. La page décrit les réglages fournis
et la méthode d’inventaire ; elle ne prétend pas mesurer une installation donnée.

## Préparer l’information des utilisateurs

Les cookies strictement nécessaires à l’authentification et au maintien de session
sont en principe exemptés de consentement lorsqu’ils sont indispensables au service
explicitement demandé par l’utilisateur. Ils restent toutefois soumis à une
obligation d’information : les décrire dans la politique de confidentialité ou
la politique cookies.

Avec la seule authentification OIDC de cette installation, un bandeau cookies
n’est donc pas automatiquement nécessaire pour les seuls cookies techniques de
session. Leur présence doit néanmoins être documentée dans l’information RGPD.

## Réexaminer les cookies lors d’un ajout de service

Si le site utilise aussi de la mesure d’audience, de la personnalisation non
essentielle, de la publicité ou des traceurs tiers, réévaluer le besoin de
consentement et de bandeau cookies. Cela concerne notamment l’ajout de Matomo,
de scripts tiers, de widgets sociaux, de vidéos embarquées, de pixels de suivi
ou d’outils marketing. Certains cookies de mesure d’audience peuvent être exemptés,
uniquement sous les conditions posées par la CNIL.

Cette page fournit un cadrage technique et documentaire. Pour un site destiné à
des usagers externes ou à une collectivité, faire valider la politique cookies et
la base légale retenue par le DPO ou le conseil juridique.

## Consulter les références officielles

Pour examiner les conditions applicables, consulter les textes suivants :

- [CNIL : cookies et traceurs, que dit la loi ?](https://www.cnil.fr/fr/cookies-et-autres-traceurs/que-dit-la-loi)
- [CNIL : solutions pour les outils de mesure d’audience](https://www.cnil.fr/fr/cookies-solutions-pour-les-outils-de-mesure-daudience)
- [CNIL : site web, cookies et autres traceurs](https://www.cnil.fr/fr/cookies-et-autres-traceurs)
- [Directive ePrivacy 2002/58/CE, article 5(3)](https://eur-lex.europa.eu/legal-content/FR/TXT/?uri=CELEX:32002L0058)
