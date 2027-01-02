# M7: curvas de custo e sensibilidade

> Gerado por `scripts/build_sensitivity.py`. Não editar à mão: rode o script de novo.
> Custos de literatura estrangeira, parciais. Não são custos brasileiros validados.

Valores em USD de 2024 por tonelada de CO₂. Vazões, distâncias e casos de referência são escolhas ilustrativas deste relatório.

**Os modais não têm o mesmo escopo.** O duto não inclui compressão nem condicionamento. Caminhão, ferrovia e navio incluem liquefação, mas não terminais, e nenhum inclui condicionamento. A comparação entre modais é indicativa.

## Curvas

![LCOT por distância, 0,2 Mt/ano](curvas-200kt.svg)

![LCOT por distância, 1,0 Mt/ano](curvas-1000kt.svg)

![LCOT por distância, 3,0 Mt/ano](curvas-3000kt.svg)

## Distâncias de equilíbrio

Interpoladas numa grade de 20 km. Um par que não aparece não se cruza entre 20 e 800 km.

| Vazão (Mt/ano) | Mais barato abaixo | Mais barato acima | km | Fora do domínio |
|---|---|---|---|---|
| 0,2 | duto | caminhão | 66 | sim |
| 0,2 | duto | ferrovia | 53 | sim |
| 0,2 | duto | navio | 73 | sim |
| 0,2 | caminhão | ferrovia | 30 | não |
| 0,2 | caminhão | navio | 82 | sim |
| 0,2 | ferrovia | navio | 170 | sim |
| 1,0 | duto | ferrovia | 208 | não |
| 1,0 | duto | navio | 191 | sim |
| 1,0 | caminhão | ferrovia | 30 | não |
| 1,0 | caminhão | navio | 82 | sim |
| 1,0 | ferrovia | navio | 170 | sim |
| 3,0 | duto | navio | 378 | não |
| 3,0 | caminhão | ferrovia | 30 | não |
| 3,0 | caminhão | navio | 82 | sim |
| 3,0 | ferrovia | navio | 170 | sim |

## Sensibilidade (um fator por vez)

### Duto, 1,0 Mt/ano, 100 km: base 9,68

| Fator | Extremo baixo | Extremo alto | Amplitude | Origem da faixa |
|---|---|---|---|---|
| linha de CAPEX do duto | 5,44 | 15,95 | 10,52 | McCollum e Ogden (2006), linhas baixa e alta (envelope de estudos) |
| fator de terreno (PIPE-FT) | 8,80 | 11,44 | 2,64 | HIPÓTESE registrada, 1,0 a 1,3 |
| vazão (cenários de oferta) | 10,84 | 8,89 | 1,94 | SP-1c/SP-2, razão baixo/central e alto/central do total de SP |

![tornado](tornado-pipeline-1000kt-100km.svg)

### Caminhão, 1,0 Mt/ano, 100 km: base 22,10

| Fator | Extremo baixo | Extremo alto | Amplitude | Origem da faixa |
|---|---|---|---|---|
| liquefação na cadeia | 14,21 | 22,10 | 7,89 | ADR-0038: opção com e sem liquefação |
| vazão (cenários de oferta) | 22,10 | 22,10 | 0,00 | SP-1c/SP-2, razão baixo/central e alto/central do total de SP |

![tornado](tornado-road-1000kt-100km.svg)

### Ferrovia, 1,0 Mt/ano, 100 km: base 16,08

| Fator | Extremo baixo | Extremo alto | Amplitude | Origem da faixa |
|---|---|---|---|---|
| liquefação na cadeia | 8,19 | 16,08 | 7,89 | ADR-0038: opção com e sem liquefação |
| vazão (cenários de oferta) | 16,08 | 16,08 | 0,00 | SP-1c/SP-2, razão baixo/central e alto/central do total de SP |

![tornado](tornado-rail-1000kt-100km.svg)

### Duto, 1,0 Mt/ano, 300 km: base 33,51

| Fator | Extremo baixo | Extremo alto | Amplitude | Origem da faixa |
|---|---|---|---|---|
| linha de CAPEX do duto | 17,42 | 55,21 | 37,79 | McCollum e Ogden (2006), linhas baixa e alta (envelope de estudos) |
| fator de terreno (PIPE-FT) | 30,47 | 39,61 | 9,14 | HIPÓTESE registrada, 1,0 a 1,3 |
| vazão (cenários de oferta) | 37,51 | 30,78 | 6,73 | SP-1c/SP-2, razão baixo/central e alto/central do total de SP |

