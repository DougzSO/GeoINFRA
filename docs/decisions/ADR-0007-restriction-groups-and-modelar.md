# ADR-0007 — Grupos de restrição, classificação de triagem e aba Modelar

- Data: 2026-12-13
- Estado: aceito para triagem (Lote 8C); revê a
  [ADR-0006](ADR-0006-hypothetical-corridors.md)

## Contexto

Os corredores do Lote 8B tratavam restrições de forma binária, sem APP, uso do
solo detalhado, mineração, relevo ou classificação dos resultados. A
publicação no portal exigia rever isso.

## Decisão

### Separação no portal

**Explorar** consulta e visualiza bases institucionais. **Modelar** reúne estudos,
cenários e resultados de modelos. Corredores hipotéticos só aparecem em Modelar.

### Quatro grupos de critérios

| Grupo | Tratamento | Conteúdo |
|---|---|---|
| A — exclusão obrigatória | bloqueado | UC de proteção integral (parque, reserva biológica, estação ecológica) e RPPN (Lei 9.985/2000, arts. 7 §1 e 21) |
| B — forte restrição | bloqueado por padrão; penalidade alta em `S_perm` | terras indígenas, quilombos, monumento natural e refúgio de vida silvestre, manguezal, sítios arqueológicos e cavernas cadastrados |
| C — penalidade | peso exploratório | demais UC, zonas de amortecimento, assentamentos, uso do solo, travessias, mineração, relevo, risco, declividade |
| D — desconhecido | penalidade e sinalização | uso do solo não mapeado |

A aplicação do grupo A é uma regra de triagem conservadora com base no regime de
uso dessas categorias; não substitui parecer jurídico. A escala das camadas não
permite afirmar o limite legal exato.

APP não entra na superfície de resistência: a camada disponível é o CAR,
autodeclarado e restrito a imóveis cadastrados. Ela é medida ao longo de cada
traçado. A intervenção em APP é admitida para utilidade pública (Lei
12.651/2012, art. 8), o que inclui infraestrutura de transporte.

Não há limite universal de declividade, geotecnia ou travessia: as classes são
penalidades.

### Classificação

Implementada em `geoinfra.screening`, nesta ordem de precedência:

1. `REJECTED`: cruza o grupo A.
2. `INSUFFICIENT_DATA`: mais de 5% do traçado sem uso do solo mapeado.
3. `RESTRICTED`: cruza o grupo B, passa a 5 km ou menos de terra indígena ou
   quilombo, ou cruza concessão de lavra ou licenciamento mineral.
4. `SCREENING_PASS`: nenhum critério avaliado disparou. **Não significa
   viabilidade.**

O limite de 5% e os pesos são escolhas do projeto, sem calibração.

A distância de 5 km é a do Anexo da Lei 15.190/2025 para implantação de dutos
fora do bioma Amazônia. Na lei, ela é um gatilho de manifestação da autoridade
envolvida (art. 43), aplicável a terras indígenas homologadas e áreas
quilombolas tituladas; a triagem a aplica a todos os polígonos das camadas, o
que é mais conservador. Há ações no STF contra a lei, e a Portaria
Interministerial 60/2015 usava 3 km.

### Cenários

`S_dist`, `S_base`, `S_amb`, `S_coloc`, `S_afast` (penaliza o entorno de 5 km de
terras indígenas e quilombos) e `S_perm`, definidos em `parameters.json`.
O índice de resistência é adimensional e não é custo nem LCOT. Nenhuma
alternativa é descartada por ser mais longa nem escolhida por ser mais curta.

## Consequências

- Os resultados do Lote 8B ficam congelados em
  `data/networks/pilot_es_hypothetical/baseline_8B/` para comparação.
- Restritos e rejeitados permanecem disponíveis para auditoria.
- Lacunas (FUNAI, MapBiomas, geotecnia, fundiário, mar) estão em
  `layers_inventory.csv`.
- Licenças das camadas do GeoBases-ES não foram verificadas; o portal publica
  apenas derivados simplificados com atribuição.
