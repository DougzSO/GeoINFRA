# ADR-0030 — ES no portal: motor de triagem como demonstração rotulada

Data: 15/12/2026. Situação: **ACCEPTED** (liberação autorizada pelo responsável em
15/12/2026; falta checagem em navegador). Supera o [ADR-0010](ADR-0010-lote-10b-evidencias-primeiro.md)
**apenas** quanto à execução do motor de triagem do [ADR-0029](ADR-0029-motor-no-navegador-pyodide.md)
no portal. A execução do LP do ES continua `[BLOCKED]`.

Aceito pelo responsável em 27/12/2026; a conferência visual será feita ao final.

> **Nota (16/12/2026):** o [ADR-0036](ADR-0036-es-na-visao-dinamica.md) supera este quanto a
> "só a configuração a": o ES roda a–e na visão dinâmica. O aviso fixo permanece.

## Decisão

1. `data/pilots/es/pilot.yaml`: `run_in_portal: true`. O build compila `pilots/es.json`.
2. Novo campo de contrato `portal_engine` (`schemas/pilot.schema.json`): `allowed_configs` e
   `notice`. No ES: `allowed_configs: [a]` (uma rota por fonte) e aviso fixo
   "DEMONSTRAÇÃO HIPOTÉTICA" (oferta hipotética em um só nó, O3; corredores hipotéticos de
   índice de resistência; nem rota, nem custo de ativo real, nem viabilidade).
3. `geoinfra.engine.run` recusa configurações fora de `allowed_configs` e usa `allowed_configs`
   quando `configs` não é informado. O aviso entra em `portal_notice` e como primeiro item de
   `warnings` em todo resultado do ES. A página deve exibi-lo junto do resultado.
4. O LP do ES **não** muda: `runnable_pilot` ainda exige `routing_runs`, e
   `data/lp/es_candidate/manifest.json` segue bloqueado. O SP não recebe restrição (sem
   `portal_engine`), embora a configuração `b` seja lenta (ADR-0029).

## Por que só a configuração `a`

Com uma única fonte com oferta, a rede compartilhada (`b`) não acrescenta informação sobre a
rota independente e sugeriria uma otimização de rede que os dados não sustentam. `a` leva
≈ 0,1 s no Pyodide (Node).

## Verificação

- `tests/test_engine_parity.py`: casos `es-8E-a` e `es-8E-ab` (este só no harness, fora do
  portal) com diferença relativa ≤ 1e-9 contra o Python nativo.
- `tests/test_engine_wheel.py`: o ES executa só `a` por padrão, o aviso está presente e `a,b` é
  recusado. `tests/test_pilot_contract.py`: contrato do ES.
- Pyodide pelo caminho do portal: configuração padrão → `a: optimal`; `a,b` → recusado.

## Reversão

`run_in_portal: false` no `pilot.yaml` do ES e novo build; o worker volta a recusar o ES.
