# ADR-0001 — Repositório único com pacote Python e portal Hugo

- **Status:** aceito para a estrutura inicial
- **Data:** 2026-12-02

## Contexto

O projeto precisa organizar pesquisa geoespacial e desenvolvimento de métodos em Python, além de expor publicamente um catálogo visual de fontes e documentação.

## Decisão

Manter um único repositório Git, com separação explícita:

- pacote Python em `src/geoinfra/`;
- testes em `tests/`;
- portal Hugo em `site/`;
- catálogo canônico YAML em `site/data/catalog/sources.yaml`;
- dados e amostras em `data/`;
- documentação em `docs/`.

O portal será inicialmente estático e publicado por GitHub Actions em GitHub Pages. Não será criado backend ou banco espacial até que os requisitos de processamento e colaboração justifiquem sua adoção.

## Consequências

- O catálogo pode ser consumido pelo Hugo e validado pelo Python.
- O portal não hospeda conjuntos de dados grandes.
- Rotinas de pesquisa podem ser desenvolvidas independentemente da interface.
- Decisões futuras sobre PostGIS, API de aplicação e armazenamento serão registradas em novos ADRs.