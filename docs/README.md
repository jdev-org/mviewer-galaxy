# Documentation Mviewer Galaxy

Site statique en français et en anglais construit avec Astro et Starlight.

## Développement

Prérequis : Node.js 22.22 ou supérieur et npm.
Depuis la racine du dépôt :

```bash
cd docs
npm ci
npm run dev
```

Ouvrir `http://localhost:4321/mviewer-galaxy/` pour accéder à la page d’accueil. Le bouton
**Démarrer avec Docker** mène à `/mviewer-galaxy/guides/demarrage/` et
**Installer avec Ansible** à `/mviewer-galaxy/guides/installation-ansible/`.
L'accueil présente aussi GeoServer. Le site dispose d'une navigation par rubriques,
d'un thème clair/sombre et d'une recherche indexée lors du build.
La navigation distingue **Guide Docker** et **Guide Ansible**, avec, pour chacun,
des pages **Adapter à son environnement** et **Dépannage** propres au déploiement.
La rubrique **Installation** du guide Ansible donne accès aux étapes du parcours,
avec des ancres communes aux versions française et anglaise.
Les guides **Mettre à jour Mviewer** et **Mettre à jour mviewerstudio** sont
accessibles directement sous **Guide Ansible**, après la rubrique **Installation**.

Les sujets qui concernent les deux modes de déploiement se trouvent dans
**Configuration commune** : **Authentification de Studio**, **Reverse proxy et HTTPS**
et **CORS et accès à GeoServer**.
Chaque guide renvoie vers ces pages au moment où elles deviennent utiles.
**Accueil** et **Référence** complètent la navigation. Les anciennes URL HTTPS
redirigent vers la rubrique commune, tandis que les anciennes URL sous
`reference/` continuent à rediriger vers les pages Docker correspondantes.
Les ancres HTTPS et CORS du guide d’installation Ansible restent accessibles et
renvoient vers les explications communes.

## Build et aperçu

Depuis `docs/` :

```bash
npm run build
npm run preview
```

Les fichiers statiques sont générés dans `docs/dist/` et peuvent être servis
par un hébergement statique. Le dossier `/docs` est le dossier source du projet ;
le site utilise le préfixe `/mviewer-galaxy/`, défini par `base` dans
`astro.config.mjs`. Les liens internes écrits dans le contenu doivent conserver
ce préfixe, comme `/mviewer-galaxy/guides/demarrage/`.

Le workflow `.github/workflows/docs.yml` publie le site sur
`https://jdev-org.github.io/mviewer-galaxy/` après un push sur `main` modifiant
la documentation, ou après un déclenchement manuel. Dans les paramètres du dépôt,
sélectionner **Pages → Source → GitHub Actions**.

Le pied de page commun affiche une mention sur l’aide apportée par l’intelligence
artificielle à la rédaction, suivie de la relecture et de la validation par
l’auteur. Le composant `src/components/DocumentationFooter.astro` porte les textes
français et anglais ; il apparaît sur toutes les pages, y compris l’accueil,
et conserve le pied de page Starlight.

## Modifier les pages

- `src/content/docs/index.mdx` : accueil.
- `src/content/docs/guides/` : parcours de déploiement Docker et Ansible.
- `src/content/docs/guides/commun/` : modes d’authentification Studio, configuration HTTPS et CORS partagés entre les deux parcours ; les pages précisent les commandes propres à chaque déploiement.
- `src/content/docs/guides/demarrage.md` : profils Docker cumulables, Mviewer toujours actif et Studio optionnel.
- `src/content/docs/guides/geoserver-docker.md` : image officielle GeoServer, extensions montées depuis un dossier ou volume, profil PostgreSQL/PostGIS ou base existante et configuration REST.
- `docker/.envs-geoserver-oidc.example` : paramètres du client Keycloak GeoServer et modèle du secret partagé à l’import du realm.
- `src/content/docs/guides/installation-ansible.md` : installation native, configuration PostgreSQL et GeoServer, chemins et vérifications.
- `src/content/docs/guides/ansible/` : répartition des variables dans `common.yml` et les cinq fichiers applicatifs, gestion du Vault, liste des extensions GeoServer (URL et empreintes), mise à jour dédiée et dépannage Ansible.
- `src/content/docs/guides/ansible/developpeur/` : tests du déploiement sur une cible Docker avec systemd et SSH.
- `examples/ansible-docker/Dockerfile` : image de développement utilisée par ce guide.
- `examples/ansible-docker/mviewerstudio/src/static/config.json` : configuration Studio pour la cible de test, avec le WMS GeoServer local.
- `src/content/docs/guides/authentification/` : guides séparés par technologie ; Keycloak local et distant sont documentés ; GeoNode et geOrchestra Gateway précisent les contrats attendus et les limites de prise en charge.
- `src/content/docs/reference/` : indexation locale des fichiers avec Universal Ctags (`.index/tags`), notions OIDC et correspondance des paramètres Docker/Ansible, confidentialité et cookies.
- `astro.config.mjs` : langue, navigation et titre.
- `src/styles/custom.css` : couleurs.

