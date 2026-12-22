<p align="center">
  <img src="docs/assets/header.png" width="100%" alt="{{NAME}} banner: {{TAGLINE}}">
</p>

<h1 align="center">{{NAME}}</h1>

<p align="center">
  <strong>{{TAGLINE}}</strong><br>
  <sub>{{PROMISE}}</sub>
</p>

{{COFFEE_TOP}}<p align="center"><sub>English &nbsp;|&nbsp; license <a href="LICENSE">{{LICENSE}}</a></sub></p>

<p align="center">
  <a href="https://github.com/{{OWNER}}/{{NAME}}/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/{{OWNER}}/{{NAME}}/actions/workflows/ci.yml/badge.svg?branch={{BRANCH}}"></a>
  <a href="LICENSE"><img alt="license: {{LICENSE}}" src="https://img.shields.io/badge/license-{{LICENSE_BADGE}}-blue"></a>
  <a href=".pre-commit-config.yaml"><img alt="pre-commit" src="https://img.shields.io/badge/pre--commit-enabled-brightgreen?logo=pre-commit"></a>
  <a href="https://github.com/francoisgn/belayline-agentic-harness"><img alt="Harness: Belayline" src="https://img.shields.io/badge/harness-Belayline-111111"></a>
</p>

> [!IMPORTANT]
> Early work. {{STATUS}} ([progress](#progress)).

**TL;DR**

- 🟢 **{{ITEM1}}**
- 🟢 **{{ITEM2}}**
- 🟠 **{{ITEM3}}**
- 🔴 **{{ITEM4}}**

## How it works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/functional-dark.svg">
  <img alt="How {{NAME}} works for its users: TODO describe every actor, step and arrow in one sentence" src="docs/diagrams/functional.svg">
</picture>

1. TODO: the user's path, one line per arrow of the functional diagram.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/architecture-dark.svg">
  <img alt="Architecture of {{NAME}}: TODO describe every box and arrow of the diagram in one sentence" src="docs/diagrams/architecture.svg">
</picture>

| Part | Use | State |
|---|---|---|
| TODO | TODO | 🟠 planned |

## Quick start

```sh
git clone https://github.com/{{OWNER}}/{{NAME}}.git && cd {{NAME}}
# TODO: install, configure, first command and what it prints
```

## Progress

<!-- harness:begin progress -->
<!-- harness:end progress -->

## Roadmap

1. 🟠 TODO first lot

## Development

```sh
pre-commit run --all-files   # what CI runs
scripts/local-check.sh       # the same, with a summary
```

## Source map

<!-- readme:begin sitemap -->
<!-- one line per top-level entry: what it is for, not its file list; readme-audit.py --sitemap lists the gaps -->
```text
.github/     — CI, labels, repository settings (description, topics) applied at merge
.harness/    — Belayline: rules and tools for the coding agents that work on this repository
docs/        — Excalidraw diagrams, header and social preview with their sources (docs/assets/src/README.md)
README.md    — this page
```
<!-- readme:end sitemap -->

## Contributing

Issues and pull requests are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md) (an issue first, a branch, the local
check, a draft PR, a review).

## License

[{{LICENSE}}](LICENSE).
{{COFFEE_SECTION}}