![tornado](tornado-pipeline-1000kt-300km.svg)

### Caminhão, 1,0 Mt/ano, 300 km: base 50,51

| Fator | Extremo baixo | Extremo alto | Amplitude | Origem da faixa |
|---|---|---|---|---|
| liquefação na cadeia | 42,62 | 50,51 | 7,89 | ADR-0038: opção com e sem liquefação |
| vazão (cenários de oferta) | 50,51 | 50,51 | 0,00 | SP-1c/SP-2, razão baixo/central e alto/central do total de SP |

![tornado](tornado-road-1000kt-300km.svg)

### Ferrovia, 1,0 Mt/ano, 300 km: base 27,34

| Fator | Extremo baixo | Extremo alto | Amplitude | Origem da faixa |
|---|---|---|---|---|
| liquefação na cadeia | 19,45 | 27,34 | 7,89 | ADR-0038: opção com e sem liquefação |
| vazão (cenários de oferta) | 27,34 | 27,34 | 0,00 | SP-1c/SP-2, razão baixo/central e alto/central do total de SP |

![tornado](tornado-rail-1000kt-300km.svg)

### Duto, 3,0 Mt/ano, 100 km: base 4,74

| Fator | Extremo baixo | Extremo alto | Amplitude | Origem da faixa |
|---|---|---|---|---|
| linha de CAPEX do duto | 2,66 | 9,21 | 6,55 | McCollum e Ogden (2006), linhas baixa e alta (envelope de estudos) |
| fator de terreno (PIPE-FT) | 4,31 | 5,60 | 1,29 | HIPÓTESE registrada, 1,0 a 1,3 |
| vazão (cenários de oferta) | 5,31 | 4,36 | 0,95 | SP-1c/SP-2, razão baixo/central e alto/central do total de SP |

![tornado](tornado-pipeline-3000kt-100km.svg)

### Caminhão, 3,0 Mt/ano, 100 km: base 22,10

| Fator | Extremo baixo | Extremo alto | Amplitude | Origem da faixa |
|---|---|---|---|---|
| liquefação na cadeia | 14,21 | 22,10 | 7,89 | ADR-0038: opção com e sem liquefação |
| vazão (cenários de oferta) | 22,10 | 22,10 | 0,00 | SP-1c/SP-2, razão baixo/central e alto/central do total de SP |

![tornado](tornado-road-3000kt-100km.svg)

### Ferrovia, 3,0 Mt/ano, 100 km: base 16,08

| Fator | Extremo baixo | Extremo alto | Amplitude | Origem da faixa |
|---|---|---|---|---|
| liquefação na cadeia | 8,19 | 16,08 | 7,89 | ADR-0038: opção com e sem liquefação |
| vazão (cenários de oferta) | 16,08 | 16,08 | 0,00 | SP-1c/SP-2, razão baixo/central e alto/central do total de SP |

![tornado](tornado-rail-3000kt-100km.svg)

### Duto, 3,0 Mt/ano, 300 km: base 16,41

| Fator | Extremo baixo | Extremo alto | Amplitude | Origem da faixa |
|---|---|---|---|---|
| linha de CAPEX do duto | 8,53 | 31,88 | 23,35 | McCollum e Ogden (2006), linhas baixa e alta (envelope de estudos) |
| fator de terreno (PIPE-FT) | 14,92 | 19,39 | 4,48 | HIPÓTESE registrada, 1,0 a 1,3 |
| vazão (cenários de oferta) | 18,37 | 15,07 | 3,30 | SP-1c/SP-2, razão baixo/central e alto/central do total de SP |

![tornado](tornado-pipeline-3000kt-300km.svg)

### Caminhão, 3,0 Mt/ano, 300 km: base 50,51

| Fator | Extremo baixo | Extremo alto | Amplitude | Origem da faixa |
|---|---|---|---|---|
| liquefação na cadeia | 42,62 | 50,51 | 7,89 | ADR-0038: opção com e sem liquefação |
| vazão (cenários de oferta) | 50,51 | 50,51 | 0,00 | SP-1c/SP-2, razão baixo/central e alto/central do total de SP |

