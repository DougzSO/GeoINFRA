+++
title = "Custos e cenários"
description = "Estrutura para estimar CAPEX e OPEX e comparar alternativas logísticas sob premissas explícitas."
kicker = "MÓDULO 06 · ANÁLISE TÉCNICO-ECONÔMICA"
lead = "Organizar bases de referência, itens de custo, horizontes e cenários sem antecipar coeficientes ainda não validados."
status = "BASE DE REFERÊNCIA A CONSTRUIR"
+++

## Estrutura de custos

A estimativa deve separar implantação, operação, manutenção, reposição, terminais e transferência. As fronteiras do sistema e a unidade funcional precisam ser comuns entre alternativas.

| Componente | CAPEX — itens a investigar | OPEX — itens a investigar |
|---|---|---|
| Dutoviário | Tubulação, direito de passagem, obras, estações, válvulas e terminais | Energia, inspeção, manutenção, operação e integridade |
| Rodoviário | Veículos/equipamentos, instalações e terminais | Combustível/energia, equipe, manutenção, pedágio e operação |
| Ferroviário | Vagões, terminais, pátios e equipamentos | Tração, pessoal, manutenção, tarifas e movimentação |
| Aquaviário | Embarcações, terminais, equipamentos e armazenagem | Combustível/energia, tripulação, manutenção, taxas e movimentação |
| Transferência | Sistemas de carga/descarga, conexões e armazenagem intermediária | Energia, perdas operacionais, pessoal e manutenção |

## Base técnico-econômica

Cada parâmetro deve ter valor, unidade, moeda, ano-base, região, escala, fonte, método de atualização, faixa de incerteza e condição de aplicabilidade. Custos de fontes distintas precisam ser normalizados antes da comparação.

## Cenários iniciais

O primeiro conjunto de cenários deverá priorizar o transporte dutoviário de CO₂ com contaminantes, incluindo condições de fase gasosa e densa conforme as premissas técnicas aprovadas. Cenários multimodais serão incorporados para comparar alternativas equivalentes.

## Indicadores a especificar

- CAPEX total e por unidade de capacidade.
- OPEX anual e por unidade transportada.
- Custo nivelado de transporte, caso a equipe aprove fronteiras e metodologia.
- Consumo energético e emissões operacionais.
- Utilização da capacidade e sensibilidade à demanda.
- Custo total em horizonte definido e taxa de desconto documentada.

## Análise de incerteza

As incertezas podem envolver demanda, distância, custos unitários, energia, disponibilidade, prazo de implantação e fatores de operação. A escolha entre cenários determinísticos, análise de sensibilidade, Monte Carlo ou outras técnicas deve ser justificada pelo tipo e pela qualidade dos dados.

**Regra:** não publicar valores de CAPEX/OPEX como benchmarks do projeto sem referência verificável, ano-base e escopo comparável.

<!-- GEOINFRA PHASE 3: ECONOMIC DATA CONTRACT -->

## Registro mínimo de premissas econômicas

Cada item de custo precisa ser comparável e rastreável. O valor isolado, sem ano-base, unidade, região e fronteira de escopo, não deve ser utilizado como benchmark.

| Campo | Requisito de registro |
|---|---|
| Identificação | ID, descrição do componente e modal |
| Valor e unidade | Valor original, unidade física e moeda |
| Referência temporal | Ano-base, data de publicação e horizonte |
| Escopo | Capacidade, distância, vazão, localização e fronteiras incluídas |
| Fonte | Documento, tabela/página, URL e instituição |
| Normalização | Índice, taxa de câmbio, inflação e data de conversão, quando aplicável |
| Incerteza | Faixa, distribuição ou justificativa para valor pontual |
| Aplicabilidade | Condições em que o parâmetro pode ser utilizado |

## Perguntas econômicas prioritárias

- A comparação será expressa em custo por tonelada transportada, por tonelada-quilômetro ou outra unidade funcional?
- Qual horizonte de implantação e operação será considerado?
- Como serão tratados utilização da capacidade, sazonalidade e crescimento de demanda?
- Quais itens de terminais, armazenamento, compressão, bombeamento e transbordo entram em cada alternativa?
- Como serão normalizados valores de diferentes regiões, moedas e anos-base?
- A equipe pretende comparar custo nivelado, valor presente, custo anual equivalente ou mais de uma métrica?

**Estado:** estrutura de dados definida em nível conceitual; valores de CAPEX/OPEX e método de normalização ainda pendentes de fontes e aprovação.
