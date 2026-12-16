# ADR-0038 — Escopo declarado por modal e liquefação do caminhão

Data: 16/12/2026. Situação: **ACCEPTED** (pedido do responsável do projeto). Complementa ADR-0023, ADR-0028
e ADR-0035.

## Contexto

Duto e caminhão eram comparados com itens de custo diferentes, avisados só em texto. O repositório tem um
valor de liquefação (`published-unit-costs.csv`, ZEP, 2011) e nenhuma fonte para a compressão do duto.

## Decisão

1. Cada modal declara o que o custo inclui e o que falta (`level1.scope`). A comparação mostra "escopo não
   equivalente": o que falta em um modal comparado e não em todos. `d` só apresenta o modal escolhido quando
   todos os modais comparados têm escopo declarado.
2. Opção `include_liquefaction` (ligada): `LIQ-ZEP`, 5,3 EUR/t de 2009, por tonelada, só no caminhão.
   Origem LITERATURA, rótulo "transferência de contexto": é da cadeia de navio, Europa, na escala de
   2,5 Mt/ano, muito acima das usinas do piloto, onde o custo unitário tende a ser maior.
3. Conversão: deflação em euros (IHPC da área do euro) e taxa USD/EUR do BCE do ano-alvo. Difere do pivô
   do ADR-0023 (deflação em USD) porque a fonte é em euro.
4. Compressão do duto continua "não incluído".
5. A folga relativa do MILP de `d` fica limitada a 1e-7. Com a penalidade de déficit, o objetivo é
   dominado pela penalidade e a folga de 1 % aceitava um misto mais caro que "só caminhão" (observado em
   W1-ibge com a liquefação ligada: 56,37 contra 54,58 USD/t).

## Resultado observado

`docs/results/` traz `d` e `e` com e sem a liquefação. No SP nenhuma usina muda de modal nos cinco presets;
no ES, uma muda (duto com a liquefação, caminhão sem ela).

## Consequências e pendências

- A folga relativa também vale para `b` e `c` com penalidade; não foi alterada aqui. Verificar o quanto os
  valores publicados dessas alternativas estão acima do ótimo.
- Sem fonte: compressão, condicionamento, carga e descarga, terminais, liquefação na escala das usinas.
