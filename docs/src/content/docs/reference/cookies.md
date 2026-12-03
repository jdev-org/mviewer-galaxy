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
