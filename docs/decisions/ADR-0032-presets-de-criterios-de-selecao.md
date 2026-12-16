# ADR-0032 — Presets de critérios de seleção de fontes

Data: 15/12/2026. Situação: **ACCEPTED** (pedido do responsável do projeto, 15/12/2026).

## Decisão

1. `criteria_presets` do `pilot.yaml` ganham regras tipadas (schema): `min_supply_kt_per_year`,
   `max_distance_to_right_of_way_km`, `max_distance_to_destination_km`, `trunks`, `destinations`.
   Todas opcionais; regra ausente = desligada.
2. Comparações **estritas** ("mais de", "menos de"), como no material de origem do preset.
3. Distância = **linha reta** até o tronco mapeado. Não prova conexão, faixa disponível nem
   reuso para CO₂ (ADR-0024). Fonte sem distância é excluída e contada, nunca tratada como zero.
4. O preset **filtra** a tabela SP-1c (`site/static/modelar/engine/criteria/sp.json`, gerada por
   `scripts/build_criteria_table.py`); não alimenta o motor nem calcula rota, custo ou viabilidade.
   Implementação espelhada: `src/geoinfra/criteria.py` e `selectByCriteria` em
   `modelar-dynamic-core.js` (testes nos dois lados).
5. Preset `petrobras-criteria` (origem HIPÓTESE, ADR-0025): mais de 200 kt/a, menos de 100 km de
   GASBOL ou OSBRA, destino REPLAN. Limiares editáveis na interface (rótulo "Personalizado").

## Consequências

Com a base SP-1c o preset seleciona zero usinas no cenário central; no cenário alto (maior
usina 221,4 kt/a) seleciona 3. A interface mostra o resultado e a explicação, sem tratá-lo como erro.
