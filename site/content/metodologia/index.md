+++
aliases = ["/cenarios/", "/fluidos/", "/custos-cenarios/", "/dutoviario/", "/multimodal/", "/rotas-restricoes/"]
title = "Como calculamos"
description = "Como o portal encontra as rotas, calcula custo e tempo, e o que os resultados não dizem."
kicker = "MÉTODO EM UMA PÁGINA"
lead = "Você marca origem, destino e volume de CO₂; o portal procura um caminho para cada combinação de modais e compara o custo por tonelada."
status = "TRIAGEM PRELIMINAR · NÃO VALIDADA"
+++

## Como a rota é encontrada

| Modal | Caminho usado |
|---|---|
| Duto | Menor custo numa grade de 1 km que evita terras indígenas, quilombos e unidades de conservação e encarece APA, área urbanizada, corpo d'água e declividade |
| Caminhão | Malha rodoviária do IBGE (BC250, 2025) |
| Trem | Malha ferroviária do IBGE, entre terminais próximos |
| Navio | Distância entre portos da ANTAQ; é uma distância, não uma rota de navegação |

São comparadas cinco combinações: duto; caminhão; caminhão + trem + caminhão; caminhão + navio + caminhão; duto + navio + caminhão. Nada é ligado só por estar próximo no mapa. O trecho entre o ponto marcado e a rede ou o terminal é cobrado como caminhão.

O duto desvia de terras indígenas, territórios quilombolas e unidades de conservação (exceto APA, com peso menor). Ele pode passar por elas onde **já existe duto, ferrovia ou rodovia**, ou quando o desvio seria muito longo. É uma preferência de traçado, não um bloqueio nem uma análise legal. Áreas menores que meio quilômetro quadrado podem não ser vistas.

## Como o custo e o tempo são calculados

- **Custo por tonelada (LCOT):** custo anual de transporte dividido pelo CO₂ entregue. Vence o menor.
- **Duto:** investimento e operação segundo McCollum e Ogden (2006).
- **Caminhão e trem:** taxas por tonelada-quilômetro e por manuseio, de Stolaroff et al. (2021).
- **Navio:** tabela europeia da Zero Emissions Platform (2011).
- **Liquefação e transbordo:** somados às cadeias com trechos sem duto.
- **Tempo de viagem (só ida):** carga + distância / velocidade + porto + descarga. O duto é fluxo contínuo. O tempo é informativo e não muda a escolha.

Os valores vêm de estudos estrangeiros, convertidos por índices dos Estados Unidos e da Europa; o fator de localização do Brasil é 1,0. São **hipóteses**, não custos de projeto brasileiro.

## Curvas e sensibilidade

Custo por tonelada em função da distância, com os mesmos preços do mapa, em USD de 2024. São custos de literatura estrangeira e **os modais não têm o mesmo escopo**: o duto não inclui compressão; caminhão, trem e navio incluem liquefação, mas não terminais. A comparação entre modais é indicativa.

{{< m7 >}}

## O que os resultados não dizem

- Nenhuma rota é aprovada, operacional ou validada em engenharia.
- O custo é parcial: não inclui a captura; faltam compressão no duto e condicionamento, carga, descarga e terminais nos demais, conforme o modal. Por isso os totais não são plenamente equivalentes.
- Estar perto de um terminal ou porto não prova que ele receba CO₂.
- Dutos existentes no mapa não são capacidade disponível nem compatível com CO₂.

## Onde ver os detalhes

- [Metodologia completa e fontes](https://github.com/DougzSO/GeoINFRA/blob/main/docs/METHODOLOGY.md) (em inglês).
- Pilotos: [São Paulo](https://github.com/DougzSO/GeoINFRA/blob/main/docs/case-studies/sp.md) e [Espírito Santo](https://github.com/DougzSO/GeoINFRA/blob/main/docs/case-studies/es.md).
- [Fontes e camadas do mapa]({{< relref "../explorar/index.md" >}}).
