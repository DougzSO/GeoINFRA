# Contrato de dados para redes multimodais

## Conceitos

- **Nó:** instalação, interseção validada, terminal, ponto de carga/descarga ou conexão entre modais.
- **Aresta:** segmento de infraestrutura que conecta dois nós identificados.
- **Transferência:** operação entre dois modais, representada por nós/arestas e custos/tempos próprios quando houver evidência.
- **Ativo:** infraestrutura física à qual um ou mais segmentos podem fazer referência.

## Campos mínimos propostos

### nodes.csv

`node_id`, `label`, `node_type`, `longitude`, `latitude`, `crs`, `source_id`, `source_feature_id`, `validation_status`.

### edges.csv

`edge_id`, `from_node`, `to_node`, `mode`, `directed`, `asset_id`, `source_id`, `source_feature_id`, `geometry_ref`, `length_value`, `length_unit`, `validation_status`.

Campos de peso para roteamento, como tempo, custo ou distância operacional, devem ser adicionados apenas quando sua unidade e método estiverem definidos. Não use distância euclidiana como substituto automático de conectividade.

## Topologia

1. Criar nós a partir de endpoints e pontos de conexão identificados na fonte ou validados por regra explícita.
2. Registrar tolerância espacial e procedimento de snapping, se utilizados.
3. Distinguir cruzamento geométrico de conexão operacional (por exemplo, uma ferrovia cruzando uma rodovia sem terminal/intercâmbio).
4. Representar direção, restrições e sentidos de operação explicitamente.
5. Manter IDs e geometria original para rastrear cada aresta até a fonte.
6. Modelar transferência modal como atividade/ligação própria, não como conexão implícita.

## Algoritmos

`src/geoinfra/network.py` fornece Dijkstra genérico sobre arestas com pesos não negativos e unidade/objetivo homogêneos. É uma função utilitária testada em grafo sintético; ainda não é roteador GIS, não faz snapping e não gera rotas sobre as geometrias reais.

## Aplicação no piloto

O Lote 8A aplicou o contrato ao Espírito Santo, somente para dutos com
extremidades declaradas: `src/geoinfra/pilot_network.py`,
`scripts/build_pilot_network.py` e
[ADR-0005](../decisions/ADR-0005-connectivity-rules.md). As arestas não têm
peso de roteamento.
