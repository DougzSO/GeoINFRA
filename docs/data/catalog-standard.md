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

## Regras

- Não inventar metadados ausentes: usar `null` ou registrar a lacuna em `notes`.
- Distinguir data da consulta de data de referência/atualização da base.
- Registrar CRS e tipo geométrico quando efetivamente verificados.
- Informar a licença ou indicar `not_assessed` até que seja investigada.
- Não espelhar arquivos de terceiros sem verificar direitos de redistribuição.