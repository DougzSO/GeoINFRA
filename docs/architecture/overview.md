# Arquitetura geral

## Visão

O GeoINFRA será desenvolvido como um repositório único com componentes separados por responsabilidade:

1. **Pacote Python (`src/geoinfra`)**: descoberta, acesso, validação, transformação e análise de dados.
2. **Catálogo (`site/data/catalog/sources.yaml`)**: registro estruturado e compartilhado das fontes e camadas geoespaciais.
3. **Portal Hugo (`site/`)**: apresentação pública do projeto, documentação das fontes e pontos de acesso/download.
4. **Dados (`data/`)**: armazenamento local e organizado de amostras e resultados não sensíveis.
5. **Documentação (`docs/`)**: decisões, metodologia, governança e procedimentos.

## Evolução planejada

### Etapa 1 — Portal e inventário

Site estático, catálogo versionado, fichas de fontes e links para serviços oficiais. Não haverá backend nesta etapa.

### Etapa 2 — Ambiente geoespacial

Rotinas de obtenção e validação, amostras GeoJSON, inspeção de geometria e visualização cartográfica.

### Etapa 3 — Modelagem logística

Redes, origens e destinos, restrições operacionais, cálculo de rotas, custos e cenários.

### Etapa 4 — MVP integrado

Integração dos métodos em uma interface de apoio Ã  decisão, após definição dos requisitos com a equipe.

## Limites da primeira versão

- O portal não hospedará bases pesadas.
- A presença de uma camada no catálogo não significa validação técnica ou autorização de uso irrestrito.
- O portal não realizará cálculo de engenharia nem recomendará conversão de dutos nesta primeira etapa.
- Decisões sobre banco espacial, API própria e infraestrutura de execução serão tomadas quando houver requisito concreto.