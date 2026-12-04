# Padrão do catálogo geoespacial

O catálogo canônico está em `site/data/catalog/sources.yaml`. Cada registro descreve uma fonte ou serviço; camadas distintas da mesma instituição podem ter registros separados.

## Campos mínimos

| Campo | Descrição |
|---|---|
| `id` | Identificador estável, minúsculo e sem espaços. |
| `title` | Nome legível da fonte/camada. |
| `agency` | Instituição responsável ou mantenedora declarada. |
| `modality` | Modal ou domínio de infraestrutura. |
| `service_type` | Tipo de serviço: ArcGIS REST, WFS, WMS, API REST, download etc. |
| `endpoint` | URL de acesso ao serviço ou página oficial. |
| `status` | Estado da avaliação. |
| `priority` | Prioridade de investigação. |
| `last_checked` | Data da última verificação, no formato AAAA-MM-DD. |
| `notes` | Observações e limitações conhecidas. |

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
- Registrar CRS e tipo geométrico quando efetivamente verificados.
- Informar a licença ou indicar `not_assessed` até que seja investigada.
- Não espelhar arquivos de terceiros sem verificar direitos de redistribuição.