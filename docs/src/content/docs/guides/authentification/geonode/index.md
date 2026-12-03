---
title: "GeoNode"
description: "Périmètre de l’intégration GeoNode et paramètres OIDC à préparer."
---

Le dépôt ne fournit pas de déploiement GeoNode ni de configuration de référence
pour son fournisseur d’identité. Cette page précise les prérequis d’une
intégration ; elle ne décrit pas une connexion validée sur une version donnée.

## Préparer une connexion OIDC

Studio peut utiliser un fournisseur OIDC avec Authlib. Avant de le raccorder à
une installation GeoNode, vérifier quel composant fournit réellement l’identité
et relever dans sa configuration :

- l’issuer et l’URL de découverte OIDC ;
- le client confidentiel, son secret et le flux Authorization Code ;
- le callback public de Studio, `/mviewerstudio/auth/callback` avec le préfixe par défaut ;
- les claims de rôles et d’organisation, en adaptant le mapping à leur format.

Ne pas déduire les endpoints GeoNode des chemins de Keycloak. Le paramétrage
commun est décrit dans la [référence OIDC](/mviewer-galaxy/reference/oidc/), avec
la correspondance entre Docker et Ansible. Les exemples Keycloak servent de
référence pour le client OIDC, sans garantir la compatibilité des versions GeoNode.

## Limites de la configuration fournie

L’installation, les URL de découverte, les mappers et les règles de déconnexion
dépendent du fournisseur de l’installation GeoNode. Ils doivent être définis pour
cette installation avant de publier le service. Aucun profil Docker ni rôle
Ansible GeoNode n’est livré dans ce dépôt.
