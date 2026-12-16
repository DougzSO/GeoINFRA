# Estudo de caso: São Paulo até a REPLAN

Triagem exploratória. Não é rota aprovada, viabilidade nem engenharia. Todos os números deste
documento vêm de [`docs/results/sp.md`](../results/sp.md) e [`sp.csv`](../results/sp.csv), gerados por
`scripts/build_results_summary.py`; se o código mudar, rode o script e revise este texto (um teste confere).

## Pergunta

Se o CO₂ de fermentação das usinas de etanol do interior paulista fosse levado por duto até a refinaria
REPLAN (Paulínia), como seria um sistema de coleta e transporte, e quanto custaria por tonelada entregue?
O estudo compara desenhos de rede (alternativas), não escolhe um traçado.

## Área, fontes e destino

- **Área:** estado de São Paulo, em grade de 500 m (SIRGAS 2000, projeção cônica de Lambert).
- **Fontes:** unidades de etanol da base SP-1c: 172 registros (classe C: 143, classe D: 29), 161 com
  coordenadas. A oferta de CO₂ de cada unidade é **estimativa de cenário (classe C)**, não medição.
  A maior unidade tem 194,2 kt/ano (cenário central).
- **Destino:** REPLAN, ponto geográfico de referência; não há capacidade de recebimento de CO₂ documentada.
- **Faixas de referência:** os dutos existentes OSBRA e GASBOL entram como referência geográfica, sem
  direito de passagem e sem presunção de reuso para CO₂ (ADR-0024).

## Dados usados

Limites e unidades de conservação, terras indígenas, quilombolas, drenagem (IBGE, ANA), estradas,
ferrovias, relevo (SRTM), áreas urbanas e a oferta SP-1c. Cada camada tem fonte, data e situação de
licença no repositório (`docs/METHODOLOGY.md`, seção E.1). O grafo de cada um dos quatro cenários
completos tem entre 4.337 e 5.273 nós; o cenário W1-ibge (padrão) tem 4.870 nós e 7.879 arestas, com 131 fontes e oferta central de
8.422,4 kt/ano (baixa 7.081,6; alta 9.599,7).

## Configurações rodadas

O motor roda no navegador e no Python com o mesmo código. Nesta rodada, as configurações b, c, d e e (nenhuma vem marcada ao abrir a página: o usuário marca e clica em Calcular):

- **b, rede compartilhada:** os ramais se juntam em uma árvore; o custo é repartido por fluxo × km.
- **c, tronco pela faixa com ramais** (ADR-0034): cada usina chega à faixa por um ramal, o tronco segue
  OSBRA/GASBOL com um nó a cada 10 km e uma ligação calculada leva ao destino.
- **d, misto (duto ou caminhão por usina, por MILP) e e, só caminhão** (ADR-0035): a REPLAN é destino
  rodoviário por HIPÓTESE (sem terminal de recebimento documentado). O frete é de Stolaroff et al. (2021).
  A liquefação (ADR-0038) usa um valor da cadeia de navio na Europa (ZEP, 2011), é **transferência de
  contexto** e vem ligada; terminais não entram. No cenário W1-ibge as duas escolhem o caminhão para as 131
  usinas, com LCOT de 54,58 USD/t com a liquefação e 46,69 USD/t sem ela: nenhuma usina muda de modal. Isto
  não prova que o caminhão é melhor, porque o escopo não é equivalente (o duto não tem compressão; o
  caminhão não tem terminais nem carga e descarga). A ferrovia não está habilitada (sem terminal
  ferroviário com fonte).

Cenários espaciais (superfície de custo): W1-ibge (padrão), W2-ibge, W3-ibge, P-ana e a sensibilidade
W2-ibge-sensitivity-r2. A penalidade de déficit é uma hipótese; ver limitações.

## Principais resultados (cenário W1-ibge)

| Alternativa | Entregue (kt/ano) | Tronco (km) | Ramal (km) | Custo anual (USD) | LCOT (USD/t) |
|---|---|---|---|---|---|
| b, rede compartilhada | 8.422,4 | 15,9 | 9.491,5 | 873 milhões | 103,61 |
| c, tronco pela faixa | 8.422,4 | 937,5 | 6.096,9 | 680 milhões | 80,71 |

- Em c, o custo anual de 680 milhões se divide em 583 milhões de CAPEX anualizado e 97 milhões de OPEX
  (divisão derivada dos parâmetros PIPE-CRF 0,1500 e PIPE-OM 0,0250, não saída separada do motor).
- Usar a faixa como tronco reduz o LCOT de 103,61 para 80,71 USD/t neste cenário. Nos quatro cenários
  completos, c fica entre 79,45 e 82,00 USD/t.
- Em W2-ibge, W3-ibge e P-ana, a alternativa b **não atende todas as fontes** com a penalidade padrão
  (não atendido: 1.569,2; 1.345,0 e 1.309,0 kt/ano). O LCOT de b nesses cenários (85,70; 80,96 e 94,56) é de
  um sistema que entrega menos e não é comparável com o de c.
- Entre as usinas, o LCOT de c em W1-ibge vai de 3,48 a 164,94 USD/t (mediana 75,39). A dispersão é grande:
  o custo por usina depende muito da distância até o tronco.

Figuras: [LCOT por alternativa](../results/figures/sp-lcot.svg),
[trechos usados](../results/figures/sp-mapa.svg), [LCOT por fonte](../results/figures/sp-lcot-fontes.svg).

## Limitações

- **Custo parcial e não equivalente entre modais:** no duto faltam compressão e condicionamento; no
  caminhão faltam condicionamento, carga e descarga em hub e terminais. O LCOT não inclui captura.
- **Custos de literatura** (McCollum e Ogden, 2006) convertidos por índices dos EUA para USD de 2024; não
  são custos brasileiros validados (ADR-0023). Selos: LITERATURA e HIPÓTESE.
- **Linhas retas esquemáticas** entre nós do grafo; a conexão vem só das arestas do grafo, nunca de proximidade.
- **Ligações aos troncos** (mapa): só aparecem para os troncos marcados em "Troncos" nos critérios; sem tronco
  marcado, não há ligação. Cada usina vai ao tronco marcado mais próximo em linha reta (ADR-0037); não é traçado,
  ramal nem conexão. Os traçados de OSBRA e GASBOL são uma camada de contexto à parte.
- **Faixa:** usar OSBRA/GASBOL exige acordo com o operador; a redução de custo por faixa compartilhada é 0%,
  hipótese editável.
- Estabilidade: o ótimo de c tem redes co-ótimas; a execução repetida dá o mesmo valor, mas outro solver
  pode escolher outra rede de igual custo.

## Próximos passos

1. Confirmar com os produtores a oferta por unidade e o período (hoje classe C).
2. Obter da Petrobras os critérios do estudo preliminar (volume, distância, ano-base) para o preset
   "critérios Petrobras", que hoje seleciona zero usinas porque nenhuma chega a 200 kt/ano.
3. Incluir custos de compressão, condicionamento e terminais quando houver fonte rastreável.
4. Validar a faixa de OSBRA e GASBOL com o operador antes de qualquer afirmação de viabilidade.
5. Refazer os resultados depois de cada mudança: `python scripts/build_results_summary.py`.
