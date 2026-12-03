# Arquitetura geral

## VisÃ£o

O GeoINFRA serÃ¡ desenvolvido como um repositÃ³rio Ãºnico com componentes separados por responsabilidade:

1. **Pacote Python (`src/geoinfra`)**: descoberta, acesso, validaÃ§Ã£o, transformaÃ§Ã£o e anÃ¡lise de dados.
2. **CatÃ¡logo (`site/data/catalog/sources.yaml`)**: registro estruturado e compartilhado das fontes e camadas geoespaciais.
3. **Portal Hugo (`site/`)**: apresentaÃ§Ã£o pÃºblica do projeto, documentaÃ§Ã£o das fontes e pontos de acesso/download.
4. **Dados (`data/`)**: armazenamento local e organizado de amostras e resultados nÃ£o sensÃ­veis.
5. **DocumentaÃ§Ã£o (`docs/`)**: decisÃµes, metodologia, governanÃ§a e procedimentos.

## EvoluÃ§Ã£o planejada

### Etapa 1 â€” Portal e inventÃ¡rio

Site estÃ¡tico, catÃ¡logo versionado, fichas de fontes e links para serviÃ§os oficiais. NÃ£o haverÃ¡ backend nesta etapa.

### Etapa 2 â€” Ambiente geoespacial

Rotinas de obtenÃ§Ã£o e validaÃ§Ã£o, amostras GeoJSON, inspeÃ§Ã£o de geometria e visualizaÃ§Ã£o cartogrÃ¡fica.

### Etapa 3 â€” Modelagem logÃ­stica

Redes, origens e destinos, restriÃ§Ãµes operacionais, cÃ¡lculo de rotas, custos e cenÃ¡rios.

### Etapa 4 â€” MVP integrado

IntegraÃ§Ã£o dos mÃ©todos em uma interface de apoio Ã  decisÃ£o, apÃ³s definiÃ§Ã£o dos requisitos com a equipe.

## Limites da primeira versÃ£o

- O portal nÃ£o hospedarÃ¡ bases pesadas.
- A presenÃ§a de uma camada no catÃ¡logo nÃ£o significa validaÃ§Ã£o tÃ©cnica ou autorizaÃ§Ã£o de uso irrestrito.
- O portal nÃ£o realizarÃ¡ cÃ¡lculo de engenharia nem recomendarÃ¡ conversÃ£o de dutos nesta primeira etapa.
- DecisÃµes sobre banco espacial, API prÃ³pria e infraestrutura de execuÃ§Ã£o serÃ£o tomadas quando houver requisito concreto.