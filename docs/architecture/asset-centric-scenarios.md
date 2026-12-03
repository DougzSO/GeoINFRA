# Arquitetura orientada a ativos geográficos e cenários

## Decisão proposta

O GeoINFRA deve evoluir de um formulário baseado principalmente em coordenadas
livres para um fluxo **asset-first**: a origem e o destino são selecionados, sempre
que possível, a partir de ativos geográficos catalogados. A seleção manual de um
ponto permanece como alternativa para instalações ainda não cadastradas ou
localizações hipotéticas.

## Entidades distintas

| Entidade | Significado | Exemplos |
|---|---|---|
| Asset | Ativo físico/geográfico identificado | poço, campo, refinaria, planta, terminal |
| Source candidate | Ativo/instalação que pode fornecer uma corrente de CO2 | refinaria, petroquímica, processamento, planta industrial |
| Sink candidate | Local potencial de destino/armazenamento/utilização | instalação industrial, local de armazenamento caracterizado |
| Transfer node | Ponto de transferência entre modais | terminal, estação, pátio, porto |
| Network edge | Segmento de uma rede linear | trecho dutoviário, rodoviário, ferroviário, hidroviário |
| Scenario | Definição do problema logístico | corrente, origem, destino, vazão, restrições |
| Run | Registro de uma execução de método/modelo | algoritmo, versão, parâmetros, data |
| Result | Saídas da execução | rota GeoJSON, métricas, custos, avisos |

## Modelo mínimo de um ativo

Cada registro de ativo deverá carregar, quando disponível:

- `asset_id`: identificador estável no GeoINFRA;
- `asset_type`: tipo normalizado (well, field, refinery, processing_plant,
  petrochemical_plant, ethanol_plant, terminal, storage_site etc.);
- `source_id`: identificador da fonte no catálogo;
- `source_layer_id`: camada original;
- `source_feature_id`: identificador da feição na fonte;
- `name` e atributos originais preservados;
- `geometry` ou referência à feição, com CRS explícito;
- `operational_status` e `status_reference_date`, quando existentes;
- `potential_roles`: source_candidate, sink_candidate, transfer_node ou context;
- `evidence` e limitações.

Os papéis são classificações de triagem, não prova de aptidão. Por exemplo, uma
refinaria é candidata a fonte industrial, mas a existência, composição e vazão
de uma corrente de CO2 precisam ser verificadas. Um poço ANP classificado como
injetor não é automaticamente um sumidouro de CO2.

## Como o cenário deve referenciar ativos

A próxima evolução do schema de cenário deverá aceitar:

- `origin.asset_id` e `destination.asset_id`;
- `origin.source_ref` e `destination.source_ref`;
- snapshot da localização usada na execução (para reprodutibilidade);
- referência ao atributo que fundamenta o papel do ativo;
- alternativa manual com ponto e descrição, identificada como `manual`/`hypothetical`.

A coordenada não deve ser a identidade principal do ativo. O `asset_id` e a
referência à feição de origem permitem rastrear atualizações e mudanças na base.

## Fluxo de uso proposto

1. Ativar as camadas de ativos no explorador.
2. Pesquisar ou selecionar uma feição no mapa.
3. Consultar atributos, situação e fonte.
4. Classificar o papel no cenário (origem, destino ou transferência), mantendo
   explícita a incerteza da classificação.
5. Criar cenário com referências aos ativos selecionados.
6. Validar dados e evidências.
7. Executar um método posteriormente; produzir uma `Run` e seus `Results`.
8. Exibir no mapa apenas o cenário/execução selecionado, não todas as rotas
   históricas simultaneamente.

## Regras de visualização e volume

- Camadas físicas independentes das camadas de cenários e resultados.
- Carregamento sob demanda e filtros por tipo/situação/operador/região.
- Um cenário ativo por vez por padrão.
- Comparação simultânea limitada a poucas alternativas selecionadas.
- Agrupamento/cluster de pontos em escalas pequenas.
- Simplificação somente para visualização, preservando a geometria de análise.
- Resultados de execução versionados separadamente do cenário original.

## Relação com o foco do projeto

O objetivo é transportar correntes de CO2 contaminado, não mapear poços por si só.
As origens preferenciais serão instalações com correntes de CO2 identificadas
(captura/condicionamento), enquanto destinos podem incluir armazenamento
geológico caracterizado ou utilização industrial. O inventário ANP de poços e
campos é informação de contexto e pode apoiar a identificação de ativos de E&P,
mas sua função como origem/destino depende de evidência específica.
