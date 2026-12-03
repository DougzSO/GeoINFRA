+++
title = "Alternativas multimodais"
description = "Estrutura para comparar alternativas dutoviárias, rodoviárias, ferroviárias e aquaviárias."
kicker = "MÓDULO 03 · ALTERNATIVAS"
lead = "Representar os modais como alternativas conectadas por origens, destinos, terminais e pontos de transferência."
status = "ESTRUTURA CONCEITUAL · DADOS EM LEVANTAMENTO"
+++

## Modais considerados

A comparação deve considerar o transporte de CO₂ entre pontos de oferta, hubs, terminais, locais de uso e/ou armazenamento. Cada modal possui requisitos técnicos e operacionais próprios; a comparação deve ser feita em bases funcionais equivalentes.

| Modal | Elementos geográficos | Parâmetros operacionais a levantar |
|---|---|---|
| Dutoviário | Dutos, estações, terminais e interconexões | Diâmetro, pressão, capacidade, disponibilidade, distância e integridade |
| Rodoviário | Rede viária, acessos, restrições e pontos de carga/descarga | Tipo de veículo, capacidade, frequência, restrições de tráfego e transferência |
| Ferroviário | Linhas, pátios, terminais e conexões | Capacidade, composição, disponibilidade, bitola, operação e transbordo |
| Aquaviário | Hidrovias, portos, terminais e acessos | Calado, navegabilidade, capacidade, sazonalidade e transbordo |

## Cadeia logística multimodal

O modelo deverá representar uma sequência de etapas de transporte e transferência. A simples proximidade espacial entre duas infraestruturas não implica conectividade operacional. Terminais, acessos, capacidade de movimentação, compatibilidade do equipamento e restrições precisam ser caracterizados.

## Critérios de comparação

- Distância e tempo de transporte, quando houver dados confiáveis.
- Capacidade e escala de movimentação.
- Requisitos de acondicionamento, pressurização, compressão ou liquefação.
- Necessidade de terminais, armazenamento intermediário e transbordo.
- Disponibilidade operacional e resiliência da rota.
- CAPEX, OPEX, consumo energético, emissões e riscos.

## Baselines a construir

A equipe deverá definir cenários de referência com origem, destino, demanda, composição do fluido e horizonte temporal. As alternativas devem compartilhar as mesmas premissas de demanda e fronteiras de sistema para que os resultados sejam comparáveis.

**Nesta versão:** os modais estão estruturados conceitualmente. Nenhuma rota ou custo comparativo foi calculado.

<!-- GEOINFRA PHASE 3: MODAL READINESS MATRIX -->

## Matriz de maturidade das fontes por modal

A integração deve avançar por camadas auditáveis. A indicação de uma instituição é um ponto de partida para investigação, não uma confirmação de que todos os dados requeridos estejam disponíveis ou licenciados para redistribuição.

| Modal | Fontes prioritárias a investigar | Geometrias esperadas | Atributos críticos ainda a levantar |
|---|---|---|---|
| Dutoviário | EPE, ANP, INFRA S.A. | Linhas e pontos de instalações | Produto, diâmetro, pressão, capacidade, material, status e conexões |
| Rodoviário | DNIT/SNV, INFRA S.A. | Linhas e pontos de acesso | Classe, restrições, capacidade operacional, pedágios e acesso a terminais |
| Ferroviário | ANTT, INFRA S.A. | Linhas, pátios e terminais | Bitola, operador, situação operacional, capacidade e transbordo |
| Aquaviário | ANTAQ, DNIT e fontes hidroviárias | Eixos navegáveis, portos e terminais | Condições de navegação, sazonalidade, calado, capacidade e operação |

## Regras para comparar modais

1. Adotar a mesma origem, destino, demanda, composição do fluido e período de análise.
2. Distinguir distância geométrica de distância operacional pela rede.
3. Representar explicitamente terminais, armazenagem, acondicionamento e transbordos.
4. Não conectar redes apenas por proximidade espacial: exigir regra e evidência de conexão.
5. Registrar dados ausentes e premissas por modal em vez de preencher lacunas silenciosamente.
