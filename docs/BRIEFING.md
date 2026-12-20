# GeoINFRA: briefing para reunião

Triagem exploratória de logística de CO₂. Os números abaixo vêm de [`docs/results/`](results/sp.md),
gerados por script; não há número digitado à mão. Nada aqui é rota aprovada, viabilidade nem engenharia.

## O que é

Uma plataforma de pesquisa que reúne dados geoespaciais públicos e um motor de custos para comparar
desenhos de transporte de CO₂ por duto. O primeiro caso é o CO₂ de fermentação das usinas de etanol
de São Paulo até a REPLAN. O motor roda no navegador (portal Modelar) e no Python, com o mesmo código.

## Como funciona, em 6 passos

1. **Dados:** camadas públicas (conservação, terras indígenas, drenagem, estradas, relevo) e a base de usinas, com fonte e licença registradas.
2. **Oferta:** CO₂ de cada usina estimado por cenário (baixo, central, alto), em classe C: estimativa, não medição.
3. **Superfície de custo:** a grade de 500 m recebe resistência por camada; rotas de menor custo ligam usinas ao destino.
4. **Grafo:** as rotas viram uma rede compacta de nós e trechos, com a faixa dos dutos OSBRA e GASBOL como referência.
5. **Otimização:** o motor escolhe, por programação inteira mista, como cada usina chega ao destino (configurações a a e).
6. **Resultado:** mapa, tabela e gráfico com o custo por tonelada entregue (LCOT), o selo de origem de cada parâmetro e o que o custo não inclui.

## O que já entrega

- Cinco cenários espaciais de São Paulo, com 131 usinas e oferta central de 8.422,4 kt/ano no cenário padrão.
- Duas alternativas de sistema: rede compartilhada (b) e tronco pela faixa existente com ramais (c).
- Cenário padrão (W1-ibge): o tronco pela faixa tem LCOT de 80,67 USD/t, contra 103,61 USD/t da rede compartilhada;
  custo anual de 679 milhões contra 873 milhões de USD (base 2024); tronco de 937,5 km e ramais de 6.096,9 km.
- Nos quatro cenários completos, o tronco pela faixa fica entre 79,45 e 81,98 USD/t.
- Resultado reproduzível: duas execuções dão os mesmos valores.
- Piloto do Espírito Santo como demonstração hipotética: LCOT de 41,91 USD/t, sem valor para decisão.

## Origem-destino livre (dois pontos quaisquer do Brasil)

O Modelar tem a aba **Origem e destino livres** ([ADR-0039](decisions/ADR-0039-od-livre-fase-1.md) para os dados,
[ADR-0040](decisions/ADR-0040-od-livre-fase-2-view-od.md) para a aba). **Como usar:** clicar origem e destino no
mapa (ou digitar longitude e latitude), informar a vazão em kt/ano (obrigatória, sem valor padrão) e clicar em
Calcular. Passo a passo e leitura da tabela: [estudo do origem-destino livre](case-studies/od-livre.md).

**O que significa:** para cada combinação (duto; caminhão; caminhão, ferrovia e caminhão; caminhão, navio e
caminhão; duto, navio e caminhão) a página mostra a alternativa de menor LCOT, com o motivo quando a combinação
não existe. É triagem: superfície de custo nacional de 1 km (preset W1, hipótese), grafos rodoviário e ferroviário
do IBGE, terminal ou porto "próximo" só como filtro em linha reta (padrão 100 km, hipótese) e navio por distância
em rede marítima, sem calado nem rota.

**Três pares de teste** (vazão ilustrativa de 1.000 kt/ano; detalhes em [`docs/results/od.md`](results/od.md)):

| Par | Menor LCOT (USD/t) | Combinação |
|---|---|---|
| Dentro de SP | 37,92 | duto |
| SP a ES | 89,83 | caminhão, ferrovia e caminhão |
| Litoral a interior | 91,24 | caminhão, ferrovia e caminhão |

Nos três pares não há alternativa por navio: nenhum porto marítimo fica a menos de 100 km de uma das pontas.
Esses valores dependem de tarifas de literatura, da superfície W1 e de um escopo de custo parcial; não são
recomendação nem custo brasileiro validado.

**Onde ver:** no Explorar, a camada **Resultados derivados** mostra esses três exemplos e as alternativas padrão
de SP e ES em linhas tracejadas violeta (calculado, não observado), com link para o Modelar.

Licenças: SRTM (CIAT) restringe redistribuição, e ANTT e ANTAQ têm "CC BY-ND 3.0 na página; derivados publicados por
decisão do responsável (ADR-0022); suspender se houver objeção". Tabela em [METHODOLOGY E.1.1](METHODOLOGY.md).
A metodologia completa está na [seção 10A da METHODOLOGY](METHODOLOGY.md).

## O que ainda não entrega

- Não aprova rota, viabilidade, licença nem projeto de engenharia; as linhas são retas esquemáticas entre nós do grafo.
- O custo é parcial e o escopo não é equivalente entre modais: no duto faltam compressão e condicionamento; no
  caminhão faltam condicionamento, carga e descarga e terminais (a liquefação é um valor de navio europeu,
  transferência de contexto). O LCOT não inclui captura.
- Custos vêm da literatura internacional, convertidos por índices dos EUA; não são custos brasileiros validados.
- A oferta por usina é estimativa; a maior tem 194,2 kt/ano. O destino não tem capacidade de recebimento documentada.
- O caminhão é uma comparação por hipótese (REPLAN sem terminal de recebimento documentado); ferrovia e
  hidrovia não estão habilitadas por falta de terminais no contrato.
- A faixa de OSBRA e GASBOL exige acordo com o operador; aqui é só referência geográfica.

## Números principais

| Cenário W1-ibge | Entregue (kt/ano) | Tronco (km) | Ramal (km) | Custo anual (USD) | LCOT (USD/t) |
|---|---|---|---|---|---|
| b, rede compartilhada | 8.422,4 | 15,9 | 9.491,5 | 873 milhões | 103,61 |
| c, tronco pela faixa | 8.422,4 | 937,5 | 6.096,9 | 679 milhões | 80,67 |

Atenção: em W2-ibge, W3-ibge e P-ana a rede compartilhada deixa de atender 1.566,7; 1.345,0 e 1.306,9 kt/ano com a
penalidade padrão; o LCOT dela nesses cenários não é comparável com o do tronco pela faixa.
Dentro de c, o LCOT por usina vai de 3,48 a 164,87 USD/t (mediana 75,36).

## Perguntas para a Petrobras

1. Qual é a grandeza dos volumes do estudo preliminar (fermentação, total ou capturável) e o ano-base?
2. Quais usinas entram e com que critério? O preset de 200 kt/ano e 100 km seleciona zero usinas na nossa base, porque a maior tem 194,2 kt/ano.
3. A distância de 100 km é em linha reta ou por rota? Como foi medido o comprimento da coleta?
4. Há acordo possível com o operador para usar a faixa de OSBRA e GASBOL, e em que condições?
5. A REPLAN pode receber CO₂? Com que capacidade, pressão e especificação?
6. Que parâmetros de custo brasileiros (compressão, condicionamento, terminais) podem ser compartilhados para substituir os de literatura?

Detalhes: [estudo de São Paulo](case-studies/sp.md), [estudo do Espírito Santo](case-studies/es.md),
[estudo do origem-destino livre](case-studies/od-livre.md), [metodologia](METHODOLOGY.md).
