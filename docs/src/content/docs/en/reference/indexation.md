---
title: "File indexing"
description: "Generate and browse the repository’s local symbol index with Universal Ctags."
sidebar:
  order: 1
---

## The `.index` directory

The `.index/` directory at the repository root contains generated files that
help navigate the source code.

| Item | Purpose |
|---|---|
| `.index/tags` | Index of symbols recognized by Universal Ctags: functions, classes, variables, identifiers, etc., depending on the language. |
| Lines starting with `!_TAG_` | Index metadata: format, sorting, tool and output options. |
| Other lines | Symbol name, file path and definition location, followed by any additional fields. |

The index helps locate a definition without browsing every file. It reflects
the sources at generation time and should be regenerated after editing files,
switching branches or updating the repository.

This directory is used for local development; Mviewer Galaxy applications do
not require it to run. Documentation site search is indexed separately during
the Astro build.

## Generate the index

Prerequisite: **Universal Ctags** must be available. Check the installed tool:

```bash
ctags --version
```

The output must identify `Universal Ctags`.

From the repository root, create the directory and generate the index:

```bash
mkdir -p .index
ctags -R --fields=+n --tag-relative=no \
  --exclude=.git \
  --exclude=.index \
  --exclude=node_modules \
  --exclude=dist \
  --exclude=resources \
  --exclude=secrets.yml \
  --exclude='.env*' \
  -f .index/tags .
```

| Option | Effect |
|---|---|
| `-R` | Scans subdirectories for languages recognized by Ctags. |
| `--fields=+n` | Adds the definition’s line number in the `line` field. |
| `--tag-relative=no` | Keeps paths relative to the working directory, here the repository root. |
| `--exclude` | Skips Git metadata, the index itself, installed dependencies, build output, deployment data and certain sensitive configuration files. Adapt exclusions to other local files. |
| `-f .index/tags` | Writes the index to this location, replacing the existing file. |

Bundled sources in `mviewer/` and `catalogue/` remain included. Add
`--exclude=mviewer`, for example, to index only the rest of the repository.

## Browse the index

From the repository root, check the beginning of the file:

```bash
head -n 20 .index/tags
```

To look up a symbol, for example `main`:

```bash
rg -n '^main\t' .index/tags
```

To search for text in the sources, use `rg` directly: Ctags indexes recognized
definitions rather than every occurrence of text.

In Vim, set the index location from a session opened at the repository root:

```vim
:set tags=.index/tags
:tag main
```

Replace `main` with the desired symbol. `Ctrl-]` opens the definition of the
symbol under the cursor and `Ctrl-t` returns to the previous position.

## Update and keep the index locally

- Run the full generation command again to account for added, modified or deleted files.

- The `.index/` directory can be deleted and recreated with the same command.

- To keep this artifact out of commits in your working copy, add a `/.index/` line to the repository’s `.git/info/exclude` file.
