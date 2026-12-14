# Registro de premissas técnico-econômicas

## Objetivo

Criar um registro auditável de parâmetros CAPEX/OPEX sem introduzir benchmarks não pesquisados.

## Campos mínimos

`parameter_id`, `name`, `value`, `unit`, `lower_bound`, `upper_bound`, `currency`, `reference_year`, `geography`, `technology`, `source_id`, `source_url`, `accessed_on`, `method`, `notes`, `status`.

## Regras

- Distinguir custo de equipamento, instalação, engenharia, contingência, operação, manutenção, energia, pessoal, tarifas e transferência.
- Distinguir valores totais, específicos por capacidade, específicos por distância e custos por massa transportada.
- Registrar moeda e ano-base; não comparar valores antes da normalização.
- Documentar fronteira do sistema, escala, utilização, vida útil e taxa de desconto quando aplicáveis.
- Manter limites/intervalos apenas quando a fonte ou método os sustentar.
- Distinguir custo publicado, estimativa própria, cotação, proxy e valor inferido.
- Não utilizar campos vazios como zero.

## Registros preenchidos (Lote 9, 13/12/2026)

- `data/assumptions/cost-assumptions.csv`: coeficientes e tarifas de transporte.
- `data/assumptions/parameter-register.csv`: fatores, taxa, vida útil e hipóteses.
- `data/assumptions/published-unit-costs.csv`: custos unitários publicados pela ZEP.

`checked` = conferido no texto do documento de origem. `extracted` = transcrito de
leitura automatizada da página, sem conferência no original; marca o resultado
como `unverified_parameter` e o exclui de comparações. `reference_year =
not_stated` = conferido no original que a fonte não informa o ano.
Os três valores de Stolaroff foram lidos no PDF original em 13/12/2026 (leitura
assistida por IA) e passaram a `checked`. Nenhum valor está
`approved` (revisão especializada pendente). Hipótese própria
(`source_id` iniciado por `geoinfra-hypothesis`) fica em `to_research`; o código
recusa marcá-la como `checked` ou `approved`.

## Dados sintéticos do LP (Lote 10A)

`data/lp/synthetic/network.json` traz ofertas, capacidades, custos e metas
inventados para testar o método (`synthetic_test`, `to_research`). Não entram nos
registros do TTEA e não descrevem o Espírito Santo.

## Referências

- `lit-mccollum-ogden-2006`: McCollum, D. L.; Ogden, J. M. *Techno-Economic Models
  for Carbon Dioxide Compression, Transport, and Storage*. UCD-ITS-RR-06-14, 2006.
  <https://itspubs.ucdavis.edu/download_pdf.php?id=1047> (US$ 2005).
- `lit-zep-2011`: Zero Emissions Platform. *The Costs of CO2 Transport*, 2011.
  <https://carbonmanagementeurope.org/document/the-costs-of-co2-transport/>
  (EUR, 2º trimestre de 2009; 8% a.a.; 40 anos).
- `lit-stolaroff-2021`: Stolaroff, J. K. et al. *Transport Cost for Carbon Removal
  Projects With Biomass and CO2 Storage*. Frontiers in Energy Research, 2021.
  <https://doi.org/10.3389/fenrg.2021.639943> (US$, ano-base não declarado).