![tornado](tornado-road-3000kt-300km.svg)

### Ferrovia, 3,0 Mt/ano, 300 km: base 27,34

| Fator | Extremo baixo | Extremo alto | Amplitude | Origem da faixa |
|---|---|---|---|---|
| liquefação na cadeia | 19,45 | 27,34 | 7,89 | ADR-0038: opção com e sem liquefação |
| vazão (cenários de oferta) | 27,34 | 27,34 | 0,00 | SP-1c/SP-2, razão baixo/central e alto/central do total de SP |

![tornado](tornado-rail-3000kt-300km.svg)

## Referência brasileira de gasoduto (comparação, fora do tornado)

US$ 79,67 por metro-polegada (ANP, Nota Técnica 015/2019-SIM, jul/2019, 11 gasodutos, desvio-padrão 28,16), corrigido para 2024 pelo CPI dos EUA. É custo **declarado de gasoduto**, não de duto de CO₂ em fase densa, e não é fator de localização. O diâmetro não tem valor padrão: a grade abaixo é ilustrativa, não dimensionamento. A faixa é mais ou menos um desvio-padrão da fonte, não um intervalo de confiança. O custo por km do modelo é o de 100 km, em USD de 2024.

| Vazão (Mt/ano) | Diâmetro (pol) | Referência (mil USD/km) | Faixa ±1 desvio | Modelo baixo / central / alto (mil USD/km) | Razão ao central | LCOT se fosse a referência (USD/t) |
|---|---|---|---|---|---|---|
| 0,2 | 6 | 587 | 379 a 794 | 177 / 315 / 408 | 1,86 | 51,32 (central 27,57) |
| 0,2 | 8 | 782 | 506 a 1.058 | 177 / 315 / 408 | 2,48 | 68,43 (central 27,57) |
| 0,2 | 12 | 1.173 | 758 a 1.588 | 177 / 315 / 408 | 3,72 | 102,64 (central 27,57) |
| 0,2 | 16 | 1.564 | 1.011 a 2.117 | 177 / 315 / 408 | 4,96 | 136,86 (central 27,57) |
| 1,0 | 6 | 587 | 379 a 794 | 311 / 553 / 912 | 1,06 | 10,26 (central 9,68) |
| 1,0 | 8 | 782 | 506 a 1.058 | 311 / 553 / 912 | 1,41 | 13,69 (central 9,68) |
| 1,0 | 12 | 1.173 | 758 a 1.588 | 311 / 553 / 912 | 2,12 | 20,53 (central 9,68) |
| 1,0 | 16 | 1.564 | 1.011 a 2.117 | 311 / 553 / 912 | 2,83 | 27,37 (central 9,68) |
| 3,0 | 6 | 587 | 379 a 794 | 456 / 813 / 1.579 | 0,72 | 3,42 (central 4,74) |
| 3,0 | 8 | 782 | 506 a 1.058 | 456 / 813 / 1.579 | 0,96 | 4,56 (central 4,74) |
| 3,0 | 12 | 1.173 | 758 a 1.588 | 456 / 813 / 1.579 | 1,44 | 6,84 (central 4,74) |
| 3,0 | 16 | 1.564 | 1.011 a 2.117 | 456 / 813 / 1.579 | 1,92 | 9,12 (central 4,74) |

O diâmetro em que a referência brasileira custa por km o mesmo que o modelo central é o **diâmetro equivalente**: 0,2 Mt/ano, 3,2 pol; 1,0 Mt/ano, 5,7 pol; 3,0 Mt/ano, 8,3 pol. Um diâmetro real de duto de CO₂ acima desse valor põe a referência acima do modelo central.

## Fora da sensibilidade

| Fator | Motivo |
|---|---|
| taxa de desconto (PIPE-CRF) | sem faixa com fonte |
| energia e compressão | não estão no modelo de custo |
| câmbio | saída em USD; só a série do navio (EUR) e a harmonização dependem dele |
| uso de faixa existente (ADR-0024) | sem faixa com fonte |
| tarifas de caminhão, ferrovia e navio | fonte dá um valor único |
| fator de localização Brasil (PIPE-FL) | sem faixa com fonte |
