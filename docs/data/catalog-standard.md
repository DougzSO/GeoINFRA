# PadrÃ£o do catÃ¡logo geoespacial

O catÃ¡logo canÃ´nico estÃ¡ em `site/data/catalog/sources.yaml`. Cada registro descreve uma fonte ou serviÃ§o; camadas distintas da mesma instituiÃ§Ã£o podem ter registros separados.

## Campos mÃ­nimos

| Campo | DescriÃ§Ã£o |
|---|---|
| `id` | Identificador estÃ¡vel, minÃºsculo e sem espaÃ§os. |
| `title` | Nome legÃ­vel da fonte/camada. |
| `agency` | InstituiÃ§Ã£o responsÃ¡vel ou mantenedora declarada. |
| `modality` | Modal ou domÃ­nio de infraestrutura. |
| `service_type` | Tipo de serviÃ§o: ArcGIS REST, WFS, WMS, API REST, download etc. |
| `endpoint` | URL de acesso ao serviÃ§o ou pÃ¡gina oficial. |
| `status` | Estado da avaliaÃ§Ã£o. |
| `priority` | Prioridade de investigaÃ§Ã£o. |
| `last_checked` | Data da Ãºltima verificaÃ§Ã£o, no formato AAAA-MM-DD. |
| `notes` | ObservaÃ§Ãµes e limitaÃ§Ãµes conhecidas. |

## Estados padronizados

- `discovered`: descoberta, ainda sem teste de acesso.
- `accessible`: endpoint acessÃ­vel, sem avaliaÃ§Ã£o de conteÃºdo concluÃ­da.
- `tested`: consulta e estrutura testadas de forma reproduzÃ­vel.
- `validated`: conteÃºdo, metadados e adequaÃ§Ã£o ao uso pretendido avaliados.
- `unavailable`: indisponÃ­vel na Ãºltima verificaÃ§Ã£o.
- `restricted`: hÃ¡ restriÃ§Ãµes de acesso, licenÃ§a ou redistribuiÃ§Ã£o.

O estado `validated` nÃ£o significa automaticamente que a infraestrutura seja apropriada para transportar COâ‚‚. A adequaÃ§Ã£o de engenharia exige critÃ©rios especÃ­ficos de fluido, material, pressÃ£o, integridade, operaÃ§Ã£o e regulamentaÃ§Ã£o.

## Regras

- NÃ£o inventar metadados ausentes: usar `null` ou registrar a lacuna em `notes`.
- Distinguir data da consulta de data de referÃªncia/atualizaÃ§Ã£o da base.
- Registrar CRS e tipo geomÃ©trico quando efetivamente verificados.
- Informar a licenÃ§a ou indicar `not_assessed` atÃ© que seja investigada.
- NÃ£o espelhar arquivos de terceiros sem verificar direitos de redistribuiÃ§Ã£o.