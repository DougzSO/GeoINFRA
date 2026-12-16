# SP — benchmark dos critérios do preset Petrobras (lado GeoINFRA)

Data: 15/12/2026. Escopo: piloto SP, base SP-1c. Regra de confidencialidade (decisão do
responsável, 15/12/2026): os valores do estudo externo são **internos** e **não** constam
deste arquivo versionado. A comparação lado a lado, com a fonte de cada valor externo, está em
`data/private/sp/pilot-sp-benchmark-petrobras.md` (ignorado pelo Git). Aqui ficam os números do
GeoINFRA, reproduzíveis com `scripts/build_criteria_table.py` e `scripts/benchmark_sp_criteria.py`.

Mecanismo: ADR-0032. Base de oferta: ADR-0025. Distâncias em linha reta (km), oferta em
Mt CO₂/ano (cenários de classe C, não são medição nem fluxo).

## 1. Números do GeoINFRA

| # | Grandeza | Valor GeoINFRA | Fonte e escopo |
|---|---|---|---|
| 1 | km de coleta | **0 km** com o preset (0 usinas). Sem limiar de oferta, 103 usinas a <100 km: 3 755 km em linha reta somados (não é extensão de ramal; sem compartilhamento) | `scripts/benchmark_sp_criteria.py`, tabela SP-1c central |
| 2 | km de tronco GASBOL em SP | **545,9 km** | `data/networks/pilot_sp/summary.json` (`length_in_sp_km`, IPR CCUS camada 366, recorte em SP) |
| 3 | km de tronco OSBRA em SP | **333,6 km** | idem |
| 4 | oferta por tronco (<100 km, sem mínimo, central) | GASBOL **3,93 Mt/a** (66 usinas); OSBRA **2,79 Mt/a** (37) | tabela SP-1c, usina atribuída ao tronco mais próximo |
| 5 | oferta por tronco com o preset (>200 kt/a) | **0** nos dois (central); alto: GASBOL 0,20 e OSBRA 0,42 Mt/a | idem |
| 6 | oferta a menos de 200 km da REPLAN | **2,59 Mt/a** central (45 usinas); 2,18 baixo; 2,95 alto | tabela SP-1c, linha reta até o ponto da REPLAN |

Maior usina SP-1c: 163,3 / 194,2 / 221,4 kt/a (baixo, central, alto). Das 143 fontes com oferta,
132 têm distância (11 sem coordenadas, 4,9 % da oferta: fora do mapa).

## 2. Limiar ajustável (a menos de 100 km do tronco)

| Mínimo (kt/a) | Cenário | Usinas | Oferta (Mt/a) | km em linha reta |
|---|---|---|---|---|
| >200 (preset) | central | 0 | 0 | 0 |
| >200 (preset) | alto | 3 | 0,63 | 111 |
| >150 | central | 5 | 0,88 | 167 |
| >100 | central | 14 | 1,96 | 454 |
| >100 | alto | 28 | 3,72 | 1 030 |
| sem mínimo | central | 103 | 6,73 | 3 755 |

## 3. Base de inventário IPR (SP-1b `plants.csv`), só comparação rotulada

Usa CO₂ total do inventário (fermentação + cogeração), outra base (ADR-0025). Com o mesmo
preset: 55 usinas, 17,5 Mt/a, 1 997 km em linha reta; só fermentação: 37 usinas, 10,2 Mt/a.
Dentro de 200 km da REPLAN: 9,3 Mt/a (total) e 6,7 Mt/a (fermentação). Não é a base padrão.

## 4. Causas prováveis das diferenças (HIPÓTESES, não verificadas)

- H1. A oferta por tronco e a oferta a <200 km parecem corresponder a **todas** as fontes
  próximas, sem corte de 200 kt/a (item 4 e 6 acima ficam na mesma ordem de grandeza). Pode ser
  coincidência: a base do estudo externo é desconhecida (consulta `NOT_SENT`).
- H2. A base pode ser emissão bruta, etanol anidro e hidratado somados ou cogeração (ADR-0025);
  a base IPR dá 17,5 Mt/a, muito acima.
- H3. O km de coleta externo deve contar só ramais de um subconjunto e com trechos
  compartilhados; a soma em linha reta do GeoINFRA superestima. A rede compartilhada de SP-2
  tem 3 916 km para 131 fontes (todas, não um subconjunto) e não é comparável.
- H4. Extensão de tronco: o GeoINFRA mede o trecho **em SP** do traçado mapeado; a
  referência externa pode medir trecho até outro ponto de referência.
- H5. Distância "das faixas" pode ser por rota e não em linha reta.

Nada aqui valida a Petrobras nem o GeoINFRA: são duas leituras preliminares de bases diferentes.
