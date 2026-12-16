# ADR-0034 — Rede de referência: ramais, tronco pela faixa e ligação final (configuração c)

Data: 15/12/2026. Situação: **ACCEPTED** (pedido do responsável do projeto, 15/12/2026).
Complementa ADR-0024 (faixas OSBRA/GASBOL), ADR-0026 (grafo) e ADR-0028 (MILP).

## Contexto

Na configuração c (ADR-0028), as arestas de referência eram só as que os corredores R0 já
percorriam. Os R0 são calculados direto até o destino pela superfície de custo; seguem
OSBRA/GASBOL por coincidência. Medido com o grafo anterior (penalidade de déficit 1.000.000/kt):
o tronco usado era de 3,4 a 45,8 km por preset (W1-ibge: 15,9 km), contra 65 a 173 km de arestas
de referência no grafo. A configuração não representava "cada usina chega à faixa por um ramal e
o tronco segue a faixa".

## Decisão

1. **Origem.** A infraestrutura de referência vem de `reference_infrastructure` do `pilot.yaml`.
   Nova chave opcional `reference_infrastructure.network` com `node_spacing_km` (padrão 10) e
   `max_branch_km` (padrão `null`, sem limite). Sem dutos de referência no contrato, ou sem
   superfície de custo, o construtor não gera a rede e a configuração c fica como antes (o ES não
   ganha rede c).
2. **Tronco.** Árvore de menor km sobre as células da faixa (vizinhança 8) a partir da célula da
   faixa mais próxima do destino (a âncora). Cada passo vira aresta com `reference` = id do duto.
   Um nó a cada N km de distância pela faixa (nós `trunk_mark`) e na âncora.
3. **Ligação final.** Da âncora ao destino, um corredor calculado pela mesma superfície, um por
   faixa, com as células já usadas fixadas para que duas ligações não compartilhem aresta (senão a
   última aresta compartilhada limitava a entrega à capacidade de uma classe). Nunca é elo por
   proximidade.
4. **Ramais.** Uma busca de menor custo, multi-fonte, a partir de todas as células do tronco, com
   as usinas como alvos, na superfície do preset. O ponto de chegada é guardado como nó de entrada.
   Cada ramal é usado só no sentido da usina para o tronco. `max_branch_km` exclui do c as usinas
   cujo ramal passa do limite, com o motivo no resultado.
5. **Grafo.** Bloco `reference_network` em `graph_<preset>.json` (ADR-0026): `node_spacing_km`,
   `trunks`, `links`, `branches`, `unreached_sources`. As arestas extras não contam como rotas
   (`routes` não muda).
6. **netopt c.** Candidatas = ramais ∪ ligação ∪ arestas de referência. Classes de capacidade,
   redução de custo na faixa (padrão 0 %) e o alerta "exige acordo com o operador" seguem como
   no ADR-0024. Sem o bloco, o comportamento anterior vale.
7. **Tamanho do MILP.** Trechos encadeados sem ramificação viram uma decisão só (contração de
   cadeias) e, quando a rede candidata é uma floresta com no máximo um destino por árvore, os
   arcos contrários ao destino são podados e cada trecho recebe limite de vazão próprio.

## Resultados (SP, penalidade de déficit 1.000.000/kt; ótimo em todos)

| preset | tronco usado, km (antes → depois) | ramal, km |
|---|---|---|
| W1-ibge | 15,9 → 937,5 | 6.096,9 |
| W2-ibge | 6,4 → 942,1 | 6.152,6 |
| W3-ibge | 22,5 → 943,7 | 5.969,0 |
| P-ana | 45,8 → 944,7 | 6.205,5 |
| W2-ibge-sensitivity-r2 | 3,4 → 836,7 | 1.212,2 |

Em W1-ibge, o tronco usado é cerca de 70 % dos km de arestas de referência do grafo
(≈1.340 km), acima do critério de 50 %. Com entrega obrigatória (igualdade) o c agora é ótimo
(antes era inviável pelo gargalo da ligação compartilhada).

## Limites

- **Tempo.** O c não resolve em menos de 2 s: 5 a 13 s no Python nativo e 11 a 17 s no Pyodide
  (W1-ibge). A promessa de menos de 2 s do ADR-0028 vale para b; para c é medida e registrada.
  O tempo vem do MILP com custo por classe (economia de escala), de raiz fraca; o scipy não expõe
  controles de heurística do HiGHS. Alternativas não adotadas: DP exata em floresta e
  decomposição por árvore.
- **Paridade.** Em c, dois HiGHS (nativo e Pyodide) podem escolher redes co-ótimas diferentes
  dentro do gap. A paridade de c compara status, entrega, balanço e custo (1e-5), com gap 1e-6;
  b e a continuam comparados número a número (1e-9).
- Triagem. A rede candidata não é rota aprovada, nem validação de engenharia, e a faixa não
  indica que o duto seja apto a CO₂ (CLAUDE.md). Capacidade e acordo de uso da faixa dependem
  do operador.
- Não há fonte pública (ABNT) para o desenho de ramais + tronco: o estudo que motivou o pedido é
  interno e não é citado nem reproduzido aqui.
