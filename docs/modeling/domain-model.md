# Modelo de domínio e contratos de dados

## Objetivo

Definir estruturas estáveis para que o levantamento de fontes, a preparação de redes e a futura simulação usem conceitos consistentes. Este documento não estabelece parâmetros físicos ou econômicos.

## Entidades centrais

| Entidade | Função | Identificador recomendado |
|---|---|---|
| Source | Serviço, camada, arquivo ou publicação de origem | `source_id` |
| Asset | Ativo físico observado na fonte (duto, trecho rodoviário, ferrovia, terminal) | `asset_id` |
| NetworkNode | Ponto de conexão, origem, destino ou transferência explicitamente identificado | `node_id` |
| NetworkEdge | Ligação direcionada ou não direcionada entre nós | `edge_id` |
| FluidStream | Corrente de CO2 com composição e estado por especificar | `fluid_id` |
| Scenario | Conjunto versionado de origem, destino, corrente, vazão, modais e restrições | `scenario_id` |
| ParameterRecord | Valor técnico/econômico com unidade, escopo e evidência | `parameter_id` |
| RouteResult | Resultado de algoritmo, acompanhado de objetivo, rede e versão | `route_result_id` |
| CostEstimate | Estimativa CAPEX/OPEX com método, fronteira e incerteza | `cost_estimate_id` |

## Regras transversais

1. IDs são estáveis e não dependem do nome exibido.
2. Valores quantitativos sempre carregam unidade e contexto.
3. Parâmetros usados em cálculos precisam de `source_id`, data de acesso, ano de referência e escopo.
4. Geometrias preservam CRS, fonte, identificador original e histórico de transformação.
5. Uma proximidade geométrica não prova conexão física ou operacional.
6. Um ativo de gás natural não pode ser classificado como apto a CO2 apenas por atributos cartográficos.
7. Dados desconhecidos permanecem nulos ou explicitamente pendentes; não são preenchidos por estimativas silenciosas.

## Separação entre estado de dado e resultado de engenharia

O catálogo de fontes usa estados de descoberta/acesso/inspeção/validação. A avaliação de aptidão de ativos é outro processo, que requer documentação, critérios técnicos, inspeção e validação por profissionais competentes.
