# ADR-0001 â€” RepositÃ³rio Ãºnico com pacote Python e portal Hugo

- **Status:** aceito para a estrutura inicial
- **Data:** 2026-12-02

## Contexto

O projeto precisa organizar pesquisa geoespacial e desenvolvimento de mÃ©todos em Python, alÃ©m de expor publicamente um catÃ¡logo visual de fontes e documentaÃ§Ã£o.

## DecisÃ£o

Manter um Ãºnico repositÃ³rio Git, com separaÃ§Ã£o explÃ­cita:

- pacote Python em `src/geoinfra/`;
- testes em `tests/`;
- portal Hugo em `site/`;
- catÃ¡logo canÃ´nico YAML em `site/data/catalog/sources.yaml`;
- dados e amostras em `data/`;
- documentaÃ§Ã£o em `docs/`.

O portal serÃ¡ inicialmente estÃ¡tico e publicado por GitHub Actions em GitHub Pages. NÃ£o serÃ¡ criado backend ou banco espacial atÃ© que os requisitos de processamento e colaboraÃ§Ã£o justifiquem sua adoÃ§Ã£o.

## ConsequÃªncias

- O catÃ¡logo pode ser consumido pelo Hugo e validado pelo Python.
- O portal nÃ£o hospeda conjuntos de dados grandes.
- Rotinas de pesquisa podem ser desenvolvidas independentemente da interface.
- DecisÃµes futuras sobre PostGIS, API de aplicaÃ§Ã£o e armazenamento serÃ£o registradas em novos ADRs.