# Padrão do catálogo geoespacial

O catálogo canônico está em `site/data/catalog/sources.yaml`. Cada registro descreve uma fonte ou serviço; camadas distintas da mesma instituição podem ter registros separados.

A separação tipada Source → Layer/Dataset → Asset e o adaptador compatível com
o catálogo legado estão documentados em
[geospatial-asset-model.md](./geospatial-asset-model.md). As investigações
abertas são mantidas somente em
[pending-source-investigations.md](./pending-source-investigations.md).

## Campos estruturais mínimos

O validador em `src/geoinfra/catalog.py` exige somente `id`, `title`, `agency`,
`endpoint` e `status`. Os demais campos abaixo são opcionais; campos ausentes
não devem impedir a leitura de um registro.

| Campo | Descrição |
|---|---|
| `id` | Identificador estável do registro de fonte/portal ou camada, minúsculo e sem espaços; não é `asset_id`. |
| `record_kind` | Opcional: `source_portal` para portal/índice institucional; `layer_dataset` para camada/conjunto. Registros existentes sem o campo são tratados como camada/conjunto. |
| `map_display_id` | Opcional e único; liga uma camada à configuração de exibição existente no Explorador, sem substituir o ID da camada. |
| `title` | Nome legível da fonte/camada. |
| `agency` | Instituição responsável ou mantenedora declarada. |
| `modality` | Modal ou domínio de infraestrutura. |
| `service_type` | Tipo de serviço: ArcGIS REST, WFS, WMS, API REST, download etc. |
| `endpoint` | URL de acesso ao serviço ou página oficial. |
| `status` | Estado da avaliação. |
| `priority` | Prioridade de investigação. |
| `last_checked` | Data da última verificação, no formato AAAA-MM-DD. |
| `notes` | Observações e limitações conhecidas. |

## Metadados opcionais recomendados

| Campo | Descrição |
|---|---|
| `producer` / `publisher` | Produtor original e instituição que publica/hospeda o serviço; podem ser diferentes. |
| `source_role` | Papel da entrada, por exemplo, fonte primária, espelho, derivação ou índice de descoberta. |
| `publication_date` | Data de publicação/versão da fonte, quando confirmada; não substituir pela data de referência. |
| `publisher_metadata_modified` | Data de modificação exibida pelo portal/publicador; não prova atualização dos dados. |
| `reference_date` | Período ou versão efetivamente representada pelos dados. |
| `update_frequency` | Frequência documentada, sem inferi-la a partir de uma data de modificação. |
| `feature_count` / `record_count` | Contagem reproduzida, indicando em `test_evidence` filtro, versão e escopo; contagens filtradas não representam automaticamente o total da camada. |
| `identifier_fields` | Campos identificadores observados; não implica unicidade, estabilidade ou chave de integração. Registre verificações de nulos/duplicatas em `test_evidence` antes de usar um campo como chave. |

Os metadados opcionais continuam documentais. O validador verifica o vocabulário
de `record_kind` e a unicidade de `map_display_id`; não comprova a exatidão
técnica dos valores. Não tornar outros campos obrigatórios sem atualizar
carregador, testes e consumidores em conjunto.

## Estados padronizados

- `discovered`: descoberta, ainda sem teste de acesso.
- `accessible`: endpoint acessível, sem avaliação de conteúdo concluída.
- `tested`: consulta e estrutura testadas de forma reproduzível.
- `validated`: conteúdo, metadados e adequação ao uso pretendido avaliados.
- `unavailable`: indisponível na última verificação.
- `restricted`: há restrições de acesso, licença ou redistribuição.

O estado `validated` não significa automaticamente que a infraestrutura seja apropriada para transportar CO₂. A adequação de engenharia exige critérios específicos de fluido, material, pressão, integridade, operação e regulamentação.

## Dimensões independentes de maturidade

`status` mantém o vocabulário legado e resume o estágio geral do registro. Campos opcionais separam evidências que não devem ser inferidas umas das outras:

| Campo | Valores aceitos | Interpretação |
|---|---|---|
| `metadata_status` | `not_inspected`, `partially_inspected`, `inspected` | Inspeção dos metadados; não implica acesso ou qualidade. |
| `access_status` | `not_tested`, `service_tested`, `http_200`, `http_403` | Resultado de acesso observado. `service_tested` indica teste no nível do serviço, sem afirmar resposta idêntica de cada operação/camada. |
| `query_status` | `not_tested`, `service_sampled`, `feature_sampled`, `blocked` | Se uma consulta/amostra foi reproduzida; não representa cobertura exaustiva. |
| `integration_status` | `not_integrated`, `visual` | Uso visual no portal. Não implica validação de dados ou operação. |
| `content_validation_status` | `not_assessed`, `sample_reviewed`, `partial`, `validated` | Exame de conteúdo/atributos. Uma amostra examinada não equivale a validação integral. |
| `operational_validation_status` | `not_assessed`, `partial`, `validated` | Evidência de situação, capacidade e disponibilidade operacional para um uso declarado. |
| `test_evidence` | Texto ou `null` | Resultado reproduzível, escopo e limites do teste. |

Esses campos são opcionais para manter compatibilidade com registros existentes. Um HTTP 200 demonstra somente resposta à operação testada; uma camada exibida no mapa demonstra somente integração visual. Nenhum desses fatos confirma conectividade, capacidade, operação ou compatibilidade com CO₂.

## Regras

- Não inventar metadados ausentes: usar `null` ou registrar a lacuna em `notes`.
- Distinguir data da consulta de data de referência/atualização da base.
- Distinguir data de publicação do arquivo, data de referência e data de modificação
  dos metadados do publicador; uma não substitui a outra.
- Registrar CRS e tipo geométrico quando efetivamente verificados.
- Informar a licença ou indicar que não foi verificada. Termos gerais de um portal
  não comprovam, por si sós, a licença específica de cada arquivo/camada.
- Registrar separadamente espelhos e derivações, sem contabilizá-los como fontes
  produtoras independentes.
- Para arquivos compactados, registrar hash, integridade e componentes
  verificados. Não publicar relatórios derivados por feição quando a licença
  específica não autorizar claramente redistribuição/transformação.
- Não espelhar arquivos de terceiros sem verificar direitos de redistribuição.