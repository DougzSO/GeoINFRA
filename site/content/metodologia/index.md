+++
title = "Metodologia e desenvolvimento"
description = "Etapas, critérios de qualidade e governança para desenvolver o sistema integrado de apoio a decisões logísticas."
kicker = "METODOLOGIA DO PROJETO"
lead = "Uma sequência de trabalho rastreável, do inventário de fontes à validação de um MVP multimodal."
status = "PLANO DE TRABALHO INICIAL"
+++

## Objetivo geral

Desenvolver métodos e ferramentas para modelar, comparar e justificar alternativas logísticas multimodais para transporte de fluidos, com foco inicial em CO₂ com contaminantes e cenários dutoviários.

## Frentes integradas

1. **Dados geoespaciais:** identificar, testar, documentar e integrar fontes públicas de infraestrutura.
2. **Caracterização técnica:** organizar parâmetros do fluido, dos ativos e dos modais.
3. **Modelagem de rede:** construir conectividade, restrições e alternativas de rota.
4. **Economia:** estruturar bases de CAPEX/OPEX e regras de comparação.
5. **Simulação:** avaliar cenários com premissas explícitas e análise de sensibilidade.
6. **Sistema:** integrar os componentes em um MVP funcional e verificável.

## Etapas e gates

| Etapa | Produto | Gate de saída |
|---|---|---|
| 1. Inventário | Catálogo de fontes e fichas técnicas | Endpoints e metadados registrados, status justificado |
| 2. Dados | Amostras e rotinas de ingestão | CRS, geometria, atributos e licença avaliados |
| 3. Baselines | Cenários e parâmetros de referência | Premissas aprovadas e rastreáveis |
| 4. Redes | Modelo topológico e restrições | Conectividade validada com casos de teste |
| 5. Custos | Modelo CAPEX/OPEX | Unidades, ano-base e fontes documentados |
| 6. Simulação | Comparação de alternativas | Resultados reproduzíveis e sensibilidade descrita |
| 7. MVP | Aplicação integrada | Testes, documentação e validação com usuários |

## Princípios de desenvolvimento

- Python com tipagem, testes automatizados e linting.
- Separação entre dados brutos, intermediários e processados.
- Dados brutos preservados e nunca sobrescritos por rotinas exploratórias.
- Metadados, fonte e data de coleta associados a cada camada.
- Unidades e sistemas de coordenadas explícitos.
- Métodos e premissas registrados antes de comparar resultados.
- Nenhuma fonte ou algoritmo será descrito como validado sem evidência.

## Governança e colaboração

O catálogo público deve refletir o estado real da investigação. Alterações metodológicas relevantes devem ser registradas em decisões de arquitetura (ADR) ou documentos equivalentes. A integração de novas camadas e alterações de schema deve ser revisada com os desenvolvedores e pesquisadores responsáveis.

## Estado atual

A estrutura inicial do repositório e do portal foi criada. O catálogo contém três fontes candidatas; a validação estrutural do YAML e os testes iniciais do pacote Python estão aprovados. A próxima tarefa técnica é reproduzir a consulta a uma camada da EPE e registrar a evidência na ficha da fonte.