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

Os CSVs em `data/assumptions/` são templates sem valores preenchidos.