Chaque page Markdown contient un frontmatter `title` et `description`.

Ces conventions s’appliquent à tous les fichiers `.md` de `docs/`, y compris au
README, aux pages de référence et aux traductions.

Les pages suivent une forme de guide : présenter l’objectif, les prérequis,
puis les étapes de configuration et les vérifications attendues. Employer un ton
naturel et direct, avec l’infinitif pour les consignes en français.

Relier les phrases et les étapes pour expliquer quand et pourquoi agir. Regrouper
les explications liées dans des paragraphes courts ; réserver les listes aux
étapes, aux choix et aux vérifications qui gagnent à être présentés séparément.

Pour décrire des paramètres, privilégier un tableau avec le nom, la valeur par
défaut ou un exemple, et l’usage. Préciser le fichier à modifier avant le tableau,
puis fournir un bloc de configuration ou une commande lorsque cela aide à appliquer
les réglages. Conserver les tableaux existants lorsqu’ils facilitent la lecture.

Expliquer les valeurs propres au déploiement : inventaire, variables, fichiers,
services et paramètres SQL ou CORS. Éviter les explications génériques des
commandes du terminal Linux, comme `cd`, `cp`, `chmod`, `sudo` ou `tail`.

La navigation est définie dans `astro.config.mjs` ; les guides Keycloak et les
pages de référence sont générés à partir des dossiers, dans l’ordre de `sidebar.order`.
Utiliser des valeurs d’exemple pour les secrets dans la documentation. Les
exemples de déploiement utilisent les domaines réservés `example.org`, des comptes
comme `deploy` et les chemins standards `inventories/dev/hosts.ini`, `site.yml` et
`secrets.vault.yml`. Ne pas recopier une adresse de serveur, une clé SSH ou un
chemin propre à une installation réelle dans les procédures générales.

## Traductions

Le français est la langue par défaut à `/mviewer-galaxy/`. La version anglaise
est disponible à `/mviewer-galaxy/en/`. Le sélecteur de langue de Starlight
permet de passer à la traduction de la page courante.

Les pages françaises restent dans `src/content/docs/`. Pour chaque page,
ajouter sa traduction dans `src/content/docs/en/` avec le même chemin relatif
et le même nom de fichier, afin de conserver la correspondance entre langues.
Traduire le contenu, les titres, les descriptions, les textes alternatifs et
les libellés des liens. Les liens internes anglais doivent commencer par
`/mviewer-galaxy/en/`. Conserver les commandes et les noms de variables.

Les libellés de groupes de navigation sont traduits avec `translations.en`
dans `astro.config.mjs`. Starlight traduit ses propres éléments d’interface.
L’illustration d’accueil anglaise est `src/assets/galaxy-map-en.svg`.

Référence : [configuration manuelle de Starlight](https://starlight.astro.build/manual-setup/).

## Charte graphique

Utiliser les couleurs suivantes pour conserver l’identité visuelle du site :

| Couleur | Valeur | Usage |
|---|---|---|
| Bleu nuit | `#1F1F40` | En-tête et surfaces sombres. |
| Turquoise | `#2ED2C5` | Boutons et accents. |
| Blanc | `#FFFFFF` | Surfaces claires et symbole du logo. |

Le titre d'accueil utilise le bleu nuit en thème clair et un blanc doux en thème
sombre. Les liens de lecture utilisent une variante turquoise plus foncée sur
fond blanc pour préserver leur contraste.
Le logo vectoriel reprend le symbole Mviewer du dépôt et est copié dans
`src/assets/mviewer-logo.svg` et `public/favicon.svg`.
