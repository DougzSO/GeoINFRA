# Estudo de caso: origem-destino livre (três pares de exemplo)

Demonstração da aba **Origem e destino livres** do Modelar. Não é rota, custo de ativo real nem viabilidade.
Todos os números deste documento vêm de [`docs/results/od.md`](../results/od.md) e
[`od.csv`](../results/od.csv), gerados por `scripts/build_od_examples.py`; um teste confere.

## Pergunta

Dados dois pontos quaisquer do Brasil e uma vazão, qual combinação de modais (duto, caminhão, ferrovia, navio)
tem o menor custo por tonelada entregue, dentro das limitações dos dados públicos nacionais? A fundamentação está
em [METHODOLOGY, seção 10A](../METHODOLOGY.md) e em [ADR-0040](../decisions/ADR-0040-od-livre-fase-2-view-od.md).

## Como usar

1. Abra o [Modelar](../../site/content/modelar/index.md) (no portal: menu Modelar) e escolha a aba **Origem e destino livres**.
2. Clique no mapa para a origem e de novo para o destino, ou digite longitude e latitude (EPSG:4674).
3. Informe a **vazão em kt/ano**. Não há valor padrão: o botão **Calcular** só liga com os dois pontos e a vazão.
4. Ajuste, se quiser, a margem da janela do duto, a distância máxima a terminal ou porto, o acesso máximo, a
   transferência por troca de modal e a liquefação. Esses valores são hipóteses editáveis.
5. Clique em **Calcular**. A página busca as rotas no navegador e o motor de custos (o mesmo do Python) precifica
   a melhor candidata de cada combinação.
6. Leia a tabela (uma linha por combinação, com quilômetros por modal, CAPEX anualizado, OPEX, custo anual, LCOT e
   selos de origem de cada parâmetro), o mapa e os motivos das combinações que não existem naquele par.
7. Exporte CSV ou JSON, ou salve a execução para comparar depois.

## O que o resultado significa

- Cada linha é a alternativa de **menor LCOT da sua combinação**; não é a única possível nem a melhor em engenharia.
- O LCOT só se compara entre combinações do mesmo par e vazão, e com cautela: o escopo de custo difere entre os
  modais (no duto faltam compressão e condicionamento; no caminhão e na ferrovia faltam condicionamento, carga e
  descarga em hub e terminais) e o LCOT não inclui captura.
- O traçado do duto é o menor custo em grade de 1 km com a superfície W1 (hipótese); não é rota de engenharia.
  O duto desvia de terras indígenas, quilombos e unidades de conservação (exceto APA), salvo onde já há duto,
  ferrovia ou rodovia ([ADR-0042](../decisions/ADR-0042-areas-restritas-na-superficie-od.md)).
  Caminhão e ferrovia seguem as malhas do IBGE; terminal ou porto "próximo" é só um filtro em linha reta.
- Uma combinação ausente tem **motivo explícito** (por exemplo, nenhum porto marítimo dentro da distância máxima).

## Os três pares de exemplo

Vazão ilustrativa de 1.000 kt/ano, apenas para este documento (a página não tem vazão padrão).

| Par | Linha reta (km) | Menor LCOT (USD/t) | Combinação | Maior LCOT (USD/t) | Combinação |
|---|---|---|---|---|---|
| Dentro de SP | 315,6 | 37,87 | duto (334,3 km) | 55,43 | caminhão (334,6 km) |
| SP a ES | 754,8 | 89,83 | caminhão + ferrovia + caminhão (1.208,9 km) | 142,97 | caminhão (950,9 km) |
| Litoral a interior | 925,4 | 91,26 | caminhão + ferrovia + caminhão (1.242,6 km) | 159,86 | caminhão (1.069,8 km) |

Em todos os pares a combinação com navio não existe: não há porto marítimo a menos de 100 km de uma das pontas
(motivos completos em `docs/results/od.md`). No par dentro de SP o duto fica abaixo das demais; nos pares longos
a cadeia com ferrovia fica abaixo do duto. Isso depende das tarifas de literatura, da superfície W1 e do
escopo de custo parcial, e **não** é recomendação.

## Onde ver

- No Explorar, a camada **Resultados derivados** mostra os três exemplos e as alternativas padrão de SP e ES, em
  linhas tracejadas violeta (calculado, não observado), com link para o Modelar.
- No Modelar, refaça qualquer par na aba **Origem e destino livres**.

## Limitações

- Resultado de triagem em 1 km, preset W1 (hipótese), sem cobrança por travessia; não validado contra a
  superfície de 500 m de São Paulo.
- Navio: distância na rede marítima de 5 km, sem calado e sem rota real; custo de tabela europeia, sem calibração
  para o Brasil.
- Ferrovia: só a malha do IBGE; a da ANTT não é roteável. A ligação terminal-malha não é verificada.
- Terminal próximo não prova conexão nem manuseio de CO₂.
- Custos de literatura internacional convertidos por índices dos EUA; não são custos brasileiros validados.
