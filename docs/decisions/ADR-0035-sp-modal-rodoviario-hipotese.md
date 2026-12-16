# ADR-0035 — SP: REPLAN como destino rodoviário (HIPÓTESE) e alternativas d e e

Data: 16/12/2026. Situação: **ACCEPTED** (pedido do responsável do projeto, 16/12/2026).
Complementa ADR-0027 (custos por modal) e ADR-0028 (alternativas por MILP).

## Contexto

Até aqui o SP só tinha alternativas por duto: `modes.road.enabled` era falso e as configurações
`d` (misto) e `e` (só caminhão) eram omitidas. A matriz rodoviária do SP já existia, calculada sobre
a máscara de rodovias do IBGE (BC250 2023) rasterizada. Faltava declarar um destino rodoviário.

## Decisão

1. **Destino rodoviário.** A REPLAN passa a ser nó do modal rodoviário no `pilot.yaml`
   (`modes.road.enabled: true`, `nodes: [REPLAN]`). Origem **HIPÓTESE**: recebimento por caminhão no
   ponto da refinaria, sem terminal, baia de descarga ou capacidade documentados.
2. **Custo do caminhão.** Taxa linear por t-km de Stolaroff et al. (2021), CO₂ criogênico
   (`TRUCK-RATE`, origem LITERATURA). **Liquefação, condicionamento, carga e descarga em hub e
   terminais não estão incluídos**; o aviso acompanha toda alternativa que use caminhão
   ("caminhão: liquefação e terminal não incluídos"). O custo por t do caminhão não é comparável em
   abrangência ao do duto: nenhum dos dois inclui captura, e as listas de itens fora diferem.
3. **Quilômetros.** Da matriz rodoviária (Dijkstra sobre células de rodovia, mais o acesso em linha
   reta de cada usina). A linha desenhada no mapa para cada trecho de caminhão é uma reta
   esquemática da usina ao destino, rotulada como tal; os km não vêm dela.
4. **Ferrovia: não habilitada.** O contrato do SP não declara terminais ferroviários com fonte
   (`reference_infrastructure.terminals` vazio; as camadas de terminais do IPR 21, 37 e 367 não
   trazem atributo ferroviário). Existe o raster ferroviário do IBGE (10.981 células), mas uma rota
   sobre ele exige terminal de origem e de destino. O motivo fica em `modes.rail.note` e é exibido
   na página e no documento de resultados.
5. **Padrão do portal.** Para o SP, as configurações padrão passam de `b, c` para `b, c, d, e`
   (d e e resolvem em segundos). O ES continua só com `a` (ADR-0030).

## Resultado observado (preset base W1-ibge, solução ótima provada)

Com a penalidade de déficit padrão (HIPÓTESE, ADR-0028), `d` escolhe o caminhão para as 131
usinas: o custo total de `d` é igual ao de `e` (LCOT 46,69 USD/t, contra 103,61 em `b` e 80,71 em
`c`). A coluna de modal de `d` mostra, portanto, **um só modal**. O motivo é numérico: no custo
parametrizado, o caminhão sem liquefação nem terminal sai mais barato por usina do que a rede
compartilhada, cujo custo por km depende do fluxo agregado. Isto **não** mostra que o caminhão é
melhor: a comparação é entre custos de abrangência diferente. A página e o documento de resultados
dizem isso ao lado do número.

## Consequências

- `d` e `e` entram no selo de paridade (caso `sp-W1-ibge-de`).
- O recebimento por caminhão na REPLAN deve ser confirmado com o operador antes de qualquer uso
  além da triagem; se não houver recebimento rodoviário, `modes.road.enabled` volta a falso e `d` e
  `e` deixam de ser geradas.
- Pendente: preço de liquefação e de terminais com fonte rastreável (hoje "não incluído").
