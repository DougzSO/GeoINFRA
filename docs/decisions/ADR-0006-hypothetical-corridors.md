# ADR-0006 — Corredores hipotéticos por menor custo

- Data: 2026-12-13
- Estado: revisto pela [ADR-0007](ADR-0007-restriction-groups-and-modelar.md) (Lote 8C)

## Contexto

Nenhum emissor nem campo do piloto tem conexão documentada com um duto
([ADR-0005](ADR-0005-connectivity-rules.md)). Para comparar traçados possíveis é
preciso gerar alternativas, sem confundi-las com infraestrutura.

## Decisão

1. Corredores ficam em `data/networks/pilot_es_hypothetical/`, com prefixo
   `HYP-` e `status=HYPOTHETICAL`. Nunca entram em `nodes.csv` ou `edges.csv`.
2. Grade de 250 m em EPSG:31984, só na área terrestre do Espírito Santo.
3. Caminho de menor custo com oito vizinhos (Dijkstra, `geoinfra.least_cost`),
   sem dependência nova. O custo é um multiplicador adimensional por célula.
4. Pesos e classes são **hipóteses de cenário**, registradas em
   `parameters.json`; não vêm de norma, literatura ou custo observado.
5. Quatro cenários para sensibilidade: `S_dist` (só exclusões), `S_base`,
   `S_amb` (penalidades ambientais triplicadas) e `S_coloc` (preferência por
   faixas de dutos, rodovias e ferrovias).
6. Nenhum CAPEX, OPEX, capacidade, diâmetro ou viabilidade é atribuído antes do
   TTEA implementado e validado.

## Classes

| Classe | Tratamento | Observação |
|---|---|---|
| UC de proteção integral e RPPN | exclusão | Lei 9.985/2000 restringe o uso; a exclusão total é escolha de triagem |
| Terras indígenas | exclusão | Escolha de triagem; não é parecer jurídico |
| Territórios quilombolas delimitados | exclusão | Escolha de triagem; não é proibição legal verificada |
| Área marítima e fora do estado | fora do domínio | Sem informação suficiente para rotear no mar |
| APA e demais UC de uso sustentável | penalidade | |
| Áreas urbanizadas | penalidade | Densa maior que as demais |
| Massas d'água e travessia de drenagem | penalidade | |
| Declividade ≥ 8%, 15% e 30% | penalidade | Modelo de superfície, médias em 120 m |
| Vegetação nativa, APP, cavernas, assentamentos, mineração, fundiário, geotecnia, zonas de amortecimento | informação insuficiente | Não entram no custo |

## Consequências

- Um traçado evita só o que está nas camadas; ausência de penalidade não indica
  ausência de restrição.
- Comprimentos dependem da grade: com células de 500 m variam de −14% a +3% em
  relação a 250 m, sem mudança de destino.
- Mudar pesos muda rotas. Os resultados servem para comparar hipóteses, não para
  escolher um traçado.
